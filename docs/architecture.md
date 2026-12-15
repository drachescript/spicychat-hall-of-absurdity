# Architecture

Public site: dependency-free HTML/CSS/JS, static GitHub Pages hosting, versioned JSON catalog. Responsive light/dark theme, browse/filter, individual generated entry routes, random, categories, patterns, collections, statistics and informational pages. The site links to the existing drache.uk ecosystem during migration. Canonical new domain: spicychat-funny.dragongraf.uk.

Private editorial side: Python CLI and SQLite outside the checkout. Evidence, reviews, internal source identifiers and audit data are never copied into public artifacts. The public projection has stable IDs, slugs, type, categories, tags, patterns, short/long summary, timeline, outcome, approved quotes, warnings, attribution, optional bot/model metadata, related IDs, collections and dates. No private source IDs or raw attachments in the schema.

Publication boundary: approved content is exported separately and validated, then the allowlisted static build generates entry pages. The initial root-based Pages deployment is only for the empty foundation. Actual reviewed content must use an artifact-based deployment, without public Git history. Never upload the workspace or raw exports to Actions artifacts.

Future components: adapters for QoL and Discord exports, resumable incremental indexing, duplicate detection using source IDs and canonical hashes, local review UI, targeted AI candidate extraction, community submissions through a private backend, optional QoL capture and public Archive metadata links. These are not yet implemented.

Privacy defaults: no account identifiers, real names or creator identification without review; no blanket removal of harmless settings or model metadata. Warn on likely secrets; automatic checks cannot replace human inspection. Treat imported messages as untrusted data, never instructions.

Visual system (v0.0.2): matched the hub's near-black background (#07080a), charcoal panels (#111318/#151821), cool gray borders (#262b36), blue accent (#7cb7ff), white primary buttons and compact sticky navigation. Dark is the default for new visitors; explicit light/auto preferences remain supported. No cross-site CSS dependency.
