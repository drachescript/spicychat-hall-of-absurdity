"""Validate the public catalog. No private input is deployed."""
import json
import re
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/public-catalog-v1.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
SECRET = re.compile(r"(?i)(?:bearer\s+[a-z0-9._~-]{12,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}|(?:access_token|refresh_token|api_key|password)\s*[:=]\s*\S{8,}|[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})")

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def validate(catalog):
    try:
        VALIDATOR.validate(catalog)
    except ValidationError as exc:
        # Do not include the submitted instance or its private contents in CI logs.
        raise ValueError("Public catalog failed schema validation: " + str(exc.validator)) from None
    entries = catalog["entries"]
    ids = {e["id"] for e in entries}
    slugs = {e["slug"] for e in entries}
    if len(ids) != len(entries) or len(slugs) != len(entries):
        raise ValueError("Duplicate public ID or slug")
    for e in entries:
        if e["source"]["verification"] == "summary-only" and e["excerpts"]:
            raise ValueError("Summary-only entry cannot include quotes")
        if e["id"] in e["related"] or not set(e["related"]) <= ids:
            raise ValueError("Unknown or self-related entry: " + e["id"])
        if e["published"] > e["updated"]:
            raise ValueError("Updated date precedes publication")
        if e["category"] in e["secondary_categories"]:
            raise ValueError("Primary category repeated")
        if SECRET.search(json.dumps(e, ensure_ascii=False)):
            raise ValueError("Potential secret or personal email: " + e["id"])
    return catalog

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("catalog", nargs="?", default=ROOT / "assets/catalog.json")
    a = p.parse_args()
    c = validate(read_json(a.catalog))
    print("Validated", len(c["entries"]), "public entries")
