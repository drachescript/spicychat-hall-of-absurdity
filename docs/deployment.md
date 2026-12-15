# Deployment

Domain: spicychat-funny.dragongraf.uk. GitHub repository: drachescript/spicychat-hall-of-absurdity. Cloudflare CNAME spicychat-funny → drachescript.github.io, DNS only. Preserve the existing CNAME file. Verify the domain and enable HTTPS in GitHub Pages.

Current foundation: Settings → Pages → Deploy from a branch → main / (root). The empty catalog is safe to serve; all checked-in code and synthetic tests are public by design. Never put actual source data, private drafts or approved real entries in the public checkout.

Future content deployment: choose Settings → Pages → GitHub Actions, after an approved-content supply channel is established. The deployment job must build from reviewed public JSON, validate and upload only the generated static allowlist directory. Private source evidence and raw exports must never be passed to CI or exposed through logs. A manual local build is implemented now; an automated authenticated publication channel is not yet configured.

The CI workflow, if enabled, runs validation and tests only. No auto-publication of data. Use the Pages settings and deployment logs to verify availability and HTTPS.
