#!/usr/bin/env python3
"""Build the kathavan-api release artefact reproducibly.

Usage (from the repository root):  python build.py

Output:
    dist/kathavan-api-<version>.tar.gz   the release artefact (same bytes on any machine)
    dist/build-record.json               who/when/where it was built (NOT in the artefact)
"""
import calendar
import datetime
import getpass
import gzip
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import uuid

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
PKG_SRC = os.path.join(ROOT, "src", "kathavan_api")
NAME = "kathavan-api"
TEXT_EXTENSIONS = {".py", ".html", ".css", ".js", ".json", ".md", ".txt", ".svg"}
TIDY_EXTENSIONS = {".html", ".css", ".js"}
SKIP_DIR_NAMES = {"__pycache__"}
SKIP_FILE_EXTENSIONS = {".pyc", ".pyo"}


def read_version():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def source_date_for(version):
    """Release date from CHANGELOG.md, for a line such as '## 2.15.0 - 2026-12-18'."""
    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^##\s*" + re.escape(version) + r"\b.*?(\d{4}-\d{2}-\d{2})", text, re.M)
    if not m:
        sys.exit(f"build: no release date for {version} in CHANGELOG.md")
    return m.group(1)


def mtime_for(source_date):
    """Fixed timestamp for every file in the archive."""
    if "SOURCE_DATE_EPOCH" in os.environ:
        return int(os.environ["SOURCE_DATE_EPOCH"])
    y, m, d = map(int, source_date.split("-"))
    return calendar.timegm((y, m, d, 0, 0, 0))


def collect_package_files():
    """Only the files under src/kathavan_api/, in sorted order, without caches."""
    found = []
    for dirpath, dirnames, filenames in os.walk(PKG_SRC):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
        for name in filenames:
            if os.path.splitext(name)[1] in SKIP_FILE_EXTENSIONS:
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, PKG_SRC).replace(os.sep, "/")
            found.append((rel, full))
    return sorted(found)


def read_normalized(path):
    """Text files (any name or extension) get LF endings. Front-end files also lose trailing spaces.
    Binary files (contain NUL bytes or are not valid UTF-8) are copied unchanged."""
    with open(path, "rb") as f:
        data = f.read()
    if b"\x00" in data:
        return data
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    data = data.replace(b"\r\n", b"\n")
    if os.path.splitext(path)[1] in TIDY_EXTENSIONS:
        lines = data.split(b"\n")
        if lines and lines[-1] == b"":
            lines.pop()
        data = b"".join(line.rstrip(b" \t") + b"\n" for line in lines)
    return data


def json_bytes(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def git_commit():
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                           capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def main():
    version = read_version()
    source_date = source_date_for(version)
    mtime = mtime_for(source_date)
    prefix = f"{NAME}-{version}"

    # Every file of the release: path inside the release folder -> bytes.
    contents = {"VERSION": read_normalized(os.path.join(ROOT, "VERSION"))}
    for rel, full in collect_package_files():
        data = read_normalized(full)
        if full.endswith(".py"):
            try:
                compile(data, rel, "exec")  # syntax check, writes no files
            except SyntaxError as e:
                sys.exit(f"build: syntax error in {rel}: {e}")
        contents["kathavan_api/" + rel] = data

    contents["BUILD-INFO.json"] = json_bytes(
        {"name": NAME, "version": version, "source_date": source_date})
    manifest = {"files": {p: sha256_bytes(d) for p, d in contents.items()}}
    contents["MANIFEST.json"] = json_bytes(manifest)

    # Write the tarball with fixed owner, mode, mtime and gzip header.
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, prefix + ".tar.gz")
    with open(out, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.GNU_FORMAT) as tar:
                for path in sorted(contents):
                    data = contents[path]
                    ti = tarfile.TarInfo(f"{prefix}/{path}")
                    ti.size = len(data)
                    ti.mtime = mtime
                    ti.mode = 0o644
                    ti.uid = ti.gid = 0
                    ti.uname = ti.gname = ""
                    tar.addfile(ti, io.BytesIO(data))

    with open(out, "rb") as f:
        artefact_sha = sha256_bytes(f.read())

    # Build facts go next to the artefact, not inside it.
    record = {
        "artefact": os.path.basename(out),
        "artefact_sha256": artefact_sha,
        "built_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "build_id": str(uuid.uuid4()),
        "builder": f"{getpass.getuser()}@{platform.node()}",
        "python": sys.version,
        "source_root": ROOT,
        "git_commit": git_commit(),
    }
    with open(os.path.join(DIST, "build-record.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json_bytes(record).decode("utf-8"))

    print(f"built {os.path.relpath(out, ROOT)}")
    print(f"sha256 {artefact_sha}")


if __name__ == "__main__":
    main()