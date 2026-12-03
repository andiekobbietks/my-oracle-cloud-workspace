# OCI Bootstrap Agent — Purpose and Safety Boundary

This repository currently operates in **read-only inventory and policy-validation mode**. The initial AKCloud OCI deployment is not authorised.

## Current operating mode

- The OCI bootstrap shell script is read-only. It lists selected resources and writes a local inventory report.
- Passing `--apply` is deliberately rejected with a non-zero exit code.
- GitHub Actions performs static policy validation only. It receives no OCI credentials and has no cloud deployment permissions.
- Terraform source is checked against `policy/oci-zero-spend.json`.
- Terraform plans must be validated separately with `scripts/validate-zero-spend.py --plan-json <plan.json>`.
- No workflow, agent or script may provision, update or delete cloud resources under this policy.

## Why this boundary exists

The tenancy is PAYG and the operator's hard requirement is £0.00 actual OCI expenditure. Budgets and notifications are detection mechanisms, not spending caps. Terraform checks, IAM restrictions and compartment quotas reduce risk but cannot create a universal guarantee that the tenancy will never incur a charge.

## Credentials

Do not add OCI API keys, config files, private keys, or deployment secrets to GitHub Actions for this workflow. Existing Codespaces credentials, if configured, are not evidence of billing protection and must be audited separately. Never commit credentials.

## Required checks before any future deployment

1. Verify the tenancy's live A1 entitlement and shared A1 usage in the London home region.
2. Verify remaining boot/block-volume allowance and image licensing.
3. Verify public IPv4, network egress, backup and storage charges for the exact design.
4. Verify Elestio's live BYOVM price and included backup/management terms.
5. Audit tenancy-wide resources, IAM policies, groups, keys, quotas and budget notifications.
6. Review a saved Terraform plan with the fail-closed validator.
7. Obtain explicit operator approval in a separate change.
8. Keep deployment disabled until every required check is evidenced.

## Components

- `policy/oci-zero-spend.json`: machine-readable initial deployment envelope.
- `scripts/validate-zero-spend.py`: fail-closed source and Terraform-plan validator.
- `scripts/oci-bootstrap.sh`: read-only inventory only; `--apply` is blocked.
- `scripts/check-free-resources.sh`: informational inventory helper; it is not a billing audit and suppresses some CLI errors.
- `.github/workflows/zero-spend-guard.yml`: credential-free repository validation.
- `.github/workflows/oci-bootstrap-dryrun.yml`: existing manual inventory workflow; it does not provision resources.

## Change control

This governance branch does not create OCI resources, modify live IAM or billing settings, connect Elestio, or merge itself. Any future deployment capability requires a separate reviewed change and live account evidence.
