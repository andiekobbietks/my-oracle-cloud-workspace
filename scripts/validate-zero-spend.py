#!/usr/bin/env python3
"""Fail-closed static and Terraform-plan guard for the initial OCI zero-spend scope.

This is a repository guardrail, not an OCI billing cap. It deliberately rejects
unknown resource types and unknown plan values.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

POLICY_PATH = Path("policy/oci-zero-spend.json")
SHAPES_PATH = Path("config/allowed_shapes.json")


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read valid JSON from {path}: {exc}") from exc


def fail(message: str, errors: list[str]) -> None:
    errors.append(message)


def validate_source(root: Path, policy: dict, errors: list[str]) -> None:
    allowed = set(policy["allowed_terraform_resource_types"])
    denied = set(policy["denied_terraform_resource_types"])
    tf_files = sorted(root.rglob("*.tf"))
    for path in tf_files:
        if any(part in {".terraform", ".git"} for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8")
        # Only Terraform resource declarations at the start of a line; comments
        # are excluded. Data sources are read-only and are not resource creates.
        for match in re.finditer(r'^\s*resource\s+"([^"]+)"\s+"([^"]+)"\s*\{', text, re.M):
            resource_type, resource_name = match.groups()
            rel = path.relative_to(root)
            if resource_type in denied or resource_type not in allowed:
                fail(f"{rel}: resource {resource_type}.{resource_name} is not allowlisted", errors)

    shapes = load_json(root / SHAPES_PATH)
    expected = policy["allowed_shapes"]
    if shapes.get("allowed_shapes") != expected:
        fail(f"{SHAPES_PATH} must exactly match policy allowlist {expected}", errors)


def nested_get(obj: dict, *keys):
    cur = obj
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    return cur


def validate_plan(plan_path: Path, policy: dict, errors: list[str]) -> None:
    plan = load_json(plan_path)
    changes = plan.get("resource_changes")
    if not isinstance(changes, list):
        fail("Terraform plan JSON has no resource_changes array", errors)
        return

    allowed = set(policy["allowed_terraform_resource_types"])
    limits = policy["limits"]
    for item in changes:
        if not isinstance(item, dict):
            fail("Malformed resource_changes entry", errors)
            continue
        actions = nested_get(item, "change", "actions")
        if not isinstance(actions, list):
            fail(f"{item.get('address', '<unknown>')}: missing/unknown actions", errors)
            continue
        if not any(action in {"create", "update"} for action in actions):
            continue
        if policy.get("deployment_enabled") is not True:
            fail(f"{item.get('address', '<unknown>')}: all create/update actions are blocked while deployment_enabled=false", errors)
            continue
        resource_type = item.get("type")
        address = item.get("address", "<unknown>")
        if resource_type not in allowed and resource_type != "oci_core_instance":
            fail(f"{address}: resource type {resource_type!r} is not allowed", errors)
            continue
        if resource_type == "oci_core_instance":
            values = nested_get(item, "change", "after")
            if not isinstance(values, dict):
                fail(f"{address}: unknown planned instance values", errors)
                continue
            if values.get("shape") != "VM.Standard.A1.Flex":
                fail(f"{address}: only VM.Standard.A1.Flex is permitted", errors)
            shape = values.get("shape_config")
            if isinstance(shape, list) and shape:
                shape = shape[0]
            if not isinstance(shape, dict):
                fail(f"{address}: shape_config is unknown", errors)
                continue
            ocpus = shape.get("ocpus")
            memory = shape.get("memory_in_gbs")
            if not isinstance(ocpus, (int, float)) or ocpus <= 0 or ocpus > limits["ocpus_per_instance"]:
                fail(f"{address}: OCPU must be known and <= {limits['ocpus_per_instance']}", errors)
            if not isinstance(memory, (int, float)) or memory <= 0 or memory > limits["memory_gb_per_instance"]:
                fail(f"{address}: RAM must be known and <= {limits['memory_gb_per_instance']} GB", errors)
            vnic = values.get("create_vnic_details")
            if isinstance(vnic, list) and vnic:
                vnic = vnic[0]
            if not isinstance(vnic, dict) or vnic.get("assign_public_ip") is not False:
                fail(f"{address}: public IP must be explicitly false until its cost is verified", errors)
            boot = values.get("source_details")
            if isinstance(boot, list) and boot:
                boot = boot[0]
            if not isinstance(boot, dict):
                fail(f"{address}: source_details/boot volume details are unknown", errors)
            elif isinstance(boot.get("boot_volume_size_in_gbs"), (int, float)) and boot["boot_volume_size_in_gbs"] > limits["boot_volume_gb_per_instance"]:
                fail(f"{address}: boot volume exceeds {limits['boot_volume_gb_per_instance']} GB", errors)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, default=Path("."))
    parser.add_argument("--plan-json", type=Path)
    args = parser.parse_args()
    errors: list[str] = []
    try:
        policy = load_json(args.source_root / POLICY_PATH)
        if policy.get("deployment_enabled") is not False:
            fail("deployment_enabled must remain false until live billing checks are complete", errors)
        if policy.get("region") != "uk-london-1":
            fail("policy region must remain uk-london-1", errors)
        validate_source(args.source_root, policy, errors)
        if args.plan_json:
            validate_plan(args.plan_json, policy, errors)
    except (ValueError, KeyError, TypeError) as exc:
        fail(str(exc), errors)

    if errors:
        print("ZERO-SPEND VALIDATION FAILED", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("ZERO-SPEND VALIDATION PASSED")
    print("Note: this validates repository policy only; it does not guarantee zero OCI billing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
