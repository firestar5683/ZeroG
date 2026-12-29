"""Local workbench. All authoring and validation use the command line SDK."""
import hashlib
import json
import secrets
import subprocess
import sys
import tempfile
import time
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def manifest(sdk, key):
  path = sdk.folder(key) / "module.json"
  sdk.require(not path.is_symlink() and path.stat().st_size <= 256 * 1024, "Check module.json")
  item = json.loads(path.read_bytes())
  sdk.require(item["id"] == key, "Match the folder and module ID")
  return item


def dispatch(sdk, args, body):
  action = body["action"]
  checkout = args.starpilot
  if action == "workspace":
    modules = []
    for path in sorted((sdk.ROOT / "modules").glob("*/module.json")):
      try:
        item = manifest(sdk, path.parent.name)
        modules.append({"id": item["id"], "name": item.get("name", item["id"]), "version": item.get("version", "")})
      except (OSError, KeyError, TypeError, ValueError):
        modules.append({"id": path.parent.name, "name": path.parent.name, "version": "Check manifest"})
    return {"modules": modules, "api": sdk.api(checkout), "device": args.device, "addons": sdk.ADDONS,
            "releases": [str(path) for path in (checkout, *args.against)]}
  if action == "search":
    query = body["query"].strip()
    sdk.require(2 <= len(query) <= 120, "Enter at least two characters")
    return sdk.api(checkout, query)
  key = body["id"]
  sdk.folder(key)
  if action == "create":
    kind = body["kind"]
    include = body.get("include", [])
    sdk.require(kind in sdk.KINDS and kind != "system" and set(include) <= set(sdk.ADDONS), "Choose a supported starter")
    return sdk.scaffold(Namespace(starpilot=checkout, kind=kind, id=key, include=include, name=body.get("name"),
                                  author=body.get("author") or "Developer", target=body.get("target"), repository=body.get("repository"),
                                  platform=body.get("platform", []), radar_api=2 if kind == "radar" else None, dashcam=False))
  item = manifest(sdk, key)
  if action == "inspect":
    return {**item, "settings": [r for r in item.get("settings", []) if r["type"] != "secret"]}
  if action == "check":
    return sdk.diagnose([checkout, *args.against], [key])
  if action in ("bundle", "upload"):
    sdk.require(args.device, "Start Studio with --device HOST to send a package")
    data = sdk.bundle(checkout, [key])
    sha = hashlib.sha256(data).hexdigest()
    if action == "bundle":
      return {"sha256": sha, "size": len(data), "device": args.device}
    sdk.require(sha == body.get("sha256"), "Files changed. Review the upload again.")
    return sdk.upload(data, args.device)
  with tempfile.TemporaryDirectory() as tmp:
    settings = Path(tmp) / "settings.json"
    settings.write_text(json.dumps(body.get("settings", {})))
    if action == "preview":
      data = Path(tmp) / "data.json"
      data.write_text(json.dumps(body.get("data", {})))
      return sdk.preview(Namespace(id=key, starpilot=checkout, settings=settings, data=data), inline=True)
    sdk.require(action == "replay" and body.get("allowCode") is True, "Review the code before running it locally")
    events = Path(tmp) / "events"
    events.write_text(body["events"])
    cmd = [sys.executable, "-B", str(sdk.ROOT / "zerog.py"), "replay", key, "--allow-code", "--events", str(events),
           "--starpilot", str(checkout), "--settings", str(settings)]
    if body.get("binding"):
      cmd.extend(["--binding", body["binding"]])
    start = time.monotonic()
    child = subprocess.run(cmd, capture_output=True, timeout=40)
    sdk.require(child.returncode == 0, child.stderr.decode(errors="replace")[-1200:])
    result = json.loads(child.stdout)
    rows = result["results"]
    return {**result, "results": rows[-20:], "samples": len(rows), "totalMs": round((time.monotonic() - start) * 1000)}


def server(args, sdk):
  token = secrets.token_urlsafe(32)
  page = Path(__file__).with_name("studio.html").read_text().replace("__SESSION__", token).encode()

  class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data, mime="application/json"):
      self.send_response(code)
      self.send_header("Content-Type", mime + "; charset=utf-8")
      self.send_header("Cache-Control", "no-store")
      self.send_header("X-Content-Type-Options", "nosniff")
      self.send_header("Content-Security-Policy", f"default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; "
                                                 f"script-src 'nonce-{token}'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'")
      self.send_header("Content-Length", str(len(data)))
      self.end_headers()
      self.wfile.write(data)

    def do_GET(self):
      if self.path != "/" or self.headers.get("Host") != host:
        return self.reply(404, b"{}")
      self.reply(200, page, "text/html")

    def do_POST(self):
      if (self.path != "/api" or self.headers.get("Host") != host or self.headers.get("Origin") != "http://" + host
          or self.headers.get("Content-Type") != "application/json" or self.headers.get("X-Studio") != token):
        return self.reply(403, b"{}")
      try:
        size = int(self.headers.get("Content-Length", "0"))
        sdk.require(0 < size <= 1024 * 1024, "Keep the request under 1 MiB")
        data = sdk.dumps(dispatch(sdk, args, json.loads(self.rfile.read(size)))).encode()
      except (ValueError, TypeError, AttributeError, KeyError, StopIteration, ImportError, OSError, subprocess.SubprocessError) as error:
        return self.reply(400, json.dumps({"error": str(error) or "Check the selected module"}).encode())
      self.reply(200, data)

  http = HTTPServer(("127.0.0.1", args.port), Handler)
  host = f"127.0.0.1:{http.server_port}"
  return http


def serve(args, sdk):
  with server(args, sdk) as http:
    print(f"ZeroG Studio   http://127.0.0.1:{http.server_port}/", flush=True)
    try:
      http.serve_forever()
    except KeyboardInterrupt:
      pass
