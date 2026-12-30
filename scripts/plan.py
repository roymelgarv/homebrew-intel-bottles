#!/usr/bin/env python3
"""Decide which bottles have to be built.

A formula needs a build when homebrew/core has no bottle an Intel Mac on
Sequoia can use, and index.json does not already hold its current version.
Prints a GitHub Actions matrix: [{"root": "eza", "build": "openssl@4 ... eza"}].
"""
import json
import os
import sys
import urllib.parse
import urllib.request

# Intel tags have no arch prefix. Homebrew accepts bottles from older macOS.
USABLE = ("sequoia", "sonoma", "ventura", "monterey", "big_sur", "all")
API = "https://formulae.brew.sh/api/formula/{}.json"
cache = {}


def formula(name):
    if name not in cache:
        url = API.format(urllib.parse.quote(name))
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
        # Per-OS differences (extra dependencies on Intel Sequoia, etc.)
        data.update((data.get("variations") or {}).get("sequoia", {}))
        cache[name] = data
    return cache[name]


def pkg_version(f):
    rev = f.get("revision") or 0
    return f["versions"]["stable"] + (f"_{rev}" if rev else "")


def has_official_bottle(f):
    files = ((f.get("bottle") or {}).get("stable") or {}).get("files", {})
    return any(tag in files for tag in USABLE)


def closure(name, out):
    """Runtime dependencies first, then the formula itself."""
    for dep in formula(name)["dependencies"]:
        if dep not in out:
            closure(dep, out)
    if name not in out:
        out.append(name)
    return out


def main():
    root_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    with open(os.path.join(root_dir, "index.json")) as fh:
        index = json.load(fh)
    only = os.environ.get("ONLY", "").split()
    if only:
        roots = only
    else:
        with open(os.path.join(root_dir, "packages.txt")) as fh:
            roots = [l.strip() for l in fh if l.strip() and not l.startswith("#")]

    matrix = []
    for root in roots:
        build = []
        for name in closure(root, []):
            f = formula(name)
            have = index.get(name, {}).get("version")
            want = pkg_version(f)
            if has_official_bottle(f):
                state = "official bottle"
            elif have == want:
                state = "already built"
            else:
                state = f"BUILD (have {have or 'none'})"
                build.append(name)
            print(f"{root}: {name} {want}: {state}", file=sys.stderr)
        if build:
            matrix.append({"root": root, "build": " ".join(build)})
    print(json.dumps(matrix))


if __name__ == "__main__":
    main()
