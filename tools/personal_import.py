"""Private QoL Research v2 messages-only Speed index and heuristic review leads."""
import argparse
import collections
import hashlib
import json
import re
import sqlite3
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FORMAT="ds-chat-memory-character-research-v2"
PATH=re.compile(r"conversations/([0-9a-f-]{36})/(conversation\.json|messages-(\d{4,})\.json)")
SIGNALS={
 "continuity-correction":r"\b(?:wasn.t there|isn.t here|wasn.t here|already left|already dead|not in the room|never happened|didn.t happen|was never there)\b",
 "repetition-correction":r"\b(?:stop repeating|same thing again|keep repeating|already said|said this already|how many times|asked you already)\b",
 "autonomy-correction":r"\b(?:don.t control my|stop controlling|don.t speak for me|don.t decide for me|i never said that|i didn.t say that|i didn.t do that)\b",
 "logic-correction":r"\b(?:makes no sense|doesn.t make sense|what logic|that.s not how|contradict(?:ion|ory|ing)|not a game|playing chess)\b",
 "positive-surprise":r"\b(?:actually impressed|surprisingly good|unexpectedly good|finally makes sense|that was brilliant)\b"
}
DDL="""CREATE TABLE source (sha256 TEXT PRIMARY KEY, format TEXT, manifest_summary TEXT, status TEXT);
CREATE TABLE conversations (conversation_id TEXT PRIMARY KEY, bot_id TEXT, bot_name TEXT, expected INTEGER, retrieved INTEGER, native_count_agreement TEXT, pagination_complete INTEGER, history_diagnostics TEXT);
CREATE TABLE messages (conversation_id TEXT, position INTEGER, message_id TEXT, role TEXT, content TEXT, created_at INTEGER, previous_id TEXT, is_alternative INTEGER, is_nsfw INTEGER, source_member TEXT, source_row INTEGER, PRIMARY KEY(conversation_id,message_id), UNIQUE(conversation_id,position));
CREATE TABLE candidates (conversation_id TEXT, position INTEGER, message_id TEXT, reason TEXT, status TEXT DEFAULT 'unreviewed', PRIMARY KEY(conversation_id,message_id,reason));
CREATE INDEX message_role ON messages(role);"""

def outside(path):
    p=Path(path).expanduser().resolve()
    if p==ROOT or ROOT in p.parents:raise ValueError("Private source/output must be outside repository")
    return p

