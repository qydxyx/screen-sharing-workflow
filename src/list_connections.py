#!/usr/bin/env python3
"""Alfred Script Filter for macOS Screen Sharing saved connections."""

from __future__ import annotations

import datetime
import glob
import json
import os
import plistlib
import re
import sys
from typing import Any

PLIST_PATH = os.path.expanduser(
    "~/Library/Containers/com.apple.ScreenSharing/Data/Library/Preferences/com.apple.ScreenSharing.plist"
)
VNCLOC_DIRS = [
    os.path.expanduser(
        "~/Library/Containers/com.apple.ScreenSharing/Data/Library/Application Support/Screen Sharing"
    ),
    os.path.expanduser("~/Library/Application Support/Screen Sharing"),
]


def format_relative_time(dt: datetime.datetime | None) -> str:
    if not isinstance(dt, datetime.datetime):
        return ""
    # plistlib returns naive datetimes in UTC
    dt_utc = dt.replace(tzinfo=datetime.timezone.utc) if dt.tzinfo is None else dt.astimezone(datetime.timezone.utc)
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    delta = now_utc - dt_utc
    seconds = int(delta.total_seconds())
    if seconds < 0:
        return dt_utc.astimezone().strftime("%Y-%m-%d %H:%M")
    if seconds < 60:
        return "刚刚"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} 分钟前"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} 小时前"
    days = hours // 24
    if days < 30:
        return f"{days} 天前"
    return dt_utc.astimezone().strftime("%Y-%m-%d")


def build_vnc_url(address: str, username: str = "", port: int | None = None) -> str:
    addr = address.strip()
    if not addr:
        return ""
    if addr.startswith("vnc://"):
        return addr
    auth = f"{username}@" if username else ""
    port_suffix = f":{port}" if port and int(port) != 5900 else (f":{port}" if port else "")
    return f"vnc://{auth}{addr}{port_suffix}"


def apply_connection_mode(url: str, mode: str) -> str:
    if mode != "standard" or not url.startswith("vnc://"):
        return url
    if "numVirtualDisplays=" in url:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}quality=adaptive&numVirtualDisplays=0"


def extract_display_mode(display_config: dict[str, Any]) -> str:
    display_type = display_config.get("displayType")
    if not isinstance(display_type, dict):
        return ""
    keys = [k.lower() for k in display_type.keys()]
    for key in keys:
        if "highperformance" in key or "pro" in key or "virtual" in key:
            return "高性能"
        if "compatibility" in key or "standard" in key:
            return "标准"
    return ""


def parse_connections_store(plist_path: str) -> list[dict[str, Any]]:
    if not os.path.exists(plist_path):
        return []

    with open(plist_path, "rb") as f:
        root = plistlib.load(f)

    store_bytes = root.get("connectionsStore")
    if not isinstance(store_bytes, (bytes, bytearray)):
        return []

    store = plistlib.loads(store_bytes)
    details_map = store.get("connectionDetails") or {}
    meta_map = store.get("sessionMetadatas") or {}

    recent_ids: list[str] = []
    recent_bytes = root.get("recentConnectionIDs")
    if isinstance(recent_bytes, (bytes, bytearray)):
        try:
            loaded_recent = plistlib.loads(recent_bytes)
            if isinstance(loaded_recent, list):
                recent_ids = [str(x) for x in loaded_recent]
        except Exception:
            pass
    recent_rank = {cid: idx for idx, cid in enumerate(recent_ids)}

    connections: list[dict[str, Any]] = []
    for conn_id, detail in details_map.items():
        if not isinstance(detail, dict):
            continue

        params = detail.get("connectionParameters") or {}
        meta = meta_map.get(conn_id) or {}
        session_state = meta.get("sessionState") or {}
        restoration = session_state.get("restorationAttributes") or {}
        device_info = meta.get("deviceInfo") or {}
        last_connected = meta.get("lastConnectedDate")

        display_name = ""
        address = ""
        username = ""
        port: int | None = None
        mode_label = ""
        url = ""

        if "networkAddress" in params and isinstance(params["networkAddress"], dict):
            net = params["networkAddress"].get("_0") or params["networkAddress"]
            if isinstance(net, dict):
                display_name = str(net.get("displayName") or "").strip()
                address = str(net.get("address") or "").strip()
                username = str(net.get("username") or "").strip()
                raw_port = net.get("port")
                port = int(raw_port) if isinstance(raw_port, int) else None
                display_cfg = net.get("displayConfiguration") or {}
                if isinstance(display_cfg, dict):
                    mode_label = extract_display_mode(display_cfg)
                url = str(restoration.get("targetAddress") or "").strip()
                if not url:
                    url = build_vnc_url(address, username, port)
        else:
            # Handle Apple ID or other Screen Sharing connection parameter variants
            for _, val in params.items():
                payload = val.get("_0") if isinstance(val, dict) and "_0" in val else val
                if isinstance(payload, dict):
                    display_name = str(
                        payload.get("displayName")
                        or payload.get("name")
                        or payload.get("appleID")
                        or payload.get("address")
                        or ""
                    ).strip()
                    address = str(
                        payload.get("address")
                        or payload.get("appleID")
                        or payload.get("email")
                        or ""
                    ).strip()
                    username = str(payload.get("username") or "").strip()
                    break
            url = str(
                restoration.get("targetAddress")
                or session_state.get("URL")
                or build_vnc_url(address, username)
            ).strip()

        if not url:
            continue

        title = display_name or address or url
        subtitle_parts = [url]
        if mode_label:
            subtitle_parts.append(mode_label)
        rel_time = format_relative_time(last_connected)
        if rel_time:
            subtitle_parts.append(f"上次连接: {rel_time}")

        model = str(device_info.get("model") or "").strip()
        searchable = " ".join(
            part for part in [title, address, username, url, model, mode_label] if part
        ).lower()

        rank = recent_rank.get(conn_id, 10_000)
        ts = last_connected.timestamp() if isinstance(last_connected, datetime.datetime) else 0.0

        connections.append(
            {
                "uid": conn_id,
                "title": title,
                "subtitle": " · ".join(subtitle_parts),
                "arg": url,
                "url": url,
                "searchable": searchable,
                "rank": rank,
                "ts": ts,
            }
        )

    connections.sort(key=lambda item: (item["rank"], -item["ts"], item["title"].lower()))
    return connections


