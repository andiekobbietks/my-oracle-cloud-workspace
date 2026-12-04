# OCI Bootstrap SOP — Read-only mode

**Provisioning is currently disabled.** This tenancy is PAYG and the operator's hard requirement is £0.00 actual OCI expenditure.

1. Use `scripts/oci-bootstrap.sh --dry-run` only for read-only inventory.
2. The script rejects `--apply`.
3. Do not execute `scripts/bootstrap-example.sh`; it is deliberately disabled because its historical version created a compartment and Object Storage bucket.
4. Run `python3 scripts/validate-zero-spend.py --source-root .` to validate the repository policy.
5. Validate any existing Terraform plan JSON before review. A passing repository check is not a billing guarantee.
6. Do not use Terraform apply, OCI create/update/delete commands, or OCI Resource Manager apply jobs.

A future deployment requires a separate change that records live tenancy-wide A1 usage, boot/block storage allowance, image licensing, public IPv4 and egress pricing, backups, Elestio charges, IAM restrictions, and explicit operator approval.

See `docs/zero-spend-governance.md` for the canonical policy and limitations.
