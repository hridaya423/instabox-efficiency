#!/usr/bin/env python3
"""Show where instabox credits go. Reads only; changes nothing.

audit.py            this month's cost, and each box that wastes money
audit.py --by-box   also the month's spend by size and by name (INSTABOX_API_KEY, scope machines:read)
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
import urllib.parse

SIZES = (2, 4, 8, 16, 32)
API = os.environ.get("INSTABOX_API_URL", "https://api.instabox.sh")


def cli(*args):
    try:
        out = subprocess.run(["instabox", *args, "--json"], capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("audit: the instabox CLI is not installed")
    if out.returncode:
        sys.exit(f"audit: instabox {' '.join(args)} failed: {out.stderr.strip()}")
    return json.loads(out.stdout)


def rows(data, key):
    return data if isinstance(data, list) else data.get(key) or []


def findings(box):
    spec = box.get("spec") or {}
    out = []
    if box.get("state") == "running" and spec.get("vcpus", 0) >= 8:
        out.append(f"running with {spec['vcpus']} cores: check `instabox metrics {box['name']}`")
    if not box.get("free"):
        idle = box.get("autoSuspendAfterSeconds")
        if not idle:
            out.append("never pauses when idle")
        elif idle > 600:
            out.append(f"pauses only after {idle // 60} idle minutes")
    if box.get("state") != "running":
        out.append(f"{box.get('state')}, still holds {spec.get('persistentDiskGiB', 0)} GiB of disk")
    if not box.get("deleteAt"):
        out.append("no delete deadline")
    return out


def by_box(machines):
    sizes, names = collections.defaultdict(lambda: [0, 0.0]), collections.defaultdict(lambda: [0, 0.0])
    for m in machines:
        seconds = m.get("runningSeconds") or 0
        if not seconds:
            continue
        cost = m.get("computeUSD") or 0
        cores = m["vcpuSeconds"] / seconds
        for group, key in ((sizes, min(SIZES, key=lambda n: abs(n - cores))), (names, re.split(r"[-_0-9]", m["name"])[0] or m["name"])):
            group[key][0] += 1
            group[key][1] += cost
    return sizes, names


def fetch_machines(start, end):
    key = os.environ.get("INSTABOX_API_KEY")
    if not key:
        sys.exit("audit: --by-box needs INSTABOX_API_KEY (scope machines:read)")
    found = []
    while True:
        query = urllib.parse.urlencode({"from": start, "to": end, "limit": 100, "offset": len(found)})
        config = f'url = "{API}/v1/usage/machines?{query}"\nheader = "X-API-Key: {key}"\n'
        out = subprocess.run(["curl", "-sS", "--fail-with-body", "--max-time", "30", "-K", "-"], input=config, capture_output=True, text=True)
        if out.returncode:
            sys.exit(f"audit: the usage request failed: {out.stdout.strip() or out.stderr.strip()}")
        page = json.loads(out.stdout)
        found += page["machines"]
        if not page["machines"] or len(found) >= page.get("total", 0):
            return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--by-box", action="store_true")
    args = parser.parse_args()

    cost = cli("usage").get("cost") or {}
    print(f"This month: ${cost.get('costUSD', 0):.2f}   credits left: ${cost.get('creditsUSD', 0):.2f}")
    for label, field in (("cores and memory", "runtimeUSD"), ("disk", "storageUSD"), ("GPU", "gpuUSD"), ("volume", "volumeUSD"), ("egress", "egressUSD")):
        print(f"  {label:<18}${cost.get(field) or 0:.2f}")
    print(f"Disk: {cost.get('allocatedDiskGiB', 0)} GiB allocated, {cost.get('includedDiskGiB', 0)} included, {cost.get('billableDiskGiB', 0)} billed now")

    boxes = rows(cli("ls"), "machines")
    print(f"\nBoxes: {len(boxes)}")
    for box in sorted(boxes, key=lambda b: -(b.get("spec") or {}).get("persistentDiskGiB", 0)):
        notes = findings(box)
        if notes:
            print(f"  {box['name']}: {'; '.join(notes)}")

    if args.by_box:
        machines = fetch_machines(cost["periodStart"], cost["periodEnd"])
        sizes, names = by_box(machines)
        total = sum(c for _, c in sizes.values()) or 1
        print(f"\nCore and memory cost of {len(machines)} boxes this month, at list price")
        for cores, (count, usd) in sorted(sizes.items(), key=lambda kv: -kv[1][1]):
            print(f"  {cores:>3} cores  {count:>5} boxes  ${usd:>8.2f}  {usd / total:>4.0%}")
        print("By first word of the name")
        for name, (count, usd) in sorted(names.items(), key=lambda kv: -kv[1][1])[:10]:
            print(f"  {name:<18}{count:>5} boxes  ${usd:>8.2f}")


if __name__ == "__main__":
    main()
