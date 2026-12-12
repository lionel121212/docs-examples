#!/usr/bin/env python3
"""PC Remote Agent: a small local server that lets a phone on the same
network list, search, favorite and launch apps on this PC.

Standard library only. Windows is the main target.
Run once with --init to create config.json and print the access token.
"""

import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(os.environ.get("PCREMOTE_HOME") or Path(__file__).resolve().parent)
CONFIG_FILE = HERE / "config.json"
FAV_FILE = HERE / "favorites.json"
UI_FILE = HERE / "remote.html"
IS_WINDOWS = os.name == "nt"
APP_SUFFIXES = {".lnk", ".url", ".exe", ".appref-ms"}
MAX_BODY = 10_000
REINDEX_EVERY = 900  # seconds

DEFAULT_CONFIG = {
    "port": 8765,
    "token": "",
    "start_menu": True,
    "extra_folders": [],
}

STATE = {"cfg": {}, "apps": {}, "lock": threading.RLock()}


# ---------- config and favorites ----------

def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    if not cfg.get("token"):
        cfg["token"] = secrets.token_urlsafe(18)
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


def load_favs():
    try:
        data = json.loads(FAV_FILE.read_text(encoding="utf-8"))
        return [str(x) for x in data] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def save_favs(ids):
    FAV_FILE.write_text(json.dumps(ids, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------- app index ----------

def candidate_roots(cfg):
    roots = []
    if IS_WINDOWS and cfg.get("start_menu", True):
        for var in ("ProgramData", "APPDATA"):
            base = os.environ.get(var)
            if base:
                roots.append(Path(base, "Microsoft", "Windows", "Start Menu", "Programs"))
        profile = os.environ.get("USERPROFILE")
        if profile:
            roots.append(Path(profile, "Desktop"))
    roots += [Path(p) for p in cfg.get("extra_folders", [])]
    return roots


def scan_apps(cfg):
    by_name = {}
    for root in candidate_roots(cfg):
        if not root.is_dir():
            continue
        try:
            entries = list(root.rglob("*"))
        except OSError:
            continue
        for p in entries:
            if p.suffix.lower() not in APP_SUFFIXES or not p.is_file():
                continue
            key = p.stem.casefold()
            if key in by_name:
                continue
            app_id = hashlib.sha1(str(p).encode("utf-8")).hexdigest()[:12]
            by_name[key] = {"id": app_id, "name": p.stem, "path": str(p)}
    apps = sorted(by_name.values(), key=lambda a: a["name"].casefold())
    return {a["id"]: a for a in apps}


def reindex():
    apps = scan_apps(STATE["cfg"])
    with STATE["lock"]:
        STATE["apps"] = apps


def _periodic_reindex():
    while True:
        time.sleep(REINDEX_EVERY)
        reindex()


def open_path(path):
    if IS_WINDOWS:
        os.startfile(path)  # noqa: S606 - opens .lnk/.exe/.url like double-click
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


# ---------- HTTP ----------

class Handler(BaseHTTPRequestHandler):
    server_version = "PCRemote/1.0"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _send(self, code, body=b"", ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "X-Token, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _authed(self):
        supplied = self.headers.get("X-Token") or ""
        expected = STATE["cfg"]["token"]
        return secrets.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8"))

    def _favorite_list(self):
        with STATE["lock"]:
            apps = STATE["apps"]
            return [apps[i] for i in load_favs() if i in apps]

    def do_OPTIONS(self):
        self._send(204)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            if UI_FILE.exists():
                return self._send(200, UI_FILE.read_bytes(), "text/html; charset=utf-8")
            return self._send(404, {"error": "remote.html missing"})
        if not url.path.startswith("/api/"):
            return self._send(404, {"error": "not found"})
        if not self._authed():
            return self._send(401, {"error": "unauthorized"})
        qs = parse_qs(url.query)

        if url.path == "/api/status":
            with STATE["lock"]:
                count = len(STATE["apps"])
            return self._send(200, {"ok": True, "host": os.environ.get("COMPUTERNAME", "PC"), "apps": count})

        if url.path == "/api/apps":
            q = (qs.get("q") or [""])[0].strip().casefold()
            with STATE["lock"]:
                apps = list(STATE["apps"].values())
            if q:
                apps = [a for a in apps if q in a["name"].casefold()]
            return self._send(200, {"apps": apps[:1000], "total": len(apps)})

        if url.path == "/api/favorites":
            return self._send(200, {"favorites": self._favorite_list()})

        return self._send(404, {"error": "not found"})

    def do_POST(self):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            return self._send(404, {"error": "not found"})
        if not self._authed():
            return self._send(401, {"error": "unauthorized"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"error": "body too large"})
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._send(400, {"error": "bad json"})
        if not isinstance(data, dict):
            return self._send(400, {"error": "expected object"})

        if url.path == "/api/launch":
            app_id = str(data.get("id", ""))
            with STATE["lock"]:
                app = STATE["apps"].get(app_id)
            if not app:
                return self._send(404, {"error": "app not found, try reindex"})
            try:
                open_path(app["path"])
            except OSError as exc:
                return self._send(500, {"error": str(exc)})
            return self._send(200, {"ok": True, "launched": app["name"]})

        if url.path == "/api/favorites":
            app_id = str(data.get("id", ""))
            action = data.get("action")
            with STATE["lock"]:
                ids = load_favs()
                if action == "add":
                    if app_id in STATE["apps"] and app_id not in ids:
                        ids.append(app_id)
                elif action == "remove":
                    ids = [i for i in ids if i != app_id]
                else:
                    return self._send(400, {"error": "action must be add or remove"})
                save_favs(ids)
            return self._send(200, {"favorites": self._favorite_list()})

        if url.path == "/api/reindex":
            reindex()
            with STATE["lock"]:
                count = len(STATE["apps"])
            return self._send(200, {"ok": True, "apps": count})

        return self._send(404, {"error": "not found"})


def lan_hint():
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "<PC-IP>"


def main():
    cfg = load_config()
    STATE["cfg"] = cfg
    if "--init" in sys.argv:
        print("Config file:", CONFIG_FILE)
        print("Access token:", cfg["token"])
        return
    reindex()
    threading.Thread(target=_periodic_reindex, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", int(cfg["port"])), Handler)
    print(f"PC Remote running: http://{lan_hint()}:{cfg['port']}  apps indexed: {len(STATE['apps'])}")
    server.serve_forever()


if __name__ == "__main__":
    main()
