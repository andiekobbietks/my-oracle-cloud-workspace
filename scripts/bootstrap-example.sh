#!/usr/bin/env bash
set -euo pipefail

# This historical example previously created a compartment and Object Storage
# bucket immediately. It is intentionally disabled for the PAYG zero-spend
# governance baseline. No OCI CLI command is executed here.

cat >&2 <<'EOF'
BLOCKED: scripts/bootstrap-example.sh is a historical provisioning example.
It is disabled because this tenancy has a £0.00 actual-spend requirement.

No OCI resources were created or modified.
For read-only inventory, use scripts/oci-bootstrap.sh --dry-run.
For policy checks, use scripts/validate-zero-spend.py.

Do not re-enable this example without a separate reviewed governance change.
EOF

exit 4
