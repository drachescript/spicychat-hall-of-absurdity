"""Local read-only personal conversation review with separately saved decisions."""
import argparse
import json
import secrets
import sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs
from contextlib import closing
from tools.personal_import import outside

HTML="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hall — Personal review</title><link rel="stylesheet" href="/style.css"><script defer src="/app.js"></script></head><body><header><h1>Personal conversation review</h1><p>Local only. Alternative responses and incomplete histories are explicitly labeled. No automatic publication.</p></header><main><section><h2>Review leads</h2><label>Search conversations or text <input id="q" maxlength="250"></label><button id="search">Search</button><button id="prev">Previous</button><button id="next">Next</button><div id="results"></div></section><section><h2>Conversation context</h2><div id="context"></div><button id="older">Older</button><button id="newer">Newer</button><label>Decision <select id="status"><option>unreviewed</option><option>candidate</option><option>rejected</option><option>needs-context</option></select></label><label>Notes <textarea id="notes"></textarea></label><button id="save">Save private decision</button></section></main><p id="notice" role="status"></p></body></html>"""
CSS="""*{box-sizing:border-box}html{color-scheme:dark;background:#07080a;color:#f7f8fb;font:15px/1.5 system-ui}body{margin:0}header,section{background:#111318;border:1px solid #262b36;padding:18px}header h1{margin:0}main{display:grid;grid-template-columns:minmax(260px,1fr) minmax(0,2fr);gap:12px;padding:16px}section{border-radius:14px;min-width:0}label{display:block;margin:8px 0}input,textarea,select,button{font:inherit;color:inherit;background:#151821;border:1px solid #343b4c;border-radius:8px;padding:8px}input,textarea{width:100%}button{cursor:pointer;margin:3px}.item{padding:10px;border-top:1px solid #262b36;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}.muted{color:#969dab}.target{border:2px solid #7cb7ff}#results,#context{max-height:68vh;overflow:auto}#notice{padding:10px 20px;color:#7cb7ff}@media(max-width:700px){main{grid-template-columns:1fr}}"""
JS="""'use strict';const $=id=>document.getElementById(id),token=new URLSearchParams(location.hash.slice(1)).get('token')||'';let offset=0,focus=null,center=0;function node(tag,text,cls){const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e}function button(text,fn){const b=node('button',text);b.onclick=wrap(fn);return b}function wrap(fn){return async()=>{try{await fn()}catch(e){$('notice').textContent=e.message}}}async function api(path,p={},body){const r=await fetch(path+'?'+new URLSearchParams(p),{method:body?'POST':'GET',headers:{'X-Review-Token':token,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined});if(!r.ok)throw Error('Request rejected');return r.json()}async function list(){const r=await api('/api/list',{q:$('q').value,offset});$('results').replaceChildren();for(const x of r.rows){const e=node('div','','item');e.append(node('p',x.bot_name+' · '+x.reason,'muted'),node('p',x.preview),button('Inspect',async()=>{focus=x;center=x.position;$('status').value=x.status;$('notes').value=x.notes||'';await context()}));$('results').append(e)}$('prev').disabled=offset===0;$('next').disabled=!r.more}async function context(){if(!focus)return;const r=await api('/api/context',{cid:focus.conversation_id,pos:center});$('context').replaceChildren(node('p','Retrieved: '+r.retrieved+' · Native count: '+r.agreement+' · Ordered export, not reconstructed active branch','muted'));for(const m of r.rows){const e=node('div','','item'+(m.position===focus.position?' target':''));e.append(node('strong',m.position+' · '+m.role+' · alternative: '+(m.is_alternative===null?'unknown':m.is_alternative?'yes':'no')+(m.is_nsfw?' · flagged':' ')),node('pre',m.content||''));$('context').append(e)}}$('search').onclick=wrap(async()=>{offset=0;await list()});$('prev').onclick=wrap(async()=>{offset=Math.max(0,offset-30);await list()});$('next').onclick=wrap(async()=>{offset+=30;await list()});$('older').onclick=wrap(async()=>{center=Math.max(0,center-20);await context()});$('newer').onclick=wrap(async()=>{center+=20;await context()});$('save').onclick=wrap(async()=>{if(!focus)throw Error('Select a lead');await api('/api/decision',{}, {conversation_id:focus.conversation_id,message_id:focus.message_id,reason:focus.reason,status:$('status').value,notes:$('notes').value});$('notice').textContent='Saved privately';await list()});wrap(list)();"""

