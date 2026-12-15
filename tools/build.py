"""Build only explicitly allowlisted public files into an empty output directory."""
import argparse
import html
import json
import shutil
from pathlib import Path
from tools.catalog import ROOT, read_json, validate

ROUTES = ("browse", "quotes", "stories", "contradictions", "patterns", "categories",
          "collections", "random", "statistics", "about", "sources", "moderation",
          "corrections", "changelog", "submit")
FILES = ("index.html", "404.html", "CNAME", ".nojekyll", "assets/style.css",
         "assets/app.js", "assets/favicon.svg", "assets/taxonomy.json")

def build(catalog_path, output):
    catalog = validate(read_json(catalog_path))
    output = Path(output).resolve()
    if output == ROOT or output in ROOT.parents:
        raise ValueError("Output must not overwrite source")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Output must be a new or empty directory")
    output.mkdir(parents=True, exist_ok=True)
    for name in (*FILES, *(r + "/index.html" for r in ROUTES)):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    (output / "assets/catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    template = (ROOT / "browse/index.html").read_text(encoding="utf-8")
    for e in catalog["entries"]:
        title = html.escape(e["title"], quote=True) if not e["warnings"] else "Content warning"
        body = template.replace('data-page="browse"', 'data-page="entry" data-slug="' + e["slug"] + '"')
        body = body.replace('data-root="../"', 'data-root="../../"').replace('href="../', 'href="../../').replace('src="../', 'src="../../')
        body = body.replace("<title>Browse ·", "<title>" + title + " ·").replace("<h1>Browse</h1>", "<h1>" + title + "</h1>")
        target = output / "entry" / e["slug"] / "index.html"
        target.parent.mkdir(parents=True)
        target.write_text(body, encoding="utf-8")
    print("Built", len(catalog["entries"]), "entries at", output)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--catalog", default=ROOT / "assets/catalog.json")
    p.add_argument("--output", default=ROOT / "dist")
    a = p.parse_args()
    build(a.catalog, a.output)
