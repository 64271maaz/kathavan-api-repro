"""Tests for the reproducible build of kathavan-api."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
PREFIX = f"kathavan-api-{VERSION}"
ALLOWED_TOP = {"VERSION", "BUILD-INFO.json", "MANIFEST.json", "kathavan_api"}


def build_in(dest):
    """Copy the repo (without git, caches or old builds) to dest, run build.py there,
    and return the path of the artefact."""
    ignore = shutil.ignore_patterns(".git", "dist", "build", "__pycache__", "*.pyc")
    work = os.path.join(dest, "repo")
    shutil.copytree(ROOT, work, ignore=ignore)
    subprocess.run([sys.executable, "build.py"], cwd=work, check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return os.path.join(work, "dist", f"{PREFIX}.tar.gz")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class BuildTests(unittest.TestCase):

    def test_same_commit_same_hash_in_two_folders(self):
        """(a) Two builds in two different temporary folders give the same SHA-256."""
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first = build_in(a)
            second = build_in(b)
            self.assertEqual(sha256_file(first), sha256_file(second))

    def test_only_allowed_members(self):
        """(b) The artefact holds only VERSION, BUILD-INFO.json, MANIFEST.json and kathavan_api/."""
        with tempfile.TemporaryDirectory() as d:
            artefact = build_in(d)
            with tarfile.open(artefact, "r:gz") as tar:
                names = tar.getnames()
            self.assertTrue(names, "artefact is empty")
            for name in names:
                parts = name.split("/")
                self.assertEqual(parts[0], PREFIX, f"bad top folder: {name}")
                self.assertIn(parts[1], ALLOWED_TOP, f"not allowed: {name}")
                self.assertNotIn("__pycache__", parts, f"cache in artefact: {name}")
                self.assertFalse(name.endswith(".pyc"), f"bytecode in artefact: {name}")
                self.assertNotIn("tests", parts, f"tests in artefact: {name}")
                self.assertNotIn("tools", parts, f"tools in artefact: {name}")
                self.assertNotIn("config", parts, f"config in artefact: {name}")
                self.assertNotEqual(name, f"{PREFIX}/build.py", "build.py in artefact")
            self.assertIn(f"{PREFIX}/VERSION", names)
            self.assertIn(f"{PREFIX}/BUILD-INFO.json", names)
            self.assertIn(f"{PREFIX}/MANIFEST.json", names)
            self.assertIn(f"{PREFIX}/kathavan_api/__main__.py", names)

    def test_manifest_paths_and_hashes(self):
        """(c) MANIFEST.json uses '/' paths, and each hash matches the member's content."""
        with tempfile.TemporaryDirectory() as d:
            artefact = build_in(d)
            with tarfile.open(artefact, "r:gz") as tar:
                manifest = json.load(tar.extractfile(f"{PREFIX}/MANIFEST.json"))
                files = manifest["files"]
                self.assertTrue(files, "manifest lists no files")
                for rel, digest in files.items():
                    self.assertNotIn("\\", rel, f"backslash in manifest path: {rel}")
                    self.assertFalse(rel.startswith("/"), f"absolute path: {rel}")
                    member = tar.extractfile(f"{PREFIX}/{rel}")
                    self.assertIsNotNone(member, f"missing member: {rel}")
                    actual = hashlib.sha256(member.read()).hexdigest()
                    self.assertEqual(actual, digest, f"hash mismatch: {rel}")
                self.assertNotIn("MANIFEST.json", files, "manifest lists itself")


if __name__ == "__main__":
    unittest.main()