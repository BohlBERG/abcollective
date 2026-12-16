#!/usr/bin/env python3
"""Deploy to Cloudflare Pages using the modern wrangler asset protocol:
upload-token -> check-missing -> assets/upload (base64) -> upsert-hashes -> deployment (manifest only).
Asset hash: blake3(base64(contents) + extension) hex, first 32 chars (per wrangler source).
"""
import base64
import json
import sys
import urllib.request
import urllib.error

import blake3

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

ACCOUNT = "c77ea113180f84876eda6512e043d9d0"
PROJECT = "abcollective"
BASE = "https://api.cloudflare.com/client/v4"

FILES = [
    ("/index.html", "/home/hatch/workspace/abcollective-site/index.html", "text/html"),
    ("/lib/phaser.min.js", "/home/hatch/workspace/abcollective-site/lib/phaser.min.js", "application/javascript"),
    ("/snake/index.html", "/home/hatch/workspace/abcollective-site/snake/index.html", "text/html"),
    ("/snake/theme.mp3", "/home/hatch/workspace/abcollective-site/snake/theme.mp3", "audio/mpeg"),
    ("/assets/arcade-theme.mp3", "/home/hatch/workspace/abcollective-site/assets/arcade-theme.mp3", "audio/mpeg"),
    ("/number-quest/index.html", "/home/hatch/workspace/abcollective-site/number-quest/index.html", "text/html"),
    ("/number-quest/scenery.jpg", "/home/hatch/workspace/abcollective-site/number-quest/scenery.jpg", "image/jpeg"),
    ("/number-quest/scenery-wide.jpg", "/home/hatch/workspace/abcollective-site/number-quest/scenery-wide.jpg", "image/jpeg"),
    ("/number-quest/scenery-tall.jpg", "/home/hatch/workspace/abcollective-site/number-quest/scenery-tall.jpg", "image/jpeg"),
    ("/number-quest/hero-locke.png", "/home/hatch/workspace/abcollective-site/number-quest/hero-locke.png", "image/png"),
    ("/number-quest/hero-lydia.png", "/home/hatch/workspace/abcollective-site/number-quest/hero-lydia.png", "image/png"),
    ("/number-quest/icon-chest.png", "/home/hatch/workspace/abcollective-site/number-quest/icon-chest.png", "image/png"),
    ("/number-quest/icon-map.png", "/home/hatch/workspace/abcollective-site/number-quest/icon-map.png", "image/png"),
    ("/number-quest/icon-cat.png", "/home/hatch/workspace/abcollective-site/number-quest/icon-cat.png", "image/png"),
    ("/number-quest/icon-speaker.png", "/home/hatch/workspace/abcollective-site/number-quest/icon-speaker.png", "image/png"),
    ("/number-quest/enemy-slime.png", "/home/hatch/workspace/abcollective-site/number-quest/enemy-slime.png", "image/png"),
    ("/number-quest/enemy-goblin.png", "/home/hatch/workspace/abcollective-site/number-quest/enemy-goblin.png", "image/png"),
    ("/number-quest/theme.mp3", "/home/hatch/workspace/abcollective-site/number-quest/theme.mp3", "audio/mpeg"),
    ("/word-world/index.html", "/home/hatch/workspace/abcollective-site/word-world/index.html", "text/html"),
    ("/word-world/scenery-wide.jpg", "/home/hatch/workspace/abcollective-site/word-world/scenery-wide.jpg", "image/jpeg"),
    ("/word-world/scenery-tall.jpg", "/home/hatch/workspace/abcollective-site/word-world/scenery-tall.jpg", "image/jpeg"),
    ("/word-world/hero-locke.png", "/home/hatch/workspace/abcollective-site/word-world/hero-locke.png", "image/png"),
    ("/word-world/hero-lydia.png", "/home/hatch/workspace/abcollective-site/word-world/hero-lydia.png", "image/png"),
    ("/word-world/icon-sheet.png", "/home/hatch/workspace/abcollective-site/word-world/icon-sheet.png", "image/png"),
    ("/word-world/theme.mp3", "/home/hatch/workspace/abcollective-site/word-world/theme.mp3", "audio/mpeg"),
    ("/puzzle-lab/index.html", "/home/hatch/workspace/abcollective-site/puzzle-lab/index.html", "text/html"),
    ("/puzzle-lab/lab-wide.jpg", "/home/hatch/workspace/abcollective-site/puzzle-lab/lab-wide.jpg", "image/jpeg"),
    ("/puzzle-lab/lab-tall.jpg", "/home/hatch/workspace/abcollective-site/puzzle-lab/lab-tall.jpg", "image/jpeg"),
    ("/puzzle-lab/mascot-lydia.png", "/home/hatch/workspace/abcollective-site/puzzle-lab/mascot-lydia.png", "image/png"),
    ("/puzzle-lab/theme.mp3", "/home/hatch/workspace/abcollective-site/puzzle-lab/theme.mp3", "audio/mpeg"),
    ("/assets/space-invaders.jpg", "/home/hatch/workspace/abcollective-site/assets/space-invaders.jpg", "image/jpeg"),
    ("/assets/artemis-iv.jpg", "/home/hatch/workspace/abcollective-site/assets/artemis-iv.jpg", "image/jpeg"),
    ("/assets/punk-city.jpg", "/home/hatch/workspace/abcollective-site/assets/punk-city.jpg", "image/jpeg"),
    ("/assets/snake.jpg", "/home/hatch/workspace/abcollective-site/assets/snake.jpg", "image/jpeg"),
    ("/assets/number-quest.jpg", "/home/hatch/workspace/abcollective-site/assets/number-quest.jpg", "image/jpeg"),
    ("/assets/word-world.jpg", "/home/hatch/workspace/abcollective-site/assets/word-world.jpg", "image/jpeg"),
    ("/assets/puzzle-lab.jpg", "/home/hatch/workspace/abcollective-site/assets/puzzle-lab.jpg", "image/jpeg"),
    ("/fruit-farmer/index.html", "/home/hatch/workspace/abcollective-site/fruit-farmer/index.html", "text/html"),
    ("/fruit-farmer/farmers-sheet.png", "/home/hatch/workspace/abcollective-site/fruit-farmer/farmers-sheet.png", "image/png"),
    ("/fruit-farmer/items-sheet.png", "/home/hatch/workspace/abcollective-site/fruit-farmer/items-sheet.png", "image/png"),
    ("/fruit-farmer/farmer-gerald.png", "/home/hatch/workspace/abcollective-site/fruit-farmer/farmer-gerald.png", "image/png"),
    ("/fruit-farmer/farmer-gatumbba.png", "/home/hatch/workspace/abcollective-site/fruit-farmer/farmer-gatumbba.png", "image/png"),
    ("/fruit-farmer/farmer-pakistan.png", "/home/hatch/workspace/abcollective-site/fruit-farmer/farmer-pakistan.png", "image/png"),
    ("/fruit-farmer/farmer-lydia.png", "/home/hatch/workspace/abcollective-site/fruit-farmer/farmer-lydia.png", "image/png"),
    ("/fruit-farmer/scene1-wide.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene1-wide.jpg", "image/jpeg"),
    ("/fruit-farmer/scene1-tall.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene1-tall.jpg", "image/jpeg"),
    ("/fruit-farmer/scene2-wide.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene2-wide.jpg", "image/jpeg"),
    ("/fruit-farmer/scene2-tall.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene2-tall.jpg", "image/jpeg"),
    ("/fruit-farmer/scene3-wide.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene3-wide.jpg", "image/jpeg"),
    ("/fruit-farmer/scene3-tall.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene3-tall.jpg", "image/jpeg"),
    ("/fruit-farmer/scene4-wide.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene4-wide.jpg", "image/jpeg"),
    ("/fruit-farmer/scene4-tall.jpg", "/home/hatch/workspace/abcollective-site/fruit-farmer/scene4-tall.jpg", "image/jpeg"),
    ("/fruit-farmer/theme.mp3", "/home/hatch/workspace/abcollective-site/fruit-farmer/theme.mp3", "audio/mpeg"),
    ("/assets/fruit-farmer.jpg", "/home/hatch/workspace/abcollective-site/assets/fruit-farmer.jpg", "image/jpeg"),
    ("/journey-quest/index.html", "/home/hatch/workspace/abcollective-site/journey-quest/index.html", "text/html"),
    ("/journey-quest/hero-dad.png", "/home/hatch/workspace/abcollective-site/journey-quest/hero-dad.png", "image/png"),
    ("/journey-quest/hero-lydia.png", "/home/hatch/workspace/abcollective-site/journey-quest/hero-lydia.png", "image/png"),
    ("/journey-quest/hero-locke.png", "/home/hatch/workspace/abcollective-site/journey-quest/hero-locke.png", "image/png"),
    ("/journey-quest/icons-sheet.png", "/home/hatch/workspace/abcollective-site/journey-quest/icons-sheet.png", "image/png"),
    ("/journey-quest/land1-wide.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land1-wide.jpg", "image/jpeg"),
    ("/journey-quest/land1-tall.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land1-tall.jpg", "image/jpeg"),
    ("/journey-quest/land2-wide.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land2-wide.jpg", "image/jpeg"),
    ("/journey-quest/land2-tall.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land2-tall.jpg", "image/jpeg"),
    ("/journey-quest/land3-wide.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land3-wide.jpg", "image/jpeg"),
    ("/journey-quest/land3-tall.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land3-tall.jpg", "image/jpeg"),
    ("/journey-quest/land4-wide.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land4-wide.jpg", "image/jpeg"),
    ("/journey-quest/land4-tall.jpg", "/home/hatch/workspace/abcollective-site/journey-quest/land4-tall.jpg", "image/jpeg"),
    ("/journey-quest/theme.mp3", "/home/hatch/workspace/abcollective-site/journey-quest/theme.mp3", "audio/mpeg"),
    ("/assets/journey-quest.jpg", "/home/hatch/workspace/abcollective-site/assets/journey-quest.jpg", "image/jpeg"),
]

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def do(req):
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=120) as resp:
            return resp.status, read_json_response(resp)
    except urllib.error.HTTPError as e:
        try:
            payload = read_json_response(e)
        except Exception:
            payload = {"errors": [{"message": str(e)}]}
        return e.code, payload

