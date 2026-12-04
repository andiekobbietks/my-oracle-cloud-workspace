#!/usr/bin/env bash
set -euo pipefail

# Read-only OCI inventory/report wrapper. This script never provisions resources.
# Usage: scripts/oci-bootstrap.sh --compartment COMP --resources vcn,compute --dry-run

TIMESTAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT_DIR="outputs/oci-bootstrap"
mkdir -p "$OUT_DIR"

COMPARTMENT=""
RESOURCES=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) shift ;;
    --apply)
      echo "Blocked: this repository's OCI bootstrap script is read-only. No apply path is permitted." >&2
      exit 4
      ;;
    --compartment)
      [[ $# -ge 2 ]] || { echo "Error: --compartment requires an OCID" >&2; exit 2; }
      COMPARTMENT="$2"
      shift 2
      ;;
    --resources)
      [[ $# -ge 2 ]] || { echo "Error: --resources requires a comma-separated list" >&2; exit 2; }
      RESOURCES="$2"
      shift 2
      ;;
    --help)
      echo "Usage: $0 --dry-run --compartment OCID [--resources csv]"
      echo "Read-only inventory only. --apply is deliberately blocked."
      exit 0
      ;;
    *)
      echo "Unknown arg: $1" >&2
      exit 1
      ;;
  esac
done

if [[ -z "$COMPARTMENT" ]]; then
  echo "Error: --compartment is required" >&2
  exit 2
fi

if ! command -v oci >/dev/null 2>&1; then
  echo "OCI CLI not found in PATH. Install it first." >&2
  exit 3
fi

REPORT="$OUT_DIR/inventory-$TIMESTAMP.json"
python3 - "$REPORT" "$COMPARTMENT" "$RESOURCES" "$TIMESTAMP" <<'PY'
import json, sys
path, compartment, resources, timestamp = sys.argv[1:]
payload = {
    "timestamp": timestamp,
    "compartment": compartment,
    "mode": "read-only-inventory",
    "requested_resources": [x.strip() for x in resources.split(",") if x.strip()],
    "results": [],
}
with open(path, "w", encoding="utf-8") as handle:
    json.dump(payload, handle, indent=2)
PY

echo "Read-only inventory report initialised: $REPORT"
IFS=',' read -ra REQS <<< "$RESOURCES"
for resource in "${REQS[@]}"; do
  resource=$(echo "$resource" | xargs)
  [[ -z "$resource" ]] && continue
  case "$resource" in
    vcn)
      oci network vcn list --compartment-id "$COMPARTMENT" --output table
      ;;
    compute)
      oci compute instance list --compartment-id "$COMPARTMENT" --output table
      ;;
    boot-volumes)
      oci bv boot-volume list --compartment-id "$COMPARTMENT" --output table
      ;;
    public-ips)
      oci network public-ip list --compartment-id "$COMPARTMENT" --output table
      ;;
    *)
      echo "Unknown inventory category '$resource'; refusing to guess a CLI command." >&2
      exit 5
      ;;
  esac
done

echo "Completed read-only inventory. No OCI create/update/delete command was executed."
