# Source import contract

A real Discrub HTML ZIP export has been inspected. The first private Discord indexer is implemented; QoL Research v2 messages-only Speed now has a dedicated adapter; remaining formats are unverified. Do not guess field mappings or claim unsupported formats.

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


## QoL Research v2 — private personal conversation index

    python -m tools.personal_import "D:/HallPrivate/research.zip" "D:/HallPrivate/personal.sqlite3"

Standard-library-only Python 3.11+. Supports the observed ds-chat-memory-character-research-v2 messages-only-speed ZIP part format, manifest membership and CRC metadata validation, chronological chunks, original message IDs, roles, predecessor references, tri-state alternative flags, timestamps and exact source row locations. No guessing active branches. Missing predecessor references are diagnostic, not reconstructed. No user Persona data, creator usernames, remote media fetches or unrelated fields are copied; original ZIP remains the evidence for additional fields. Import requires a new destination and does not yet merge multiple parts.

The initial supplied snapshot: 4,160 conversations, 135,289 messages (59,112 user, 76,177 bot), 2,151 native-count discrepancies; retrieved counts reconcile. Complete snapshot status does not independently prove native history completeness.

A conservative heuristic marks unflagged user messages containing possible continuity, repetition, autonomy, logic or positive-surprise signals. These are private unreviewed leads, not verified incidents; flagged content is not the only kind of sensitive content, and keyword matching misses many genuine incidents. Never treat this as content safety clearance. No summaries or quotes are automatically generated. The personal index is separate from the Discord graphical review interface until a conversation-aware adapter is added.
