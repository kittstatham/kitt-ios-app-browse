#!/usr/bin/env python3
"""Drive a real iOS device via WebDriverAgent HTTP API (Python 3 stdlib only)."""

from __future__ import annotations

import argparse
import base64
import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


DEFAULT_WDA_URL = "http://127.0.0.1:8100"


class WDAClient:
    def __init__(self, base_url: str = DEFAULT_WDA_URL, timeout: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session_id: str | None = None

    def req(self, method: str, path: str, body: dict[str, Any] | None = None, timeout: float | None = None) -> dict[str, Any]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=timeout or self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))

    def status(self) -> dict[str, Any]:
        return self.req("GET", "/status", timeout=5.0)

    def ensure_session(self, bundle_id: str | None = None) -> str:
        if self.session_id:
            return self.session_id
        st = self.status()
        sid = st.get("sessionId")
        if sid:
            self.session_id = sid
            return sid
        caps: dict[str, Any] = {}
        if bundle_id:
            caps["bundleId"] = bundle_id
        res = self.req("POST", "/session", {"capabilities": {"alwaysMatch": caps}}, timeout=30.0)
        sid = res.get("sessionId") or (res.get("value") or {}).get("sessionId")
        if not sid:
            raise RuntimeError(f"Failed to create WDA session: {res}")
        self.session_id = str(sid)
        return self.session_id

    def activate_app(self, bundle_id: str) -> None:
        sid = self.ensure_session(bundle_id=bundle_id)
        self.req("POST", f"/session/{sid}/wda/apps/activate", {"bundleId": bundle_id}, timeout=20.0)

    def window_size(self) -> tuple[int, int]:
        sid = self.ensure_session()
        res = self.req("GET", f"/session/{sid}/window/size", timeout=10.0)
        val = res.get("value") or {}
        return int(val.get("width", 428)), int(val.get("height", 926))

    def source_xml(self) -> str:
        sid = self.ensure_session()
        res = self.req("GET", f"/session/{sid}/source", timeout=25.0)
        return str(res.get("value") or "")

    def screenshot_bytes(self) -> bytes:
        res = self.req("GET", "/screenshot", timeout=20.0)
        b64 = res.get("value") or ""
        return base64.b64decode(b64)

    def tap_xy(self, x: float, y: float) -> None:
        sid = self.ensure_session()
        self.req(
            "POST",
            f"/session/{sid}/actions",
            {
                "actions": [
                    {
                        "type": "pointer",
                        "id": "finger1",
                        "parameters": {"pointerType": "touch"},
                        "actions": [
                            {"type": "pointerMove", "duration": 0, "x": int(round(x)), "y": int(round(y))},
                            {"type": "pointerDown", "button": 0},
                            {"type": "pause", "duration": 80},
                            {"type": "pointerUp", "button": 0},
                        ],
                    }
                ]
            },
            timeout=15.0,
        )

    def swipe_direction(self, direction: str) -> dict[str, int]:
        w, h = self.window_size()
        cx, cy = w // 2, h // 2
        if direction == "up":
            fx, fy, tx, ty = cx, int(h * 0.72), cx, int(h * 0.28)
        elif direction == "down":
            fx, fy, tx, ty = cx, int(h * 0.30), cx, int(h * 0.74)
        elif direction == "left":
            fx, fy, tx, ty = int(w * 0.82), cy, int(w * 0.18), cy
        elif direction == "right":
            fx, fy, tx, ty = int(w * 0.18), cy, int(w * 0.82), cy
        else:
            raise ValueError(f"Unsupported direction: {direction}")
        sid = self.ensure_session()
        self.req(
            "POST",
            f"/session/{sid}/wda/dragfromtoforduration",
            {"fromX": fx, "fromY": fy, "toX": tx, "toY": ty, "duration": 0.35},
            timeout=15.0,
        )
        return {"fromX": fx, "fromY": fy, "toX": tx, "toY": ty}


