from __future__ import annotations

import ipaddress
import json
import sys
from pathlib import Path
from typing import Any

import yaml


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def find_cidr_overlaps(subnets: list[str]) -> list[dict[str, str]]:
    networks = [(s, ipaddress.ip_network(s, strict=False)) for s in subnets]
    overlaps: list[dict[str, str]] = []
    for i in range(len(networks)):
        for j in range(i + 1, len(networks)):
            s1, n1 = networks[i]
            s2, n2 = networks[j]
            if n1.overlaps(n2):
                overlaps.append({"subnet_a": s1, "subnet_b": s2})
    return overlaps


def diff_device(desired: dict[str, Any], live: dict[str, Any]) -> dict[str, Any]:
    desired_vlans = {str(v["id"]): v["name"] for v in desired.get("vlans", [])}
    live_vlans = {str(v["id"]): v["name"] for v in live.get("vlans", [])}

    vlan_drift = {
        "missing": {k: v for k, v in desired_vlans.items() if k not in live_vlans},
        "unexpected": {k: v for k, v in live_vlans.items() if k not in desired_vlans},
        "renamed": {
            k: {"desired": desired_vlans[k], "live": live_vlans[k]}
            for k in desired_vlans
            if k in live_vlans and desired_vlans[k] != live_vlans[k]
        },
    }

    desired_acls = set(desired.get("acls", []))
    live_acls = set(live.get("acls", []))
    acl_drift = {
        "missing": sorted(desired_acls - live_acls),
        "unexpected": sorted(live_acls - desired_acls),
    }

    cidr_overlaps = find_cidr_overlaps(live.get("subnets", []))

    has_drift = bool(
        vlan_drift["missing"]
        or vlan_drift["unexpected"]
        or vlan_drift["renamed"]
        or acl_drift["missing"]
        or acl_drift["unexpected"]
        or cidr_overlaps
    )

    return {
        "device": desired.get("device", live.get("device", "unknown")),
        "has_drift": has_drift,
        "vlans": vlan_drift,
        "acls": acl_drift,
        "cidr_overlaps": cidr_overlaps,
    }


def check_directory(desired_dir: Path, live_dir: Path) -> dict[str, Any]:
    results = []
    for desired_file in sorted(desired_dir.glob("*.yaml")):
        live_file = live_dir / desired_file.name
        desired = load_yaml(desired_file)
        live = load_yaml(live_file) if live_file.exists() else {"device": desired.get("device")}
        results.append(diff_device(desired, live))

    return {
        "summary": {
            "total_devices": len(results),
            "drifted_devices": sum(1 for r in results if r["has_drift"]),
        },
        "devices": results,
    }


if __name__ == "__main__":
    desired_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("configs/desired")
    live_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("configs/live")
    report = check_directory(desired_path, live_path)
    print(json.dumps(report, indent=2))
    sys.exit(1 if report["summary"]["drifted_devices"] > 0 else 0)
