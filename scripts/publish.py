#!/usr/bin/env python3
"""Upload the bottles in a directory to the release and update index.json."""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

RELEASE = "bottles"


def main(directory):
    root_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    index_path = os.path.join(root_dir, "index.json")
    with open(index_path) as fh:
        index = json.load(fh)
    os.makedirs("upload", exist_ok=True)
    uploads = []
    for path in sorted(glob.glob(os.path.join(directory, "**", "*.bottle.json"), recursive=True)):
        with open(path) as fh:
            data = json.load(fh)
        for full_name, entry in data.items():
            name = full_name.split("/")[-1]
            for tag, info in entry["bottle"]["tags"].items():
                file = info["local_filename"]
                src = os.path.join(os.path.dirname(path), file)
                with open(src, "rb") as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                if sha != info["sha256"]:
                    sys.exit(f"checksum mismatch: {file}")
                # GitHub rewrites special characters in asset names.
                asset = re.sub(r"[^A-Za-z0-9._-]", "-", file)
                shutil.copy(src, os.path.join("upload", asset))
                uploads.append(os.path.join("upload", asset))
                index[name] = {
                    "version": entry["formula"]["pkg_version"],
                    "tag": tag,
                    "file": file,
                    "asset": asset,
                    "sha256": sha,
                }
    if not uploads:
        print("nothing to publish")
        return
    if subprocess.run(["gh", "release", "view", RELEASE], capture_output=True).returncode:
        subprocess.run(["gh", "release", "create", RELEASE, "--title", "Bottles",
                        "--notes", "Current bottles. index.json lists versions and checksums."], check=True)
    subprocess.run(["gh", "release", "upload", RELEASE, "--clobber", *sorted(set(uploads))], check=True)
    with open(index_path, "w") as fh:
        json.dump(index, fh, indent=2, sort_keys=True)
        fh.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
