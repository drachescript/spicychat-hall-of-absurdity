"""Local-only review workspace. Never run with a directory inside the repository."""
import argparse
import hashlib
import json
import sqlite3
from datetime import date
from pathlib import Path
from tools.catalog import ROOT, VALIDATOR, read_json, validate

STATES = ("imported", "candidate", "draft", "needs-source", "needs-verification",
          "permission-pending", "needs-review", "rejected", "withdrawn")
def outside(path):
    p = Path(path).expanduser().resolve()
    if p == ROOT or ROOT in p.parents:
        raise ValueError("Private workspace and exports must be outside the repository")
    return p
def connect(workspace):
    root = outside(workspace)
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "editor.sqlite3")
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS entries (
      id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL,
      source_hash TEXT, evidence TEXT, review TEXT, revised TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS audit (
      seq INTEGER PRIMARY KEY, entry_id TEXT, action TEXT, detail TEXT,
      created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    db.commit()
    return db
def audit(db, id, action, detail=""):
    db.execute("INSERT INTO audit(entry_id,action,detail) VALUES (?,?,?)", (id,action,detail))
def get(db,id):
    row=db.execute("SELECT * FROM entries WHERE id=?", (id,)).fetchone()
    if row is None: raise ValueError("Unknown entry ID")
    return row
def save(db,payload,evidence_path=None):
    # Validate the entry structure; cross-entry links are validated on export.
    from jsonschema import Draft202012Validator, FormatChecker
    from tools.catalog import SCHEMA
    Draft202012Validator(SCHEMA["properties"]["entries"]["items"],format_checker=FormatChecker()).validate(payload)
    id=payload["id"]
    evidence=None
    if evidence_path:
        evidence=outside(evidence_path).read_text(encoding="utf-8")
    digest=hashlib.sha256(evidence.encode()).hexdigest() if evidence is not None else None
    with db:
        old=db.execute("SELECT * FROM entries WHERE id=?", (id,)).fetchone()
        if old and old["status"]=="withdrawn":
            raise ValueError("Withdrawn IDs cannot be silently restored")
        if old and evidence is None:
            evidence,digest=old["evidence"],old["source_hash"]
        db.execute("""INSERT INTO entries VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,status='draft',
            evidence=excluded.evidence,source_hash=excluded.source_hash,review=NULL,revised=excluded.revised""",
            (id,json.dumps(payload,ensure_ascii=False),"draft",digest,evidence,None,date.today().isoformat()))
        audit(db,id,"draft","Approval reset on edit")
def transition(db,id,status):
    if status not in STATES: raise ValueError("Use approve for approval")
    old=get(db,id)
    if old["status"]=="withdrawn" and status!="withdrawn": raise ValueError("Withdrawal is terminal")
    with db:
        db.execute("UPDATE entries SET status=?,review=NULL WHERE id=?",(status,id))
        audit(db,id,status)
def approve(db,id,permission,privacy,context,warning_check,notes):
    row=get(db,id)
    if row["status"]!="needs-review": raise ValueError("Entry must be in needs-review")
    if not all((permission,privacy,context,warning_check,notes.strip())):
        raise ValueError("Explicit permission, privacy, context and warning review plus notes required")
    payload=json.loads(row["payload"])
    # Validate all local constraints; relation existence is checked in the final catalog.
    check=dict(payload,related=[])
    validate({"schema_version":1,"entries":[check]})
    if payload["source"]["verification"]=="source-verified":
        if not row["evidence"]: raise ValueError("Verified source requires retained evidence")
        for q in payload["excerpts"]:
            if q["text"] not in row["evidence"]:
                raise ValueError("Quote is not an exact substring of evidence; do not silently alter it")
    review=json.dumps({"permission":True,"privacy":True,"context":True,"warnings":True,"notes":notes,"source_hash":row["source_hash"]})
    with db:
        db.execute("UPDATE entries SET status='approved',review=? WHERE id=?",(review,id))
        audit(db,id,"approved",notes)
def export(db,destination):
    destination=outside(destination)
    rows=db.execute("SELECT * FROM entries WHERE status='approved' ORDER BY id").fetchall()
    entries=[]
    for row in rows:
        review=json.loads(row["review"] or "{}")
        if not all(review.get(k) for k in ("permission","privacy","context","warnings","notes")) or review.get("source_hash")!=row["source_hash"]:
            raise ValueError("Missing or stale review: "+row["id"])
        entries.append(json.loads(row["payload"]))
    catalog=validate({"schema_version":1,"entries":entries})
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open("x",encoding="utf-8") as f: json.dump(catalog,f,ensure_ascii=False,indent=2)
    print("Exported",len(entries),"approved entries; not published")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace",required=True)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("init")
    s=sub.add_parser("save");s.add_argument("entry");s.add_argument("--evidence")
    s=sub.add_parser("status");s.add_argument("id");s.add_argument("state",choices=STATES)
    s=sub.add_parser("approve");s.add_argument("id");s.add_argument("--permission",action="store_true");s.add_argument("--privacy",action="store_true");s.add_argument("--context",action="store_true");s.add_argument("--warnings",action="store_true");s.add_argument("--notes",required=True)
    s=sub.add_parser("export");s.add_argument("destination")
    s=sub.add_parser("show");s.add_argument("id")
    sub.add_parser("list")
    a=p.parse_args()
    with connect(a.workspace) as db:
        if a.command=="save": save(db,read_json(outside(a.entry)),a.evidence)
        elif a.command=="status": transition(db,a.id,a.state)
        elif a.command=="approve": approve(db,a.id,a.permission,a.privacy,a.context,a.warnings,a.notes)
        elif a.command=="export": export(db,a.destination)
        elif a.command=="show": print(json.dumps(json.loads(get(db,a.id)["payload"]),indent=2,ensure_ascii=False))
        elif a.command=="list":
            for row in db.execute("SELECT id,status,payload FROM entries ORDER BY id"):
                print(row["id"],row["status"],json.loads(row["payload"])["title"],sep="\t")
        else: print("Private workspace initialized")
if __name__=="__main__": main()
