# Local review workspace — initial implementation

Use Python 3.11+, install requirements-review.txt and keep config, source ZIPs, existing indexed databases, working SQLite files and reviewed media **outside the public checkout**.

    python -m pip install -r requirements-review.txt
    python -m editor.review --config D:/HallPrivate/review-config.json link-authors
    python -m editor.review --config D:/HallPrivate/review-config.json hash-media
    python -m editor.review --config D:/HallPrivate/review-config.json serve

Open the exact loopback URL printed in the terminal. It includes a random session token in the fragment; never share it. No remote access, cloud processing or public deployment. Ctrl+C stops the server.

Config example (replace paths; do not commit real account identifiers):

    {
      "workspace": "D:/HallPrivate/review",
      "owner": {"account_id": "YOUR_DISCORD_NUMERIC_ID", "display_name": "DragonGraf"},
      "sources": [
        {"key": "bots", "label": "Shit Bots Say", "subject": "ai-response", "index": "D:/HallPrivate/bots.sqlite3", "archive": "D:/HallPrivate/bots.zip"},
        {"key": "creators", "label": "Shit Creators DO", "subject": "creator-decision", "index": "D:/HallPrivate/creators.sqlite3", "archive": "D:/HallPrivate/creators.zip"}
      ]
    }

Owner is optional. Only use an account you control. The ZIP SHA-256 must match the indexed source. The original indexes are opened read-only. The review DB is separate. The source IDs, raw owner text, author mapping, consent notes and image copies are private.

Features: searchable message list, attachment-only filter, replies, image previews re-encoded without metadata, crop and opaque rectangular redaction, private saved PNG copies, grouping across sources, manual candidate summary and notes, candidate statuses, separate subject classification, consent and approval controls, revocation, and exact-byte media duplicate indexing. Non-image and oversized attachments are not previewed. No OCR or AI summaries. Cropped/redacted images remain unapproved evidence; review all identifying details manually.

Contributor identity: a randomly generated opaque contributor ID, not a Discord snowflake or hash of it. Mapping is retained locally. Default anonymous. Only explicitly consenting contributors can be registered; display name and moderator approval are separate from consent. Only exact explicit author attributes are linked, not grouped messages lacking an explicit author. Owner text is retained privately for explicitly matched posts. Opt-in names never authorize disclosure of other people or private information. Contributor-provided avatar upload and separate consent/review are supported locally. Images are re-encoded to PNG and limited to 512 pixels on the longer side. No Discord CDN URL or avatar file is exposed publicly; public profile rendering remains future work. Revocation hides local attribution; future public deployment must remove corresponding profile and entry attribution when revoked. The owner config initializes the owner profile only if absent; it does not override later revocation.

The review tool is not the publication tool. "Ready for editor" is not approval. Move a reviewed candidate manually into the existing editor.cli workflow, verify original evidence, permission, privacy, exact quotes and warnings, then export approved public JSON. No public schema migration, candidate-to-draft conversion, image publication or public contributor registry yet. User-only JSON export mapping is deferred until the real format is supplied.

The author matching and image tools are initial implementations; test locally before using them as the sole review record. No automated personal JSON importer has been claimed.
