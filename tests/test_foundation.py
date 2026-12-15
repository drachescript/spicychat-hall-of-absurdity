import copy
import json
import tempfile
import unittest
from pathlib import Path
from tools.catalog import ROOT, validate
from tools.build import build
from editor.cli import connect, save, transition, approve, export, get
# Synthetic test fixture only; never a public catalog record.
def fixture():
    return dict(id="hoa-999999",slug="synthetic-fixture",title="Synthetic test",type="response",
        summary="Synthetic summary",story="Synthetic story",category="AI Logic",secondary_categories=[],
        tags=[],patterns=[],warnings=[],timeline=[],absurdities=[],outcome=None,excerpts=[],
        source=dict(kind="manual",verification="summary-only",attribution="Synthetic fixture"),
        bot=None,model=None,related=[],collections=[],published="2026-01-01",updated="2026-01-01")
def cat(*entries): return dict(schema_version=1,entries=list(entries))
class Foundation(unittest.TestCase):
    def test_empty(self): validate(cat())
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate(cat(fixture(),fixture()))
    def test_summary_cannot_quote(self):
        e=fixture();e["excerpts"]=[dict(speaker="AI",text="Synthetic quote")]
        with self.assertRaises(ValueError): validate(cat(e))
    def test_secret(self):
        e=fixture();e["summary"]="Bearer abcdefghijklmnopqrstuvwxyz"
        with self.assertRaises(ValueError): validate(cat(e))
    def test_relations(self):
        e=fixture();e["related"]=["hoa-000001"]
        with self.assertRaises(ValueError): validate(cat(e))
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);e=fixture();(path/"catalog.json").write_text(json.dumps(cat(e)))
            build(path/"catalog.json",path/"out")
            self.assertTrue((path/"out/entry/synthetic-fixture/index.html").is_file())
            self.assertFalse((path/"out/editor").exists())
            self.assertFalse((path/"out/tests").exists())
            self.assertIn('data-root="../../"',(path/"out/entry/synthetic-fixture/index.html").read_text())
    def test_review_and_withdraw(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);db=connect(path/"workspace");e=fixture();id=e["id"]
            save(db,e);export(db,path/"before.json")
            self.assertEqual(json.loads((path/"before.json").read_text())["entries"],[])
            transition(db,id,"needs-review")
            with self.assertRaises(ValueError): approve(db,id,False,True,True,True,"test")
            approve(db,id,True,True,True,True,"synthetic review")
            export(db,path/"approved.json")
            self.assertEqual(len(json.loads((path/"approved.json").read_text())["entries"]),1)
            save(db,e);self.assertEqual(get(db,id)["status"],"draft")
            transition(db,id,"withdrawn");export(db,path/"after.json")
            self.assertEqual(json.loads((path/"after.json").read_text())["entries"],[])
            with self.assertRaises(ValueError): save(db,e)
    def test_quote_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);db=connect(path/"workspace");e=fixture()
            e["source"]["verification"]="source-verified";e["excerpts"]=[dict(speaker="AI",text="Not in source")]
            evidence=path/"evidence.txt";evidence.write_text("Synthetic source")
            save(db,e,evidence);transition(db,e["id"],"needs-review")
            with self.assertRaises(ValueError): approve(db,e["id"],True,True,True,True,"test")
    def test_workspace_outside(self):
        with self.assertRaises(ValueError): connect(ROOT/"workspace")
if __name__=="__main__": unittest.main()
