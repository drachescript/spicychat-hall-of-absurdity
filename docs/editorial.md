# Editorial workflow

1. Create an external workspace using the CLI init command. Keep backups encrypted/private.
2. Prepare a public-projection draft JSON matching the entry definition in schemas/public-catalog-v1.json. Use a unique stable hoa-NNNNNN ID and a readable slug. No example story is shipped.
3. Save the draft with optional retained plain-text evidence:
   
       python -m editor.cli --workspace D:/HallPrivate save D:/HallPrivate/draft.json --evidence D:/HallPrivate/evidence.txt

4. Inspect the entry with show ID. Set status with status ID needs-review. Other states include imported, candidate, draft, needs-source, needs-verification, permission-pending, rejected and withdrawn.
5. Verify the source, context, permission to publish, privacy, attribution and content warnings. Summary-only entries cannot contain excerpts. Source-verified quotes must be exact substrings of evidence. The current foundation intentionally rejects altered/redacted quotes; structured excerpt span/redaction support is deferred until source formats are inspected. Human reviewers must check speaker attribution and surrounding context. Do not invent events or silently rewrite quotes.
6. Explicitly approve:

       python -m editor.cli --workspace D:/HallPrivate approve hoa-000001 --permission --privacy --context --warnings --notes "Record actual review details"

7. Export a new file outside the checkout:

       python -m editor.cli --workspace D:/HallPrivate export D:/HallPrivate/approved.json
       python -m tools.build --catalog D:/HallPrivate/approved.json --output D:/HallPrivate/public-build

   Export does not publish. Editing a draft invalidates approval. Withdrawal excludes the record from future exports; withdrawal of a live entry requires redeploying the corrected artifact, reviewing related links, and considering caches. The CLI does not track actual remote publication yet.

Content rules: report model behavior without harassing creators; contributors must give permission, public Discord membership alone is not consent. Mark summary-only reports; no fictional transcript presented as real. Avoid identifying personal details. Use warnings for disturbing, explicit, or potentially sensitive subject matter. Never publish sexual content involving minors. Quotes and story metadata must be reviewed together. A dedicated private corrections/submission channel is pending.
