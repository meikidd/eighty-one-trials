#!/usr/bin/env python3
"""Run a batch of fal jobs described in a JSON spec and save their outputs.

    python3 tools/gen.py <spec.json> [--dry-run] [--only a,b] [--force] [--workers 4] [--budget 30] [--yes]

spec.json is a list of jobs:
    {"name": "...", "endpoint": "...", "out": "art-src/...", "input": {...}, "keep_json": false}

- Any input string starting with "@" is a project-relative local file; it is uploaded to fal storage first
  (uploads are cached in tools/.uploads.json by path, mtime and size).
- Jobs whose output file already exists are skipped unless --force, so a batch can be rerun to fill gaps.
- Before running, the batch's estimated cost is printed. If it exceeds --budget (USD, default 30) the batch stops
  unless --yes is given. --dry-run only prints the plan.
- Every finished job is appended to tools/.gen-log.jsonl (name, endpoint, request id, estimate, seconds).
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fal  # noqa: E402
import pricing  # noqa: E402

ROOT = fal.ROOT
CACHE = os.path.join(ROOT, "tools", ".uploads.json")
LOG = os.path.join(ROOT, "tools", ".gen-log.jsonl")
_lock = threading.Lock()


def _load_cache():
    try:
        with open(CACHE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


_cache = _load_cache()


def _upload(rel):
    full = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
    k = f"{os.path.relpath(full, ROOT)}:{os.path.getmtime(full)}:{os.path.getsize(full)}"
    with _lock:
        if k in _cache:
            return _cache[k]
    url = fal.upload(full)
    with _lock:
        _cache[k] = url
        with open(CACHE, "w") as f:
            json.dump(_cache, f, indent=1)
    return url


def _resolve(v):
    if isinstance(v, str) and v.startswith("@"):
        return _upload(v[1:])
    if isinstance(v, list):
        return [_resolve(x) for x in v]
    if isinstance(v, dict):
        return {k: _resolve(x) for k, x in v.items()}
    return v


def _local_refs(v):
    if isinstance(v, str) and v.startswith("@"):
        return [v[1:]]
    if isinstance(v, list):
        return [r for x in v for r in _local_refs(x)]
    if isinstance(v, dict):
        return [r for x in v.values() for r in _local_refs(x)]
    return []


def _result_url(res):
    if res.get("images"):
        return res["images"][0]["url"]
    for k in ("image", "audio", "audio_file", "video", "model_mesh"):
        if isinstance(res.get(k), dict) and res[k].get("url"):
            return res[k]["url"]
    if res.get("masks"):
        return res["masks"][0]["url"]
    raise RuntimeError("no output url in " + json.dumps(res)[:400])


def _one(job, est):
    out = os.path.join(ROOT, job["out"])
    payload = _resolve(job["input"])
    t0 = time.time()
    for attempt in range(5):
        try:
            res, rid = fal.run(job["endpoint"], payload, label=job["name"])
            break
        except fal.FalError as e:
            if attempt == 4 or not e.retryable:
                raise
            time.sleep(min(120, 15 * (attempt + 1)))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if job.get("keep_json"):
        with open(out + ".json", "w") as f:
            json.dump(res, f, indent=1)
    fal.download(_result_url(res), out)
    with _lock, open(LOG, "a") as f:
        f.write(json.dumps({"name": job["name"], "endpoint": job["endpoint"], "out": job["out"], "request_id": rid,
                            "estimate_usd": round(est, 4), "seconds": round(time.time() - t0, 1), "at": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()

    with open(a.spec) as f:
        spec = json.load(f)
    names = [j["name"] for j in spec]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        raise SystemExit(f"duplicate job names: {sorted(dupes)}")
    only = set(filter(None, a.only.split(",")))
    unknown = only - set(names)
    if unknown:
        raise SystemExit(f"--only names not in spec: {sorted(unknown)}")

    jobs = [j for j in spec if (not only or j["name"] in only)]
    todo = [j for j in jobs if a.force or not os.path.exists(os.path.join(ROOT, j["out"]))]
    missing = sorted({r for j in todo for r in _local_refs(j["input"]) if not os.path.exists(os.path.join(ROOT, r))})
    if missing:
        raise SystemExit("reference files missing: " + ", ".join(missing))

    ests = {j["name"]: pricing.estimate(j["endpoint"], j["input"]) for j in todo}
    by_ep = {}
    for j in todo:
        n, c = by_ep.get(j["endpoint"], (0, 0.0))
        by_ep[j["endpoint"]] = (n + 1, c + ests[j["name"]])
    total = sum(ests.values())
    print(f"{a.spec}: {len(jobs)} jobs, {len(jobs) - len(todo)} already done, {len(todo)} to run")
    for ep, (n, c) in sorted(by_ep.items()):
        print(f"  {n:4d} x {ep:48s} ~ ${c:8.2f}")
    print(f"  estimated total ~ ${total:.2f} (budget ${a.budget:.2f})")
    if a.dry_run or not todo:
        return
    if total > a.budget and not a.yes:
        raise SystemExit("over budget: rerun with --yes (or a higher --budget) once the spend is approved")

    fal.key()
    failed = []
    stop = None
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(_one, j, ests[j["name"]]): j for j in todo}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            j = futs[fut]
            if fut.cancelled():
                continue
            try:
                fut.result()
                print(f"[{i}/{len(todo)}] ok   {j['name']}", flush=True)
            except Exception as e:  # noqa: BLE001
                failed.append(j["name"])
                print(f"[{i}/{len(todo)}] FAIL {j['name']}: {e}", flush=True)
                if isinstance(e, fal.FalError) and e.fatal and not stop:
                    stop = str(e)
                    for f in futs:
                        f.cancel()
    if stop:
        print("stopped early, no retry can fix this:", stop)
        sys.exit(2)
    if failed:
        print("failed:", ",".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
