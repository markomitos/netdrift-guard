import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validator import check_directory, diff_device, find_cidr_overlaps


def test_find_cidr_overlaps_detects_conflict():
    subnets = ["10.0.0.0/16", "10.0.20.0/24", "192.168.1.0/24"]
    overlaps = find_cidr_overlaps(subnets)
    assert overlaps == [{"subnet_a": "10.0.0.0/16", "subnet_b": "10.0.20.0/24"}]


def test_find_cidr_overlaps_clean():
    subnets = ["10.0.10.0/24", "10.0.20.0/24", "10.0.30.0/24"]
    assert find_cidr_overlaps(subnets) == []


def test_diff_device_no_drift():
    config = {
        "device": "switch-01",
        "vlans": [{"id": 10, "name": "Corp"}],
        "acls": ["permit tcp 10.0.10.0/24 any eq 443"],
        "subnets": ["10.0.10.0/24", "10.0.20.0/24"],
    }
    result = diff_device(config, config)
    assert result["has_drift"] is False
    assert result["vlans"] == {"missing": {}, "unexpected": {}, "renamed": {}}
    assert result["acls"] == {"missing": [], "unexpected": []}
    assert result["cidr_overlaps"] == []


def test_diff_device_detects_all_drift_types():
    desired = {
        "device": "switch-01",
        "vlans": [{"id": 10, "name": "Corp"}, {"id": 20, "name": "Guest"}],
        "acls": [
            "permit tcp 10.0.10.0/24 any eq 443",
            "deny ip 10.0.20.0/24 10.0.10.0/24",
        ],
        "subnets": ["10.0.10.0/24", "10.0.20.0/24"],
    }
    live = {
        "device": "switch-01",
        "vlans": [{"id": 10, "name": "Corp-WiFi"}, {"id": 99, "name": "Temp"}],
            "acls": ["permit tcp 10.0.10.0/24 any eq 443", "permit ip any any"],
        "subnets": ["10.0.0.0/16", "10.0.20.0/24"],
    }
    result = diff_device(desired, live)
    assert result["has_drift"] is True
    assert result["vlans"]["missing"] == {"20": "Guest"}
    assert result["vlans"]["unexpected"] == {"99": "Temp"}
    assert result["vlans"]["renamed"] == {
        "10": {"desired": "Corp", "live": "Corp-WiFi"}
    }
    assert result["acls"]["missing"] == ["deny ip 10.0.20.0/24 10.0.10.0/24"]
    assert result["acls"]["unexpected"] == ["permit ip any any"]
    assert result["cidr_overlaps"] == [
        {"subnet_a": "10.0.0.0/16", "subnet_b": "10.0.20.0/24"}
    ]


def test_check_directory_handles_missing_live_file(tmp_path: Path):
    desired_dir = tmp_path / "desired"
    live_dir = tmp_path / "live"
    desired_dir.mkdir()
    live_dir.mkdir()

    (desired_dir / "router-01.yaml").write_text(
        "device: router-01\nvlans:\n  - id: 10\n    name: Mgmt\n",
        encoding="utf-8",
    )

    report = check_directory(desired_dir, live_dir)
    assert report["summary"] == {"total_devices": 1, "drifted_devices": 1}
    assert report["devices"][0]["vlans"]["missing"] == {"10": "Mgmt"}