def parse_elements(xml_text: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    items: list[dict[str, Any]] = []
    for elem in root.iter():
        a = elem.attrib
        visible = a.get("visible", "true") != "false"
        if not visible:
            continue
        label = (a.get("label") or "").strip()
        name = (a.get("name") or "").strip()
        if not label and not name:
            continue
        try:
            x = int(float(a.get("x", "0")))
            y = int(float(a.get("y", "0")))
            w = int(float(a.get("width", "0")))
            h = int(float(a.get("height", "0")))
        except ValueError:
            continue
        if w <= 0 or h <= 0:
            continue
        items.append(
            {
                "type": elem.tag,
                "label": label,
                "name": name,
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "cx": x + w / 2.0,
                "cy": y + h / 2.0,
            }
        )
    return items


def find_element(
    xml_text: str,
    target: str,
    exact: bool = False,
    prefer_bottom: bool = False,
) -> dict[str, Any] | None:
    elems = parse_elements(xml_text)
    if prefer_bottom:
        # Restrict bottom tab bar candidates first when requested
        bottom_hits = []
        for e in elems:
            if e["cy"] < 720:
                continue
            if exact:
                matched = e["label"] == target or e["name"] == target
            else:
                matched = target in e["label"] or target in e["name"]
            if matched:
                bottom_hits.append(e)
        if bottom_hits:
            return sorted(bottom_hits, key=lambda d: (-d["cy"], d["width"] * d["height"]))[0]

    hits = []
    for e in elems:
        if exact:
            matched = e["label"] == target or e["name"] == target
        else:
            matched = target in e["label"] or target in e["name"]
        if matched:
            hits.append(e)
    if not hits:
        return None
    # Prefer exact label match and smaller clickable element
    hits.sort(key=lambda d: (0 if d["label"] == target or d["name"] == target else 1, d["width"] * d["height"]))
    return hits[0]


def cmd_status(client: WDAClient, _args: argparse.Namespace) -> int:
    print(json.dumps(client.status(), ensure_ascii=False, indent=2))
    return 0


def cmd_open(client: WDAClient, args: argparse.Namespace) -> int:
    client.activate_app(args.bundle_id)
    print(json.dumps({"ok": True, "bundleId": args.bundle_id, "sessionId": client.session_id}, ensure_ascii=False))
    return 0


def cmd_source(client: WDAClient, args: argparse.Namespace) -> int:
    xml_text = client.source_xml()
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(xml_text, encoding="utf-8")
    elems = parse_elements(xml_text)
    if args.summary:
        seen: list[str] = []
        for e in elems:
            txt = e["label"] or e["name"]
            if txt and txt not in seen:
                seen.append(txt)
        print(
            json.dumps(
                {"ok": True, "xmlBytes": len(xml_text.encode("utf-8")), "elementCount": len(elems), "labels": seen[:60]},
                ensure_ascii=False,
                indent=2,
            )
        )
    elif not args.out:
        print(xml_text)
    else:
        print(json.dumps({"ok": True, "out": str(args.out), "elementCount": len(elems)}, ensure_ascii=False))
    return 0


def cmd_tap(client: WDAClient, args: argparse.Namespace) -> int:
    if args.label:
        xml_text = client.source_xml()
        el = find_element(xml_text, args.label, exact=args.exact, prefer_bottom=args.prefer_bottom)
        if not el:
            print(json.dumps({"ok": False, "error": f"label not found: {args.label}"}, ensure_ascii=False))
            return 2
        client.tap_xy(el["cx"], el["cy"])
        print(json.dumps({"ok": True, "tapped": el}, ensure_ascii=False))
        return 0
    if args.x is None or args.y is None:
        raise SystemExit("Provide either --label or both --x and --y")
    client.tap_xy(args.x, args.y)
    print(json.dumps({"ok": True, "tapped": {"x": args.x, "y": args.y}}, ensure_ascii=False))
    return 0


def cmd_swipe(client: WDAClient, args: argparse.Namespace) -> int:
    coords = client.swipe_direction(args.direction)
    print(json.dumps({"ok": True, "direction": args.direction, "coords": coords}, ensure_ascii=False))
    return 0


def cmd_screenshot(client: WDAClient, args: argparse.Namespace) -> int:
    raw = client.screenshot_bytes()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    print(json.dumps({"ok": True, "out": str(out_path), "bytes": len(raw)}, ensure_ascii=False))
    return 0


def cmd_run_plan(client: WDAClient, args: argparse.Namespace) -> int:
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    default_bundle = plan.get("bundleId")
    if default_bundle:
        client.ensure_session(bundle_id=default_bundle)

    for idx, step in enumerate(plan.get("steps", []), start=1):
        action = step.get("action")
        rec: dict[str, Any] = {"index": idx, "action": action, "ok": True}
        try:
            if action == "open":
                bid = step["bundleId"]
                client.activate_app(bid)
                rec["bundleId"] = bid
            elif action == "wait":
                sec = float(step.get("seconds", 1.0))
                time.sleep(sec)
                rec["seconds"] = sec
            elif action == "tap":
                if "label" in step:
                    xml_text = client.source_xml()
                    el = find_element(
                        xml_text,
                        str(step["label"]),
                        exact=bool(step.get("exact", False)),
                        prefer_bottom=bool(step.get("preferBottom", False)),
                    )
                    if not el:
                        if step.get("optional"):
                            rec["skipped"] = True
                            rec["reason"] = f"label not found: {step['label']}"
                        else:
                            raise RuntimeError(f"label not found: {step['label']}")
                    else:
                        client.tap_xy(el["cx"], el["cy"])
                        rec["tapped"] = el
                else:
                    client.tap_xy(float(step["x"]), float(step["y"]))
                    rec["tapped"] = {"x": step["x"], "y": step["y"]}
            elif action == "swipe":
                rec["direction"] = step["direction"]
                rec["coords"] = client.swipe_direction(str(step["direction"]))
            elif action == "screenshot":
                raw = client.screenshot_bytes()
                fp = out_dir / str(step["file"])
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_bytes(raw)
                rec["file"] = str(fp)
                rec["bytes"] = len(raw)
            elif action == "source":
                xml_text = client.source_xml()
                fp = out_dir / str(step["file"])
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(xml_text, encoding="utf-8")
                rec["file"] = str(fp)
                rec["elementCount"] = len(parse_elements(xml_text))
            else:
                raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            rec["ok"] = False
            rec["error"] = str(exc)
            results.append(rec)
            break
        results.append(rec)

    manifest = {
        "name": plan.get("name", "ios-browse-plan"),
        "bundleId": default_bundle,
        "ok": all(r["ok"] for r in results),
        "steps": results,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": manifest["ok"], "manifest": str(manifest_path), "steps": len(results)}, ensure_ascii=False))
    return 0 if manifest["ok"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Generic iOS real-device app browser via WDA")
    parser.add_argument("--wda-url", default=DEFAULT_WDA_URL)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_st = sub.add_parser("status")
    p_st.set_defaults(func=cmd_status)

    p_open = sub.add_parser("open")
    p_open.add_argument("--bundle-id", required=True)
    p_open.set_defaults(func=cmd_open)

    p_src = sub.add_parser("source")
    p_src.add_argument("--out", default=None)
    p_src.add_argument("--summary", action="store_true")
    p_src.set_defaults(func=cmd_source)

    p_tap = sub.add_parser("tap")
    p_tap.add_argument("--label", default=None)
    p_tap.add_argument("--exact", action="store_true")
    p_tap.add_argument("--prefer-bottom", action="store_true")
    p_tap.add_argument("--x", type=float, default=None)
    p_tap.add_argument("--y", type=float, default=None)
    p_tap.set_defaults(func=cmd_tap)

    p_sw = sub.add_parser("swipe")
    p_sw.add_argument("--direction", choices=["up", "down", "left", "right"], required=True)
    p_sw.set_defaults(func=cmd_swipe)

    p_sc = sub.add_parser("screenshot")
    p_sc.add_argument("--out", required=True)
    p_sc.set_defaults(func=cmd_screenshot)

    p_rp = sub.add_parser("run-plan")
    p_rp.add_argument("--plan", required=True)
    p_rp.add_argument("--out-dir", required=True)
    p_rp.set_defaults(func=cmd_run_plan)

    args = parser.parse_args()
    client = WDAClient(base_url=args.wda_url)
    try:
        return int(args.func(client, args))
    except (urllib.error.URLError, TimeoutError, RuntimeError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