def index(source,destination):
    source=outside(source);destination=outside(destination)
    if source==destination or destination.exists():raise ValueError("Choose a new private database path")
    with source.open("rb") as f: fingerprint=hashlib.file_digest(f,"sha256").hexdigest()
    destination.parent.mkdir(parents=True,exist_ok=True)
    created=False
    try:
        with zipfile.ZipFile(source) as z:
            infos=z.infolist();lookup={i.filename:i for i in infos}
            if len(lookup)!=len(infos) or len(infos)>100000:raise ValueError("Invalid ZIP members")
            if sum(i.file_size for i in infos)>4*1024**3:raise ValueError("ZIP uncompressed size exceeds limit")
            def read(name):
                if lookup[name].file_size>128*1024**2:raise ValueError("JSON member too large")
                return json.loads(z.read(name))
            manifest=read("manifest.json");s=manifest["summary"]
            if manifest["format"]!=FORMAT or s["exportMode"]!="messages-only-speed":raise ValueError("Unsupported export format")
            declared={r["path"]:r for r in manifest["files"]}
            if len(declared)!=len(manifest["files"]) or set(declared)!=set(lookup)-{"manifest.json"}:raise ValueError("Manifest file mismatch")
            groups=collections.defaultdict(dict)
            for name,r in declared.items():
                i=lookup[name]; match=PATH.fullmatch(name)
                if not match or i.file_size!=r["bytes"] or i.CRC!=r["crc32"]:raise ValueError("Member metadata mismatch")
                cid,kind,num=match.groups()
                k=int(num) if num else 0
                if k in groups[cid] or (num and k==0):raise ValueError("Duplicate chunk")
                groups[cid][k]=name
            if len(groups)!=s["throughConversation"]-s["fromConversation"]+1:raise ValueError("Conversation range mismatch")
            with destination.open("xb"):pass
            created=True
            db=sqlite3.connect(destination)
            try:
                db.executescript(DDL)
                db.execute("INSERT INTO source VALUES(?,?,?,?)",(fingerprint,FORMAT,json.dumps(s),"private-unreviewed"))
                roles=collections.Counter();agreements=collections.Counter();flags=collections.Counter();signals=collections.Counter()
                for cid,g in groups.items():
                    if 0 not in g or sorted(g)!=list(range(len(g))):raise ValueError("Missing metadata or message chunk")
                    d=read(g[0]);v=d["conversation"];h=d["history"]
                    if v["conversationId"]!=cid:raise ValueError("Conversation metadata identity mismatch")
                    db.execute("INSERT INTO conversations VALUES(?,?,?,?,?,?,?,?)",(cid,v["botId"],v["botName"],h["expected"],h["retrieved"],h["nativeCountAgreement"],int(h["complete"]),json.dumps({k:h.get(k) for k in ("evidence","countWarning","paginationEvidence")},ensure_ascii=False)))
                    agreements[h["nativeCountAgreement"]]+=1
                    pos=0
                    for k in range(1,len(g)):
                        name=g[k];o=read(name)
                        if o["conversationId"]!=cid or o["order"]!="oldest-first":raise ValueError("Chunk identity/order mismatch")
                        for j,r in enumerate(o["messages"]):
                            if r["conversation_id"]!=cid or r["role"] not in ("user","bot") or not isinstance(r["id"],str) or not r["id"]:raise ValueError("Invalid message identity or role")
                            if type(r["createdAt"]) is not int or type(r["is_nsfw"]) is not bool:raise ValueError("Unexpected message fields")
                            content=r.get("content")
                            if content is not None and not isinstance(content,str):raise ValueError("Unexpected content")
                            alt=r.get("is_alternative")
                            if alt is not None and type(alt) is not bool:raise ValueError("Unexpected alternative flag")
                            db.execute("INSERT INTO messages VALUES(?,?,?,?,?,?,?,?,?,?,?)",(cid,pos,r["id"],r["role"],content,r["createdAt"],r.get("prev_id"),None if alt is None else int(alt),int(r["is_nsfw"]),name,j))
                            roles[r["role"]]+=1;flags[str(alt)]+=1
                            if r["role"]=="user" and not r["is_nsfw"] and not alt and content:
                                for reason,pattern in SIGNALS.items():
                                    if re.search(pattern,content,re.I):
                                        db.execute("INSERT INTO candidates(conversation_id,position,message_id,reason) VALUES(?,?,?,?)",(cid,pos,r["id"],reason));signals[reason]+=1
                            pos+=1
                    if pos!=h["retrieved"]:raise ValueError("Retrieved message count mismatch")
                if sum(roles.values())!=s["messagesInThisPart"]:raise ValueError("Manifest message count mismatch")
                db.commit()
                if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("SQLite integrity failure")
                count=db.execute("SELECT count(*),count(distinct conversation_id) FROM candidates").fetchone()
                missing=db.execute("SELECT count(*) FROM messages a WHERE a.previous_id IS NOT NULL AND a.previous_id<>'' AND NOT EXISTS(SELECT 1 FROM messages b WHERE a.conversation_id=b.conversation_id AND a.previous_id=b.message_id)").fetchone()[0]
                return {"source_sha256":fingerprint,"conversations":len(groups),"roles":dict(roles),"native_count_agreement":dict(agreements),"alternative_flags":dict(flags),"missing_predecessor_references":missing,"candidate_signals":dict(signals),"candidate_rows":count[0],"candidate_conversations":count[1],"complete_snapshot_as_reported":s["completeSnapshot"],"history_completeness":s["nativeHistoryCompleteness"],"approved":0,"published":0}
            finally:db.close()
    except BaseException:
        if created:destination.unlink(missing_ok=True)
        raise

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source");p.add_argument("destination");a=p.parse_args();print(json.dumps(index(a.source,a.destination),indent=2))
