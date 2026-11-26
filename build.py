#!/usr/bin/env python3
"""Generate icon.png, validate workflow script, and package Screen-Sharing.alfredworkflow."""

from __future__ import annotations

import datetime
import json
import os
import plistlib
import struct
import subprocess
import tempfile
import zipfile
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT, "src")
OUT_FILE = os.path.join(ROOT, "Screen-Sharing.alfredworkflow")


def generate_icon(path: str, size: int = 256) -> None:
    """Create a clean macOS-style Screen Sharing PNG icon using pure stdlib."""
    width = height = size
    rows: list[bytes] = []

    def in_rounded_rect(x: float, y: float, x0: float, y0: float, x1: float, y1: float, r: float) -> bool:
        if x < x0 or x > x1 or y < y0 or y > y1:
            return False
        cx = min(max(x, x0 + r), x1 - r)
        cy = min(max(y, y0 + r), y1 - r)
        return (x - cx) ** 2 + (y - cy) ** 2 <= r * r

    for y in range(height):
        row = bytearray([0])  # PNG filter type 0
        for x in range(width):
            if not in_rounded_rect(x, y, 14, 14, size - 14, size - 14, 52):
                row.extend((0, 0, 0, 0))
                continue

            t = y / (height - 1)
            r = int(42 * (1 - t) + 28 * t)
            g = int(145 * (1 - t) + 86 * t)
            b = int(255 * (1 - t) + 225 * t)
            a = 255

            in_back_outer = in_rounded_rect(x, y, 48, 56, 174, 148, 14)
            in_back_inner = in_rounded_rect(x, y, 58, 66, 164, 138, 7)

            in_front_outer = in_rounded_rect(x, y, 82, 102, 208, 194, 14)
            in_front_inner = in_rounded_rect(x, y, 92, 112, 198, 184, 7)

            in_stand = in_rounded_rect(x, y, 126, 196, 164, 206, 4)

            if in_front_outer:
                if in_front_inner:
                    r, g, b = 122, 196, 255
                else:
                    r, g, b = 255, 255, 255
            elif in_stand:
                r, g, b = 235, 245, 255
            elif in_back_outer:
                if in_back_inner:
                    r, g, b = 78, 152, 248
                else:
                    r, g, b = 220, 236, 255

            row.extend((r, g, b, a))
        rows.append(bytes(row))

    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def run_self_test() -> None:
    """Verify list_connections.py against a mock plist matching macOS Screen Sharing schema."""
    cid1 = "5B82FF28-A43A-4A33-AF22-B53C403DD122"
    cid2 = "6FF6DC95-A70C-46FB-BB0A-AEF03E964205"

    mock_store = {
        "connectionDetails": {
            cid1: {
                "connectionParameters": {
                    "networkAddress": {
                        "_0": {
                            "address": "192.168.0.18",
                            "displayConfiguration": {"displayType": {"compatibilityMode": {}}},
                            "displayName": "Zefeng的Mac mini",
                            "port": 5900,
                            "username": "zefengc",
                        }
                    }
                },
                "createdFromMigration": False,
                "id": cid1,
                "isManaged": False,
            },
            cid2: {
                "connectionParameters": {
                    "networkAddress": {
                        "_0": {
                            "address": "192.168.0.25",
                            "displayConfiguration": {"displayType": {"highPerformanceMode": {}}},
                            "displayName": "Studio Mac",
                            "port": 5900,
                            "username": "admin",
                        }
                    }
                },
                "createdFromMigration": False,
                "id": cid2,
                "isManaged": False,
            },
        },
        "connectionGroups": {},
        "connectionsMigrated": True,
        "sessionMetadatas": {
            cid1: {
                "deviceInfo": {"housingColor": 0, "model": "Mac16,10"},
                "lastConnectedDate": (
                    datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)
                ).replace(tzinfo=None),
                "sessionState": {
                    "URL": "vnc://192.168.0.18",
                    "restorationAttributes": {
                        "targetAddress": "vnc://zefengc@192.168.0.18:5900",
                    },
                },
                "supportsProMode": True,
            }
        },
    }

    mock_root = {
        "connectionsStore": plistlib.dumps(mock_store, fmt=plistlib.FMT_BINARY),
        "recentConnectionIDs": plistlib.dumps([cid1, cid2], fmt=plistlib.FMT_BINARY),
    }

    with tempfile.NamedTemporaryFile(suffix=".plist", delete=False) as tf:
        plistlib.dump(mock_root, tf, fmt=plistlib.FMT_BINARY)
        tmp_plist = tf.name

    try:
        env = os.environ.copy()
        env["SCREEN_SHARING_PLIST"] = tmp_plist

        # Test 1: default standard mode skips Screen Sharing type prompt
        out = subprocess.check_output(
            ["/usr/bin/python3", os.path.join(SRC_DIR, "list_connections.py"), ""],
            env=env,
            text=True,
        )
        data = json.loads(out)
        assert len(data["items"]) == 2, f"Expected 2 items, got {data}"
        assert data["items"][0]["title"] == "Zefeng的Mac mini"
        assert (
            data["items"][0]["arg"]
            == "vnc://zefengc@192.168.0.18:5900?quality=adaptive&numVirtualDisplays=0"
        )
        assert data["items"][0]["mods"]["cmd"]["arg"] == "vnc://zefengc@192.168.0.18:5900"
        assert data["items"][1]["title"] == "Studio Mac"
        assert "高性能" in data["items"][1]["subtitle"]

        # Test 2: ask mode preserves plain URL
        env_ask = env.copy()
        env_ask["connection_mode"] = "ask"
        out_ask = subprocess.check_output(
            ["/usr/bin/python3", os.path.join(SRC_DIR, "list_connections.py"), "mini"],
            env=env_ask,
            text=True,
        )
        data_ask = json.loads(out_ask)
        assert len(data_ask["items"]) == 1
        assert data_ask["items"][0]["arg"] == "vnc://zefengc@192.168.0.18:5900"

        # Test 3: direct IP fallback also applies standard mode
        out_d = subprocess.check_output(
            ["/usr/bin/python3", os.path.join(SRC_DIR, "list_connections.py"), "10.0.0.5"],
            env=env,
            text=True,
        )
        data_d = json.loads(out_d)
        assert len(data_d["items"]) == 1
        assert data_d["items"][0]["arg"] == "vnc://10.0.0.5?quality=adaptive&numVirtualDisplays=0"
    finally:
        os.unlink(tmp_plist)

    # Validate info.plist XML syntax
    with open(os.path.join(SRC_DIR, "info.plist"), "rb") as f:
        info = plistlib.load(f)
    assert info["bundleid"] == "com.qydxyx.alfred.screensharing"
    assert info["version"] == "1.1.0"
    print("All self-tests passed.")


def package_workflow() -> None:
    icon_path = os.path.join(SRC_DIR, "icon.png")
    generate_icon(icon_path)

    script_path = os.path.join(SRC_DIR, "list_connections.py")
    os.chmod(script_path, 0o755)

    with zipfile.ZipFile(OUT_FILE, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for filename in ("info.plist", "list_connections.py", "icon.png"):
            full_path = os.path.join(SRC_DIR, filename)
            zf.write(full_path, arcname=filename)

    print(f"Packaged: {OUT_FILE}")


if __name__ == "__main__":
    run_self_test()
    package_workflow()
