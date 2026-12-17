# Deployment

Domain: spicychat-funny.dragongraf.uk. GitHub repository: drachescript/spicychat-hall-of-absurdity. Cloudflare CNAME spicychat-funny → drachescript.github.io, DNS only. Preserve the existing CNAME file. Verify the domain and enable HTTPS in GitHub Pages.

Current foundation: Settings → Pages → Deploy from a branch → main / (root). The empty catalog is safe to serve; all checked-in code and synthetic tests are public by design. Never put actual source data, private drafts or approved real entries in the public checkout.

Future content deployment: choose Settings → Pages → GitHub Actions, after an approved-content supply channel is established. The deployment job must build from reviewed public JSON, validate and upload only the generated static allowlist directory. Private source evidence and raw exports must never be passed to CI or exposed through logs. A manual local build is implemented now; an automated authenticated publication channel is not yet configured.

The CI workflow, if enabled, runs validation and tests only. No auto-publication of data. Use the Pages settings and deployment logs to verify availability and HTTPS.

## Manual artifact publication (v0.0.5)

The Publish reviewed catalog workflow replaces the public collection with a validated public JSON projection. In repository Settings → Pages, select GitHub Actions. Run Actions → Publish reviewed catalog → Run workflow on main; paste the complete public catalog JSON and explicitly confirm. Do not paste the evidence mapping, workspace, source exports, account IDs, or raw chats. The workflow builds the allowlisted site and deploys the Pages artifact without committing entries. The dispatch input is intended to be public content and may appear in Actions metadata; do not use it for secrets. GitHub limits dispatch inputs; larger catalogs need a separately configured approved-content delivery channel. Withdrawal requires a new full catalog omitting the entry and repairing related references, and may require cache cleanup. The workflow cannot erase third-party copies. CI validates source and runs tests independently.

## Site-only updates

A push to main can rebuild the site with the existing public catalog from the canonical Hall URL, instead of the empty checked-in fixture. The workflow rejects redirects, oversize responses, invalid schemas and empty catalogs, and shares the publication concurrency group. If the current site is unreachable, the job fails without deployment. Explicit manual publication still replaces the catalog. The 18+ declaration is a browser-level UI gate; it does not secure public JSON assets or verify age. Never publish content requiring real access controls to static Pages.
