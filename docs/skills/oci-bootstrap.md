# OCI Bootstrap — read-only mode

**Provisioning is disabled for the current PAYG zero-spend governance baseline.**

This skill is limited to:
- Read-only OCI resource inventory.
- Review of existing Terraform source and plan JSON.
- Running `scripts/validate-zero-spend.py`.

It must not:
- Run Terraform apply or destroy.
- Execute OCI create, update, delete, resize, or scale commands.
- Create compartments, VCNs, subnets, gateways, vaults, compute, storage, databases, public IPs, or load balancers.
- Add OCI deployment credentials to GitHub Actions.

The historical `scripts/bootstrap-example.sh` is disabled because it previously performed immediate OCI create operations.

Use `docs/zero-spend-governance.md` and `policy/oci-zero-spend.json` as the authoritative governance references. A successful static check is not a guarantee of zero OCI billing.
