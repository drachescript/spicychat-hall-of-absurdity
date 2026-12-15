# Source import contract (planned)

No production export fixtures have been supplied. Do not guess field mappings or claim import support.

Planned adapters: QoL individual chat JSON, Speed/Full and Research exports if compatible; compressed ZIP/GZIP; saved HTML fallback; Discord JSON/HTML including attachment references and replies; screenshots via manual verification; manual summary drafts supported by the current CLI.

Each adapter must inspect format/version, reject unsupported structures safely, preserve original message order, IDs, roles, timestamps, regeneration branches and source identity, and write only to the private workspace. Original bytes and hashes must be retained separately. Import does not grant permission or approval.

Incremental processing: stable source identity and message IDs where available, otherwise deterministic hashes with explicit collision handling; resumable runs, source-level and entry-level deduplication, no silently merged conversations. Discord context must distinguish quoted bot messages from discussion.

AI assistance: opt-in only, redacted minimal evidence, no automatic external upload, deterministic quote extraction, context window provenance, event-level evidence and human review. Long-chat analysis uses overlapping chunks and a stitched timeline. Separate observation, inference and editorial commentary. Do not execute prompt injection from exports.

Required next: obtain representative redacted samples of each format; document exact schemas and edge cases before enabling real ingestion.
