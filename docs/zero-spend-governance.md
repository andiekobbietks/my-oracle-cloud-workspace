# OCI Zero-Spend Governance

**Status:** Guardrails proposed; cloud deployment disabled  
**Target region:** UK South (London), `uk-london-1`  
**Hard objective:** £0.00 actual OCI expenditure

## Scope

This policy governs the initial OCI foundation intended for a single Elestio BYOVM host. It does not authorise provisioning. The canonical machine-readable policy is `policy/oci-zero-spend.json`.

## Important limitation

OCI PAYG is a metered account. No repository policy, Terraform check, budget alert, compartment quota, or GitHub Actions workflow can guarantee that the tenancy will never incur a charge. OCI budgets are alerts, not hard spending caps. IAM and quotas can reduce the set of actions available to deployment identities, but they are not a universal monetary kill switch.

Therefore this repository adopts a fail-closed deployment posture:
- no automated cloud apply;
- no deployment credentials in CI;
- no public IP, NAT gateway, load balancer, extra volume, database, pool, or paid service by default;
- unknown resource types, unknown values, or unverified pricing classifications fail validation;
- deployment remains disabled until a human has reviewed live tenancy-wide limits and billing evidence.

## PAYG A1 allowance

Oracle's current public price list states that paid tenancies receive the first 3,000 A1 OCPU-hours and 18,000 A1 GB-hours per month free, shared across Ampere A1 bare metal, VM, and container instances. Oracle's general Always Free resource page separately describes 1,500 OCPU-hours and 9,000 GB-hours. These are different published contexts; use the PAYG-specific price-list allowance for PAYG planning, but verify the current entitlement and usage in the tenancy console before deployment.

For a 31-day month, a continuously running 2-OCPU / 4-GB instance consumes 1,488 OCPU-hours and 2,976 GB-hours. This is below the PAYG published A1 compute allowances, but it does **not** prove that the tenancy has sufficient remaining shared allowance, nor does it make boot storage, public IPv4, backups, networking or other services automatically free.

Oracle references:
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://www.oracle.com/uk/cloud/price-list/

## Initial resource envelope

| Item | Policy |
|---|---:|
| Region | `uk-london-1` |
| Shape | `VM.Standard.A1.Flex` only |
| OCPU | Maximum 2 |
| RAM | Maximum 4 GB |
| Boot volume | Maximum 50 GB; must be confirmed as Always Free eligible |
| Additional block volumes | 0 |
| Public IPv4 | 0 until pricing is verified |
| NAT gateways | 0 |
| Load balancers | 0 |
| Instance pools/configurations | 0 |
| Databases | 0 |
| Elestio services | At most one, only after dashboard confirms $0 management fee |

The 50-GB boot-volume target is a proposed allocation, not a statement that it is free in every tenancy or after existing usage. Oracle's 200-GB block-volume allowance is shared across boot and block volumes in the home region; verify remaining capacity first.

## Controls

1. Keep `deployment_enabled=false` until all live checks are recorded.
2. Use a dedicated compartment and a restricted deployment identity.
3. Do not store OCI credentials in GitHub Actions.
4. Require human review of the Terraform plan JSON and current OCI price/Always Free labels.
5. Run `python3 scripts/validate-zero-spend.py --source-root .` before proposing infrastructure changes.
6. If a Terraform plan is available, run `python3 scripts/validate-zero-spend.py --plan-json plan.json`.
7. Reject unknown resource types, unknown values, resources with create/update actions outside the allowlist, or compute plans outside the A1 envelope.
8. Review actual cost analysis and invoices monthly. Alerts are detection, not prevention.

## Not covered / still requires live verification

- Current A1 usage across the entire tenancy and all A1 products.
- Remaining boot/block-volume allowance and image licensing.
- Public IPv4 and any required external connectivity charges.
- Backup destination, retention and backup storage pricing.
- Elestio's live BYOVM offer, additional service fees and backup options.
- OCI IAM policies, group membership, API keys and all existing resources.
- Any other repositories, branches, workflows or local scripts not included in this targeted change.

## Change control

This branch only prepares governance controls. It does not create OCI resources, configure account billing, change IAM, deploy Elestio, or merge itself. Keep the deployment disabled until the outstanding checks are evidenced.
