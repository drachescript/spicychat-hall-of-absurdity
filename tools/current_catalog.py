"""Retrieve the already-public catalog for site-only deployments. Fail closed."""
import argparse
import json
import urllib.request
from pathlib import Path
from tools.catalog import validate

URL = "https://spicychat-funny.dragongraf.uk/assets/catalog.json"
MAX = 32 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected catalog redirect")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    a=p.parse_args()
    opener=urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request(URL,headers={"Cache-Control":"no-cache","User-Agent":"Hall-site-update/1.0"})
    with opener.open(req,timeout=45) as response:
        data=response.read(MAX+1)
    if len(data)>MAX:raise ValueError("Published catalog too large")
    c=validate(json.loads(data))
    if not c["entries"]:raise ValueError("Refusing empty site-only catalog")
    Path(a.output).write_text(json.dumps(c,ensure_ascii=False),encoding="utf-8")
    print("Preserved",len(c["entries"]),"published entries")
if __name__=="__main__":main()
