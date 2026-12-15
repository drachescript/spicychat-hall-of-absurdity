"""Private Discrub HTML ZIP index. Never publishes or extracts media."""
import argparse
import hashlib
import json
import re
import sqlite3
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from bs4 import BeautifulSoup

PAGE = re.compile(r'(?:^|/)[^/]+-page-\d+\.html$', re.I)
ID = re.compile(r'^[0-9]{15,22}$')

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()

def outside(path, repo):
    p=Path(path).expanduser().resolve()
    if p==repo or repo in p.parents: raise ValueError('Private data must be outside checkout')
    return p

def index(source, destination, repo=None):
    repo=Path(repo or Path(__file__).resolve().parents[1]).resolve()
    source=outside(source,repo); destination=outside(destination,repo)
    if destination.exists(): raise FileExistsError('Use a new destination; original index is preserved')
    fingerprint=digest(source)
    records={}; names=set(); pages=[]; avatars=0; media=0
    with zipfile.ZipFile(source) as z:
        members=z.infolist(); lookup={i.filename:i for i in members}
        if len(lookup)!=len(members): raise ValueError('Duplicate ZIP members')
        if len(members)>100000: raise ValueError('Too many ZIP members')
        for i in members:
            parts=PurePosixPath(i.filename).parts
            if 'avatars' in parts: avatars+=1
            if 'media' in parts: media+=1
        for i in members:
            if not PAGE.search(i.filename): continue
            if i.file_size>100*1024*1024: raise ValueError('HTML page too large')
            soup=BeautifulSoup(z.read(i),'html.parser')
            nodes=soup.select('main .message[data-message-id]')
            if not nodes: continue
            pages.append(i.filename)
            for a in soup.select('.author,.reply-author,.user-mention'):
                name=a.get_text(strip=True).lstrip('@')
                if name: names.add(name)
            for img in soup.select('img.avatar[alt],img.reply-avatar-img[alt]'):
                if img['alt'].strip(): names.add(img['alt'].strip())
            for m in nodes:
                mid=m['data-message-id']
                if not ID.fullmatch(mid): raise ValueError('Unexpected message ID')
                if mid in records: raise ValueError('Duplicate message ID across pages')
                t=m.select_one('.message-text'); ts=m.select_one('.timestamp,.grouped-timestamp'); reply=m.select_one('.reply-bar')
                if t:
                    for tag in t.select('script,style,iframe,object,embed'): tag.decompose()
                    for tag in t.select('.user-mention'): tag.replace_with('[participant]')
                    for tag in t.select('img'): tag.replace_with('[emoji]')
                    for tag in t.select('br'): tag.replace_with('\n')
                text=t.get_text() if t else ''
                attachments=[]
                for a in m.select('.attachment-name[href]'):
                    href=a['href']; u=urlsplit(href); member=None
                    if not u.scheme and not u.netloc:
                        rel=PurePosixPath(unquote(u.path)); p=PurePosixPath(i.filename).parent / rel
                        if not rel.is_absolute() and '..' not in p.parts and 'media' in p.parts and str(p) in lookup:
                            member=str(p)
                    attachments.append({'member':member,'size':lookup[member].file_size if member else None,'available':member is not None})
                target=reply.get('data-target-id') if reply else None
                records[mid]=(ts.get_text(strip=True) if ts else None,text, bool(reply),target if target and ID.fullmatch(target) else None,attachments,bool(m.select_one('.embeds')),i.filename)
    if not records: raise ValueError('No supported Discrub message pages found')
    # Best-effort removal of observed display names and obvious identifying links. This is NOT publication clearance.
    terms=sorted((re.escape(n) for n in names if len(n)>=2),key=len,reverse=True)
    name_re=re.compile(r'(?<!\w)(?:'+'|'.join(terms)+r')(?!\w)',re.I) if terms else None
    def sanitize(t):
        t=re.sub(r'<@!?\d+>|<@&\d+>', '[participant]',t)
        t=re.sub(r'https?://[^\s<>]+','[link omitted]',t,flags=re.I)
        t=re.sub(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b','[email omitted]',t)
        t=re.sub(r'(?<!\d)\d{15,22}(?!\d)','[identifier omitted]',t)
        return name_re.sub('[participant]',t) if name_re else t
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('xb'): pass
    try:
        with sqlite3.connect(destination) as db:
            db.executescript('''CREATE TABLE source (sha256 TEXT PRIMARY KEY, format TEXT, message_count INTEGER, status TEXT);
CREATE TABLE messages (message_id TEXT PRIMARY KEY, position INTEGER UNIQUE, timestamp_as_exported TEXT, text_for_private_review TEXT, is_reply INTEGER, reply_to TEXT, has_embed INTEGER, source_page TEXT, status TEXT CHECK(status='unreviewed'));
CREATE TABLE attachments (message_id TEXT, ordinal INTEGER, zip_member TEXT, size_bytes INTEGER, available INTEGER, PRIMARY KEY(message_id, ordinal));''')
            db.execute('INSERT INTO source VALUES(?,?,?,?)',(fingerprint,'discrub-html-zip',len(records),'private-unreviewed'))
            for pos,mid in enumerate(sorted(records,key=int)):
                ts,text,is_reply,target,atts,embed,page=records[mid]
                db.execute('INSERT INTO messages VALUES(?,?,?,?,?,?,?,?,?)',(mid,pos,ts,sanitize(text),is_reply,target,embed,page,'unreviewed'))
                db.executemany('INSERT INTO attachments VALUES(?,?,?,?,?)',[(mid,j,a['member'],a['size'],a['available']) for j,a in enumerate(atts)])
    except BaseException:
        destination.unlink(missing_ok=True);raise
    return {'format':'discrub-html-zip','source_sha256':fingerprint,'pages':len(pages),'messages':len(records),'with_attachments':sum(bool(r[4]) for r in records.values()),'attachment_references':sum(len(r[4]) for r in records.values()),'available_local_attachments':sum(a['available'] for r in records.values() for a in r[4]),'reply_messages':sum(r[2] for r in records.values()),'linked_replies':sum(r[3] in records for r in records.values()),'avatar_files_skipped':avatars,'media_files_not_extracted':media,'approved':0,'published':0,'status':'private-unreviewed'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('destination');a=p.parse_args();print(json.dumps(index(a.source,a.destination),indent=2))