def api_token_req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    return req

def jwt_req(method, path, jwt, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Authorization", f"Bearer {jwt}")
    if data:
        req.add_header("Content-Type", "application/json")
    return req

# Build file entries
entries = []  # (path, hash, base64, contentType)
manifest = {}
for path, local, ctype in FILES:
    with open(local, "rb") as fh:
        raw = fh.read()
    b64 = base64.b64encode(raw).decode()
    ext = path.rsplit(".", 1)[-1]
    h = blake3.blake3()
    h.update(b64.encode())
    h.update(ext.encode())
    digest = h.hexdigest()[:32]
    entries.append((path, digest, b64, ctype))
    manifest[path] = digest

hashes = [e[1] for e in entries]
print("manifest:", json.dumps(manifest))

# 1. upload token
status, payload = do(api_token_req("GET", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/upload-token"))
print("upload-token:", status)
result = payload.get("result") or {}
jwt = result.get("jwt") or result.get("token")
if not jwt:
    print(json.dumps(payload)[:1000]); sys.exit(1)

# 2. check-missing
status, payload = do(jwt_req("POST", "/pages/assets/check-missing", jwt, {"hashes": hashes}))
print("check-missing:", status, json.dumps(payload.get("result")))
missing = payload.get("result") or hashes

# 3. upload missing
to_upload = [e for e in entries if e[1] in missing]
if to_upload:
    body = [{"key": h, "value": b64, "metadata": {"contentType": ct}, "base64": True}
            for (_p, h, b64, ct) in to_upload]
    status, payload = do(jwt_req("POST", "/pages/assets/upload", jwt, body))
    print("assets/upload:", status, json.dumps(payload)[:500])
    if status >= 300:
        sys.exit(1)

# 4. upsert-hashes
status, payload = do(jwt_req("POST", "/pages/assets/upsert-hashes", jwt, {"hashes": hashes}))
print("upsert-hashes:", status, json.dumps(payload)[:300])

# 5. deployment with manifest only
import uuid
boundary = "----museform" + uuid.uuid4().hex
parts = []
def add_field(name, value):
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
add_field("manifest", json.dumps(manifest))
add_field("branch", "main")
body = b"".join(parts) + f"--{boundary}--\r\n".encode()
req = urllib.request.Request(
    BASE + f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/deployments",
    data=body, method="POST")
req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
status, payload = do(req)
res = payload.get("result") or {}
print("deployment:", status, res.get("id"), res.get("url"), json.dumps(payload.get("errors")))