def serve(index,decisions,port):
    index=outside(index); decisions=outside(decisions)
    if not index.is_file() or index==decisions: raise ValueError("Choose distinct private index and decisions paths")
    decisions.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(index.as_uri()+"?mode=ro",uri=True)) as db, closing(sqlite3.connect(decisions)) as review:
        db.row_factory=sqlite3.Row
        review.execute("CREATE TABLE IF NOT EXISTS decisions(conversation_id TEXT,message_id TEXT,reason TEXT,status TEXT,notes TEXT,PRIMARY KEY(conversation_id,message_id,reason))")
        review.commit()
        token=secrets.token_urlsafe(32)
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,data,typ="application/json",status=200):
                if not isinstance(data,str):data=json.dumps(data,ensure_ascii=False)
                b=data.encode("utf-8")
                self.send_response(status)
                for k,v in {"Content-Type":typ,"Content-Length":str(len(b)),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"}.items():self.send_header(k,v)
                self.end_headers();self.wfile.write(b)
            def request(self,post=False):
                if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}":return self.send({},status=403)
                u=urlsplit(self.path);q=parse_qs(u.query);arg=lambda k,d="":q.get(k,[d])[0]
                static={"/":(HTML,"text/html; charset=utf-8"),"/app.js":(JS,"application/javascript"),"/style.css":(CSS,"text/css")}
                if not post and u.path in static:return self.send(*static[u.path])
                if not secrets.compare_digest(self.headers.get("X-Review-Token",""),token):return self.send({},status=403)
                if not post and u.path=="/api/list":
                    term=arg("q")[:250];offset=max(0,min(100000,int(arg("offset","0"))))
                    rows=[dict(r) for r in db.execute("""SELECT c.conversation_id,c.position,c.message_id,c.reason,v.bot_name,substr(m.content,1,300) AS preview FROM candidates c JOIN messages m USING(conversation_id,message_id) JOIN conversations v USING(conversation_id) WHERE ?='' OR instr(lower(v.bot_name),lower(?))>0 OR instr(lower(m.content),lower(?))>0 ORDER BY c.conversation_id,c.position,c.reason LIMIT 31 OFFSET ?""",(term,term,term,offset))]
                    for r in rows:
                        old=review.execute("SELECT status,notes FROM decisions WHERE conversation_id=? AND message_id=? AND reason=?",(r["conversation_id"],r["message_id"],r["reason"])).fetchone()
                        r["status"],r["notes"]=old or ("unreviewed","")
                    return self.send({"rows":rows[:30],"more":len(rows)>30})
                if not post and u.path=="/api/context":
                    cid=arg("cid");pos=max(0,int(arg("pos","0")))
                    v=db.execute("SELECT retrieved,native_count_agreement FROM conversations WHERE conversation_id=?",(cid,)).fetchone()
                    if not v:raise ValueError("Unknown conversation")
                    rows=[dict(r) for r in db.execute("SELECT position,role,content,is_alternative,is_nsfw FROM messages WHERE conversation_id=? AND position BETWEEN ? AND ? ORDER BY position",(cid,max(0,pos-10),pos+10))]
                    return self.send({"retrieved":v[0],"agreement":v[1],"rows":rows})
                if post and u.path=="/api/decision":
                    n=int(self.headers.get("Content-Length","0"))
                    if not 0<n<65536:raise ValueError("Invalid body")
                    p=json.loads(self.rfile.read(n));key=tuple(p[k] for k in ("conversation_id","message_id","reason"))
                    if p["status"] not in ("unreviewed","candidate","rejected","needs-context") or len(p["notes"])>10000 or not db.execute("SELECT 1 FROM candidates WHERE conversation_id=? AND message_id=? AND reason=?",key).fetchone():raise ValueError("Invalid decision")
                    with review:review.execute("INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?)",(*key,p["status"],p["notes"]))
                    return self.send({"ok":True})
                return self.send({},status=404)
            def do_GET(self):
                try:self.request()
                except Exception:self.send({"error":"Request rejected"},status=400)
            def do_POST(self):
                try:self.request(True)
                except Exception:self.send({"error":"Request rejected"},status=400)
        with HTTPServer(("127.0.0.1",port),Handler) as server:
            print(f"Private review: http://127.0.0.1:{server.server_port}/#token={token}",flush=True)
            server.serve_forever()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("index");p.add_argument("decisions");p.add_argument("--port",type=int,default=8766);a=p.parse_args();serve(a.index,a.decisions,a.port)
