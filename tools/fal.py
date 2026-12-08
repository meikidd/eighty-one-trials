#!/usr/bin/env python3
"""Minimal fal.ai queue client for the asset scripts. Nothing here is imported by the game.

    from fal import run, upload, download

The key is read from the FAL_KEY environment variable, or else from FAL_KEY=... in the project's .env.local.
The key is never printed.

    python3 tools/fal.py check     # says whether a key was found, without calling fal
"""
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = "https://queue.fal.run/"
STORAGE = "https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3"


def _read_env_file(path):
    out = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return out


def key():
    k = os.environ.get("FAL_KEY") or _read_env_file(os.path.join(ROOT, ".env.local")).get("FAL_KEY", "")
    if not k:
        raise SystemExit("FAL_KEY not found: put FAL_KEY=... in .env.local at the project root")
    return k


class FalError(RuntimeError):
    def __init__(self, msg, code=None, body=""):
        super().__init__(msg)
        self.code = code
        self.body = body

    @property
    def fatal(self):
        """Errors no retry can fix (bad key, empty balance): the whole batch should stop."""
        b = self.body or str(self)
        return self.code == 401 or "Exhausted balance" in b

    @property
    def retryable(self):
        b = self.body or str(self)
        if self.fatal:
            return False
        return self.code in (429, 500, 502, 503, 504) or "content_policy_violation" in b or "User is locked" in b


def _http(url, data=None, method=None, timeout=120):
    headers = {"Authorization": f"Key {key()}"}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method or ("POST" if body is not None else "GET"), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")[:800]
        raise FalError(f"HTTP {e.code} from {url.split('?')[0]}: {text}", e.code, text) from None


def submit(endpoint, payload):
    """Queue a job. Returns fal's job record (request_id, status_url, response_url)."""
    return _http(QUEUE + endpoint, payload)


def wait(job, timeout=1800, poll=4.0, label=""):
    t0 = time.time()
    while True:
        try:
            st = _http(job["status_url"])
        except FalError as e:
            if e.code and e.code >= 500 and time.time() - t0 < timeout:
                time.sleep(poll)
                continue
            raise
        s = st.get("status")
        if s == "COMPLETED":
            return _http(job["response_url"])
        if s not in ("IN_QUEUE", "IN_PROGRESS"):
            raise FalError(f"{label}: unexpected status {json.dumps(st)[:400]}")
        if time.time() - t0 > timeout:
            raise TimeoutError(f"{label}: timed out after {timeout}s (request {job.get('request_id')})")
        time.sleep(poll)


def run(endpoint, payload, label="", timeout=1800):
    """Submit and wait. Returns (result, request_id)."""
    job = submit(endpoint, payload)
    return wait(job, timeout=timeout, label=label), job.get("request_id")


def upload(path):
    """Upload a local file to fal storage; returns its URL (usable as an image_urls entry)."""
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    init = _http(STORAGE, {"file_name": os.path.basename(path), "content_type": ctype})
    with open(path, "rb") as f:
        data = f.read()
    req = urllib.request.Request(init["upload_url"], data=data, method="PUT", headers={"Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=600) as r:
        r.read()
    return init["file_url"]


def download(url, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch"})
    tmp = path + ".part"
    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    os.replace(tmp, path)
    return path


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        src = "environment" if os.environ.get("FAL_KEY") else ".env.local"
        key()
        print(f"FAL_KEY found (from {src})")
    else:
        print(__doc__)
