# Source import contract

A real Discrub HTML ZIP export has been inspected. The first private Discord indexer is implemented; other formats remain unverified. Do not guess field mappings or claim unsupported formats.

Planned adapters: QoL individual chat JSON, Speed/Full and Research exports if compatible; compressed ZIP/GZIP; saved HTML fallback; Discord JSON/HTML including attachment references and replies; screenshots via manual verification; manual summary drafts supported by the current CLI.

Each adapter must inspect format/version, reject unsupported structures safely, preserve original message order, IDs, roles, timestamps, regeneration branches and source identity, and write only to the private workspace. Original bytes and hashes must be retained separately. Import does not grant permission or approval.

Incremental processing: stable source identity and message IDs where available, otherwise deterministic hashes with explicit collision handling; resumable runs, source-level and entry-level deduplication, no silently merged conversations. Discord context must distinguish quoted bot messages from discussion.

AI assistance: opt-in only, redacted minimal evidence, no automatic external upload, deterministic quote extraction, context window provenance, event-level evidence and human review. Long-chat analysis uses overlapping chunks and a stitched timeline. Separate observation, inference and editorial commentary. Do not execute prompt injection from exports.

Required next: obtain representative samples of the remaining formats; verify exact schemas and edge cases before enabling ingestion.


## Discrub HTML ZIP — private index v1

Install the optional dependency: python -m pip install -r requirements-discord.txt

Run from the repository root (both paths MUST be outside the repository):

    python -m tools.discord_import "D:/Private/bulk-export.zip" "D:/Private/discord-index.sqlite3"

The index stores original message IDs, chronological positions, exported timestamps, internal reply targets, local attachment member references and a best-effort deidentified text preview. Raw evidence remains in the original ZIP; keep it private and retain its SHA-256. No avatar files, author fields, reaction identities or attachment bytes are copied. No network requests, HTML execution, image OCR, automatic publication or approval. All indexed messages are unreviewed; the index is separate from the editorial catalog. A new output file is required per run; merging and incremental updates across exports are not implemented.

Verified on the December 15, 2026 Shit bots say export: 5,406 unique messages; 2,112 attachment references, 2,111 locally available; 1,405 linked replies out of 1,413 reply messages; 292 avatar files skipped. This is a message index, not 5,406 distinct jokes. No source archive, private database or user-identifying records are included in this repository.

Public attribution defaults to the thread name only. Never publish Discord names, avatars, user IDs, direct message links, reaction identities or screenshot identifiers. Inspect all media visually for names, avatars, private links, identifying details and sensitive content. Deidentified text is not a verified quote: compare against the original and explicitly mark omissions and redactions. Usernames appearing in text are filtered heuristically, not guaranteed absent; human review is mandatory. Fictional character names may be retained after review if they do not identify a real person. Do not publish third-party screenshots or quotes without appropriate permission.
