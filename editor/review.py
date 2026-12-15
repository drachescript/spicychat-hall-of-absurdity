"""Private, loopback-only review workspace for indexed Discord exports."""
import argparse
import base64
import hashlib
import io
import json
import re
import secrets
import sqlite3
import uuid
import zipfile
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from PIL import Image
from tools.discord_import import digest, outside, PAGE, ID

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).with_name("review_assets")
MAX_BODY = 24 * 1024 * 1024
MAX_MEDIA = 25 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 24_000_000
STATES = ("candidate", "needs-source", "needs-permission", "needs-privacy-review", "ready-for-editor", "rejected")
SUBJECTS = ("ai-response", "creator-decision", "archive-finding", "platform-behavior", "mixed")

def open_index(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)

def as_rows(db, query, params=()):
    db.row_factory=sqlite3.Row
    return [dict(x) for x in db.execute(query,params)]

def image_png(data):
    with Image.open(io.BytesIO(data)) as im:
        if im.width * im.height > 24_000_000: raise ValueError("Image too large")
        im.thumbnail((2400,2400))
        out=io.BytesIO()
        im.convert("RGB").save(out,"PNG")
        return out.getvalue()

class Workspace:
    def __init__(self, config):
        self.config=outside(config, ROOT)
        settings=json.loads(self.config.read_text(encoding="utf-8"))
        self.root=outside(settings["workspace"], ROOT)
        self.root.mkdir(parents=True,exist_ok=True)
        self.media=self.root/"reviewed-media"; self.media.mkdir(exist_ok=True)
        self.avatars=self.root/"contributor-avatars"; self.avatars.mkdir(exist_ok=True)
        self.db=sqlite3.connect(self.root/"review.sqlite3")
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
CREATE TABLE IF NOT EXISTS contributors (public_id TEXT PRIMARY KEY, account_id TEXT UNIQUE NOT NULL, display_name TEXT NOT NULL, consent_note TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0, avatar_reviewed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS author_links (source TEXT, message_id TEXT, public_id TEXT NOT NULL, owner_text TEXT, PRIMARY KEY(source,message_id));
CREATE TABLE IF NOT EXISTS candidates (id TEXT PRIMARY KEY, subject TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, summary TEXT NOT NULL, notes TEXT NOT NULL, status TEXT NOT NULL, updated TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS candidate_messages (candidate_id TEXT NOT NULL, source TEXT NOT NULL, message_id TEXT NOT NULL, PRIMARY KEY(candidate_id,source,message_id));
CREATE TABLE IF NOT EXISTS reviewed_media (id TEXT PRIMARY KEY, source TEXT NOT NULL, message_id TEXT NOT NULL, ordinal INTEGER NOT NULL, sha256 TEXT NOT NULL, path TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS media_hashes (source TEXT, message_id TEXT, ordinal INTEGER, sha256 TEXT NOT NULL, PRIMARY KEY(source,message_id,ordinal));
""")
        self.sources={}
        for s in settings["sources"]:
            key=s["key"]
            if not re.fullmatch(r"[a-z0-9-]{1,40}",key) or key in self.sources: raise ValueError("Invalid source key")
            if s["subject"] not in SUBJECTS: raise ValueError("Invalid subject")
            idx=outside(s["index"],ROOT); archive=outside(s["archive"],ROOT)
            with closing(open_index(idx)) as db:
                stored=db.execute("SELECT sha256 FROM source").fetchone()[0]
            if digest(archive)!=stored: raise ValueError("ZIP does not match indexed source: "+key)
            self.sources[key]={"index":idx,"archive":archive,"label":s["label"],"subject":s["subject"]}
        self.owner=settings.get("owner")
        self.categories=json.loads((ROOT/"assets/taxonomy.json").read_text(encoding="utf-8"))["categories"]+["Questionable Bot Premises","Contradictory Personalities","Greeting Disasters","Tagging Logic","Questionable Creator Statements","Forced User Decisions","Impossible Scenarios","Lorebook & Rulebook Oddities","Misleading Descriptions","Copy-Paste Disasters","Unexpectedly Brilliant Bot Design","Interesting Historical Changes"]
        if self.owner and not self.db.execute("SELECT 1 FROM contributors WHERE account_id=?", (self.owner["account_id"],)).fetchone():
            self.register(self.owner["account_id"],self.owner["display_name"],"Owner explicitly authorized attribution",True)
        self.db.commit()

    def register(self, account, name, consent, approve=False):
        if not ID.fullmatch(account) or not name.strip() or len(name)>80 or not consent.strip(): raise ValueError("Account, display name and consent note required")
        row=self.db.execute("SELECT * FROM contributors WHERE account_id=?",(account,)).fetchone()
        public_id=row["public_id"] if row else "contributor-"+uuid.uuid4().hex
        # Changing a public display name requires renewed approval; avatar approval is separate.
        with self.db:
            self.db.execute("""INSERT INTO contributors(public_id,account_id,display_name,consent_note,approved) VALUES(?,?,?,?,?)
ON CONFLICT(account_id) DO UPDATE SET display_name=excluded.display_name,consent_note=excluded.consent_note,approved=excluded.approved,avatar_reviewed=0""",(public_id,account,name,consent,int(approve)))
        return public_id

    def revoke(self, public_id):
        with self.db:
            self.db.execute("UPDATE contributors SET approved=0,avatar_reviewed=0 WHERE public_id=?",(public_id,))

    def stage_avatar(self,public_id,data,consent,reviewed):
        row=self.db.execute("SELECT approved FROM contributors WHERE public_id=?",(public_id,)).fetchone()
        if not row or not row["approved"] or not consent or not reviewed:
            raise ValueError("Approved name and separate avatar consent/review required")
        raw=base64.b64decode(data,validate=True)
        if len(raw)>MAX_MEDIA: raise ValueError("Image too large")
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>24_000_000: raise ValueError("Image too large")
            im.thumbnail((512,512))
            out=io.BytesIO();im.convert("RGB").save(out,"PNG")
        path=self.avatars/(public_id+".png")
        tmp=path.with_suffix(".tmp")
        tmp.write_bytes(out.getvalue());tmp.replace(path)
        with self.db:
            self.db.execute("UPDATE contributors SET avatar_reviewed=1 WHERE public_id=?",(public_id,))

    def link_authors(self):
        """Match explicit author attributes only; never inherit a grouped author by guess."""
        known={r["account_id"]:r["public_id"] for r in self.db.execute("SELECT account_id,public_id FROM contributors")}
        owner=self.owner["account_id"] if self.owner else None
        count=0
        with self.db:
            for key,src in self.sources.items():
                with closing(open_index(src["index"])) as db:
                    valid={r[0] for r in db.execute("SELECT message_id FROM messages")}
                with zipfile.ZipFile(src["archive"]) as z:
                    self.db.execute("DELETE FROM author_links WHERE source=?",(key,))
                    for name in z.namelist():
                        if not PAGE.search(name): continue
                        if z.getinfo(name).file_size>100*1024*1024: raise ValueError("HTML page too large")
                        soup=BeautifulSoup(z.read(name),"html.parser")
                        for m in soup.select("main .message[data-message-id]"):
                            mid=m["data-message-id"]
                            a=m.select_one(".message-content .author[data-user-id]")
                            if mid not in valid or not a or a["data-user-id"] not in known: continue
                            account=a["data-user-id"]
                            # Keep owner's text privately; mentions/other people's details still need review.
                            t=m.select_one(".message-text")
                            raw=t.get_text("\n",strip=False) if account==owner and t else None
                            self.db.execute("INSERT INTO author_links VALUES(?,?,?,?)",(key,mid,known[account],raw))
                            count+=1
        return count

    def message(self, key, mid):
        with closing(open_index(self.sources[key]["index"])) as db:
            rows=as_rows(db,"SELECT message_id,position,timestamp_as_exported,text_for_private_review,is_reply,reply_to,has_embed FROM messages WHERE message_id=?",(mid,))
            if not rows: raise ValueError("Unknown message")
            r=rows[0]
            r["attachments"]=as_rows(db,"SELECT ordinal,size_bytes,available FROM attachments WHERE message_id=? ORDER BY ordinal",(mid,))
            r["replies"]=as_rows(db,"SELECT message_id FROM messages WHERE reply_to=? ORDER BY position LIMIT 100",(mid,))
        a=self.db.execute("""SELECT c.public_id,c.display_name,c.approved,l.owner_text FROM author_links l JOIN contributors c ON c.public_id=l.public_id WHERE l.source=? AND l.message_id=?""",(key,mid)).fetchone()
        r["attribution"]={"id":a["public_id"],"name":a["display_name"]} if a and a["approved"] else None
        r["owner_text"]=a["owner_text"] if a and a["approved"] else None
        r["source"]=key
        r["reviewed_media"]=as_rows(self.db,"SELECT id,ordinal FROM reviewed_media WHERE source=? AND message_id=?",(key,mid))
        return r

    def search(self,key,q,offset,attachments):
        q=q[:250]; offset=max(0,min(offset,100000))
        sql="""SELECT m.message_id,m.position,m.timestamp_as_exported,m.text_for_private_review,
(SELECT count(*) FROM attachments a WHERE a.message_id=m.message_id) AS attachment_count
FROM messages m WHERE (?='' OR instr(lower(m.text_for_private_review),lower(?))>0)"""
        if attachments: sql+=" AND EXISTS(SELECT 1 FROM attachments a WHERE a.message_id=m.message_id)"
        with closing(open_index(self.sources[key]["index"])) as db:
            rows=as_rows(db,sql+" ORDER BY m.position DESC LIMIT 41 OFFSET ?",(q,q,offset))
        return {"rows":rows[:40],"more":len(rows)>40}

    def attachment(self,key,mid,ordinal):
        src=self.sources[key]
        with closing(open_index(src["index"])) as db:
            r=db.execute("SELECT zip_member,size_bytes,available FROM attachments WHERE message_id=? AND ordinal=?",(mid,ordinal)).fetchone()
        if not r or not r[2] or not r[0] or r[1] is None or r[1]>MAX_MEDIA: raise ValueError("Attachment unavailable or too large")
        with zipfile.ZipFile(src["archive"]) as z:
            info=z.getinfo(r[0])
            if info.file_size>MAX_MEDIA: raise ValueError("Attachment too large")
            return z.read(info)

    def preview(self,key,mid,ordinal):
        raw=self.attachment(key,mid,ordinal)
        h=hashlib.sha256(raw).hexdigest()
        png=image_png(raw)
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO media_hashes VALUES(?,?,?,?)",(key,mid,ordinal,h))
        return png

    def hash_all(self):
        total=0
        for key,src in self.sources.items():
            with closing(open_index(src["index"])) as db, zipfile.ZipFile(src["archive"]) as z, self.db:
                for mid,n,member in db.execute("SELECT message_id,ordinal,zip_member FROM attachments WHERE available=1"):
                    if not member: continue
                    info=z.getinfo(member)
                    if info.file_size>MAX_MEDIA: continue
                    h=hashlib.sha256()
                    with z.open(info) as stream:
                        for chunk in iter(lambda:stream.read(1024*1024),b""): h.update(chunk)
                    self.db.execute("INSERT OR REPLACE INTO media_hashes VALUES(?,?,?,?)",(key,mid,n,h.hexdigest()))
                    total+=1
        return {"hashed":total,"duplicate_groups":self.db.execute("SELECT count(*) FROM (SELECT sha256 FROM media_hashes GROUP BY sha256 HAVING count(*)>1)").fetchone()[0]}

    def save_media(self,key,mid,n,data):
        self.attachment(key,mid,n) # Validate source reference; no arbitrary file writes.
        png=image_png(base64.b64decode(data,validate=True))
        id=uuid.uuid4().hex; path=self.media/(id+".png")
        with path.open("xb") as f: f.write(png)
        try:
            with self.db:
                self.db.execute("INSERT INTO reviewed_media(id,source,message_id,ordinal,sha256,path) VALUES(?,?,?,?,?,?)",(id,key,mid,n,hashlib.sha256(png).hexdigest(),path.name))
        except BaseException:
            path.unlink(missing_ok=True); raise
        return id

    def save_candidate(self,p):
        fields=[str(p.get(k,"")).strip() for k in ("subject","title","category","summary","notes","status")]
        subject,title,category,summary,notes,status=fields
        if subject not in SUBJECTS or category not in self.categories or status not in STATES or not title or len(title)>200 or len(summary)>30000 or len(notes)>30000: raise ValueError("Invalid candidate")
        refs=p.get("messages",[])
        if not isinstance(refs,list) or not 1<=len(refs)<=100: raise ValueError("Select 1–100 messages")
        validated=set()
        for ref in refs:
            self.message(ref["source"],ref["message_id"])
            validated.add((ref["source"],ref["message_id"]))
        id=p.get("id") or "candidate-"+uuid.uuid4().hex
        if not re.fullmatch(r"candidate-[a-f0-9]{32}",id): raise ValueError("Invalid candidate ID")
        if p.get("id") and not self.db.execute("SELECT 1 FROM candidates WHERE id=?",(id,)).fetchone(): raise ValueError("Unknown candidate")
        with self.db:
            self.db.execute("""INSERT INTO candidates(id,subject,title,category,summary,notes,status) VALUES(?,?,?,?,?,?,?)
ON CONFLICT(id) DO UPDATE SET subject=excluded.subject,title=excluded.title,category=excluded.category,summary=excluded.summary,notes=excluded.notes,status=excluded.status,updated=CURRENT_TIMESTAMP""",(id,*fields))
            self.db.execute("DELETE FROM candidate_messages WHERE candidate_id=?",(id,))
            self.db.executemany("INSERT INTO candidate_messages VALUES(?,?,?)",[(id,*r) for r in sorted(validated)])
        return id

    def candidates(self):
        rows=as_rows(self.db,"SELECT * FROM candidates ORDER BY updated DESC")
        for r in rows: r["messages"]=as_rows(self.db,"SELECT source,message_id FROM candidate_messages WHERE candidate_id=?",(r["id"],))
        return rows

    def profiles(self):
        return as_rows(self.db,"SELECT public_id,display_name,approved,avatar_reviewed,consent_note FROM contributors ORDER BY display_name")

def serve(w,port):
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,data,kind="application/json",status=200):
            if isinstance(data,(dict,list)): data=json.dumps(data,ensure_ascii=False).encode()
            if isinstance(data,str): data=data.encode()
            self.send_response(status)
            for k,v in {"Content-Type":kind,"Content-Length":str(len(data)),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY","Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"}.items(): self.send_header(k,v)
            self.end_headers();self.wfile.write(data)
        def request(self,post=False):
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}": return self.send({"error":"Invalid host"},status=403)
            u=urlsplit(self.path); q=parse_qs(u.query); arg=lambda k,d="":q.get(k,[d])[0]
            if not post and u.path in ("/","/app.js","/style.css"):
                path={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[u.path]
                return self.send((ASSETS/path).read_bytes(),{"index.html":"text/html; charset=utf-8","app.js":"application/javascript","style.css":"text/css"}[path])
            if not secrets.compare_digest(self.headers.get("X-Review-Token",""),token): return self.send({"error":"Unauthorized"},status=403)
            if post:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=MAX_BODY: return self.send({"error":"Invalid request length"},status=413)
                p=json.loads(self.rfile.read(n))
                if u.path=="/api/candidate": return self.send({"id":w.save_candidate(p)})
                if u.path=="/api/redaction": return self.send({"id":w.save_media(p["source"],p["message_id"],int(p["ordinal"]),p["png"])})
                if u.path=="/api/avatar":
                    w.stage_avatar(p["public_id"],p["image"],p.get("consent_confirmed"),p.get("reviewed"))
                    return self.send({"ok":True})
                if u.path=="/api/contributor":
                    if p.get("revoke"): w.revoke(p["revoke"]);return self.send({"ok":True})
                    if not p.get("consent_confirmed"): raise ValueError("Explicit opt-in confirmation required")
                    id=w.register(p["account_id"],p["display_name"],p["consent_note"],bool(p.get("approve")))
                    return self.send({"id":id,"note":"Run link-authors to update attribution; no avatar published."})
            else:
                if u.path=="/api/config": return self.send({"sources":[dict(key=k,label=v["label"],subject=v["subject"]) for k,v in w.sources.items()],"categories":w.categories,"subjects":SUBJECTS,"states":STATES})
                if u.path=="/api/search": return self.send(w.search(arg("source"),arg("q"),int(arg("offset","0")),arg("attachments")=="1"))
                if u.path=="/api/message": return self.send(w.message(arg("source"),arg("id")))
                if u.path=="/api/image": return self.send(w.preview(arg("source"),arg("id"),int(arg("ordinal"))),"image/png")
                if u.path=="/api/candidates": return self.send(w.candidates())
                if u.path=="/api/profiles": return self.send(w.profiles())
                if u.path=="/api/duplicates": return self.send(as_rows(w.db,"SELECT sha256,count(*) AS copies FROM media_hashes GROUP BY sha256 HAVING count(*)>1 ORDER BY copies DESC LIMIT 200"))
                if u.path=="/api/duplicate-members": return self.send(as_rows(w.db,"SELECT source,message_id,ordinal FROM media_hashes WHERE sha256=?",(arg("hash"),)))
            return self.send({"error":"Unknown route"},status=404)
        def do_GET(self):
            try:self.request()
            except Exception:self.send({"error":"Cannot read this item; check source or supported image format."},status=400)
        def do_POST(self):
            try:self.request(True)
            except Exception:self.send({"error":"Review operation rejected; check required fields and source references."},status=400)
    with HTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"Private review workspace: http://127.0.0.1:{server.server_port}/#token={token}",flush=True)
        print("Do not share this URL. Ctrl+C stops the server.",flush=True)
        server.serve_forever()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",required=True)
    p.add_argument("command",choices=["serve","link-authors","hash-media"])
    p.add_argument("--port",type=int,default=8765)
    a=p.parse_args();w=Workspace(a.config)
    try:
        if a.command=="serve":serve(w,a.port)
        elif a.command=="link-authors":print(json.dumps({"linked":w.link_authors()}))
        else:print(json.dumps(w.hash_all()))
    finally:w.db.close()