def parse_vncloc_files(existing_urls: set[str]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    for directory in VNCLOC_DIRS:
        if not os.path.isdir(directory):
            continue
        for path in sorted(glob.glob(os.path.join(directory, "*.vncloc"))):
            if path in seen_paths:
                continue
            seen_paths.add(path)
            try:
                with open(path, "rb") as f:
                    data = plistlib.load(f)
                url = str(data.get("URL") or "").strip()
            except Exception:
                url = ""
            if url and url in existing_urls:
                continue
            name = os.path.splitext(os.path.basename(path))[0]
            subtitle = f"{url} · .vncloc 文件" if url else path
            searchable = f"{name} {url}".lower()
            items.append(
                {
                    "uid": path,
                    "title": name,
                    "subtitle": subtitle,
                    "arg": path,
                    "url": url or path,
                    "searchable": searchable,
                    "rank": 20_000,
                    "ts": os.path.getmtime(path),
                }
            )
    return items


def matches_query(searchable: str, query: str) -> bool:
    tokens = [t for t in query.strip().lower().split() if t]
    return all(token in searchable for token in tokens)


def looks_like_direct_target(query: str) -> bool:
    q = query.strip()
    if not q or " " in q:
        return False
    if q.startswith("vnc://"):
        return True
    # IP address, hostname.local, user@host, host:port
    return bool(re.match(r"^([A-Za-z0-9._-]+@)?[A-Za-z0-9.-]+(:\d+)?$", q)) and (
        "." in q or ":" in q or "@" in q
    )


def build_alfred_items(
    query: str, plist_path: str = PLIST_PATH, connection_mode: str = "standard"
) -> list[dict[str, Any]]:
    saved = parse_connections_store(plist_path)
    existing_urls = {c["url"] for c in saved}
    saved.extend(parse_vncloc_files(existing_urls))

    filtered = [c for c in saved if matches_query(c["searchable"], query)] if query.strip() else saved

    alfred_items: list[dict[str, Any]] = []
    for c in filtered:
        launch_arg = apply_connection_mode(c["arg"], connection_mode)
        alfred_items.append(
            {
                "uid": c["uid"],
                "title": c["title"],
                "subtitle": c["subtitle"],
                "arg": launch_arg,
                "autocomplete": c["title"],
                "mods": {
                    "cmd": {
                        "valid": True,
                        "arg": c["url"],
                        "subtitle": f"复制地址: {c['url']}",
                    },
                    "alt": {
                        "valid": True,
                        "arg": "",
                        "subtitle": "打开 Screen Sharing 主窗口",
                    },
                },
            }
        )

    if query.strip() and looks_like_direct_target(query):
        direct_url = query.strip() if query.strip().startswith("vnc://") else f"vnc://{query.strip()}"
        direct_launch = apply_connection_mode(direct_url, connection_mode)
        if not any(item["arg"] == direct_launch for item in alfred_items):
            alfred_items.append(
                {
                    "title": f"直连 {direct_url}",
                    "subtitle": "使用 Screen Sharing 打开此地址",
                    "arg": direct_launch,
                    "mods": {
                        "cmd": {
                            "valid": True,
                            "arg": direct_url,
                            "subtitle": f"复制地址: {direct_url}",
                        },
                        "alt": {
                            "valid": True,
                            "arg": "",
                            "subtitle": "打开 Screen Sharing 主窗口",
                        },
                    },
                }
            )

    if not alfred_items:
        if not saved:
            alfred_items.append(
                {
                    "title": "未找到已保存的 Screen Sharing 连接",
                    "subtitle": "按 ↩ 打开 Screen Sharing 主窗口进行添加，或直接输入 IP / 用户名@IP",
                    "arg": "__OPEN_APP__",
                }
            )
        else:
            alfred_items.append(
                {
                    "title": f"没有匹配「{query.strip()}」的远程桌面",
                    "subtitle": "可输入 IP / 用户名@IP 直连，或按 ⌥↩ 打开 Screen Sharing 主窗口",
                    "valid": False,
                    "mods": {
                        "alt": {
                            "valid": True,
                            "arg": "",
                            "subtitle": "打开 Screen Sharing 主窗口",
                        }
                    },
                }
            )

    return alfred_items


def main() -> None:
    query = sys.argv[1] if len(sys.argv) > 1 else ""
    plist_override = os.environ.get("SCREEN_SHARING_PLIST") or PLIST_PATH
    connection_mode = (os.environ.get("connection_mode") or "standard").strip().lower()
    try:
        items = build_alfred_items(query, plist_override, connection_mode)
    except Exception as exc:
        items = [
            {
                "title": "读取 Screen Sharing 配置失败",
                "subtitle": str(exc),
                "valid": False,
            }
        ]
    print(json.dumps({"items": items}, ensure_ascii=False))


if __name__ == "__main__":
    main()
