---
title: oci-bootstrap
name: oci-bootstrap
description: "Read-only OCI inventory and zero-spend policy validation. Provisioning is disabled."
summary: "Inspect OCI resources and validate proposed Terraform plans; never provision."
tags:
  - oci
  - bootstrap
  - zero-spend
usage: "Use only for read-only inventory and policy validation. Do not create, update, or delete OCI resources."
applyTo:
  - terraform/**
  - infra/**
  - scripts/**
inputs:
  - name: compartment
    required: true
    description: Target compartment OCID for read-only inventory
  - name: resources
    required: false
    description: Read-only inventory categories only
  - name: plan_json
    required: false
    description: Existing Terraform plan JSON to validate without applying
outputs:
  - name: audit
    description: Read-only inventory or policy validation result
do_not_edit_paths:
  - .github/workflows/**
  - .github/actions/**
  - .github/skills/**
  - infra/**
  - terraform/**
  - scripts/**
  - secrets/**
  - credentials/**
  - cloud-credentials/**
  - "**/*.pem"
  - "**/*.key"
  - "**/*.p12"
  - .env*
  - .docker/config.json
  - kms/**
  - keys/**
  - ci/**
---
# Mandatory safety boundary

**Provisioning is disabled.** Do not invoke Terraform apply, OCI create/update/delete commands, Resource Manager apply jobs, or any deployment workflow. Do not request or use cloud credentials to provision resources.

## Allowed operations

1. Read-only OCI inventory commands.
2. Read existing Terraform source and plan JSON.
3. Run `python3 scripts/validate-zero-spend.py --source-root .`.
4. Validate an existing plan with `python3 scripts/validate-zero-spend.py --plan-json plan.json`.

## Denied operations

- Any OCI resource creation, update, deletion, resize, or scale operation.
- Terraform apply, destroy, import or state mutation.
- Creating public IPs, NAT gateways, load balancers, additional volumes, databases, instance pools, or non-allowlisted compute.
- Adding OCI credentials or secrets to GitHub Actions.
- Treating budget alerts, quota policies or repository checks as a guaranteed spending cap.

If a user later requests deployment, stop and require a separate, explicit governance review with live billing evidence. This skill does not grant deployment authority.
