# SpicyChat Hall of Absurdity

Artificial intelligence. Questionable intelligence.

**Website:** https://spicychat-funny.dragongraf.uk/  
**Version:** v0.0.5 — review and publication preparation  
**Maintainer:** DragonGraf. Independent, unofficial community project.

A searchable, curated collection of funny, dumb, contradictory and surprisingly brilliant AI roleplay moments. The initial catalog is intentionally empty. Future expansion will distinguish creator decisions, Archive findings and platform behavior from model-generated responses; see the roadmap.

## Local development

Python 3.11+ and a modern browser.

    python -m pip install -r requirements.txt
    python -m tools.catalog
    python -m unittest discover -s tests -v
    python -m tools.build --output dist
    python -m http.server 8000 --directory dist

Open http://localhost:8000/. The static root also works with the currently configured GitHub Pages branch deployment. Do not store private data anywhere under this repository, including ignored directories.

## Private editorial workspace

Use a directory **outside** the repository, e.g. on Windows:

    python -m editor.cli --workspace D:/HallPrivate init
    python -m editor.cli --workspace D:/HallPrivate list

The local CLI supports manual drafts, evidence text, review state, explicit approval, audit history, withdrawal and approved-only JSON export. It is not a web server and is not deployed. See [editorial workflow](docs/editorial.md).

## Publication

The checked-in catalog is empty and is not a publishing destination for real entries. The static builder uses an explicit public-file allowlist and never copies private evidence or editorial state. Before publishing actual reviewed stories, switch GitHub Pages to an artifact-based deployment with a private approved-content input; do not commit entries to public Git history. See [deployment](docs/deployment.md).

## Roadmap

See [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [source import contract](docs/imports.md), [editorial workflow](docs/editorial.md) and [changelog](CHANGELOG.md).

Nothing is imported or published automatically. AI summaries cannot substitute for source verification. Real exports, tokens, private conversations and Discord attachments must never be committed to this repository.

## Personal conversation review

    python -m editor.personal_review D:/HallPrivate/personal.sqlite3 D:/HallPrivate/personal-decisions.sqlite3

Open the private loopback URL printed by the server. Review leads with surrounding context, alternative flags and native-count diagnostics. Decisions stay in a separate private database. No content is published by this tool. See the deployment guide for the manual approved-catalog Pages workflow.
