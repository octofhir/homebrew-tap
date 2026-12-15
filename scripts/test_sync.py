"""Offline release fixtures. Only temporary files contain generated formulae."""

import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

import sync


def archive(target, mode=0o755, link=False):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as bundle:
        for name in sorted(sync.CONTENTS):
            member = tarfile.TarInfo(name)
            data = f"{target} {name}".encode()
            member.size = len(data)
            if name == "octofhir":
                member.mode = mode
            if link and name == "NOTICE":
                member.type = tarfile.SYMTYPE
                member.linkname = "../outside"
                member.size = 0
            bundle.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


def digest(data):
    return hashlib.sha256(data).hexdigest()


class TestTap(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "Formula/octofhir.rb"
        self.data = {name: archive(name) for name in sync.ARCHIVES}
        self.set_manifest()

    def set_manifest(self):
        self.data["SHA256SUMS"] = "".join(
            f"{digest(self.data[name])}  {name}\n" for name in sync.ARCHIVES
        ).encode()

    def release(self, version="1.2.3", **flags):
        return {
            "tag_name": f"cli-v{version}",
            "prerelease": False,
            "draft": False,
            "assets": [
                {"name": name, "browser_download_url": sync.asset_url(version, name),
                 "size": len(data), "digest": "sha256:" + digest(data), "state": "uploaded"}
                for name, data in self.data.items()
            ],
            **flags,
        }

    def fetch(self, url, path):
        self.assertEqual(url.split("/")[-1], path.name)
        path.write_bytes(self.data[path.name])

    def test_no_stable_release(self):
        releases = [
            self.release(tag_name="v9.0.0"), self.release("3.0.0", draft=True),
            self.release("3.1.0", prerelease=True), self.release("1.1.0-rc.1"),
            self.release("0.1.0\n"), self.release('1.2.3"'),
        ]
        sync.sync(releases, self.path, self.fetch)
        self.assertFalse(self.path.exists())

    def test_numeric_upgrade_and_platforms(self):
        sync.sync([self.release("1.9.9"), self.release("1.10.0")], self.path, self.fetch)
        text = self.path.read_text()
        self.assertIn('version "1.10.0"', text)
        self.assertEqual(text.count("sha256 "), 4)
        for name in sync.ARCHIVES:
            self.assertIn(sync.asset_url("1.10.0", name), text)
            self.assertIn(digest(self.data[name]), text)
        subprocess.run(["ruby", "-c", str(self.path)], check=True)
        sync.sync([self.release("1.10.0")], self.path, self.fetch)
        with self.assertRaises(ValueError):
            sync.sync([self.release()], self.path, self.fetch)
        self.data[sync.ARCHIVES[0]] = archive("replacement")
        self.set_manifest()
        with self.assertRaises(ValueError):
            sync.sync([self.release("1.10.0")], self.path, self.fetch)
        self.assertEqual(text, self.path.read_text())

    def test_corrupt_or_partial_release_keeps_previous_formula(self):
        sync.sync([self.release()], self.path, self.fetch)
        original = self.path.read_bytes()
        for field, value in [
            ("state", "new"), ("digest", "sha256:" + "0"*64),
            ("browser_download_url", "https://example.org/other"), ("size", 1),
        ]:
            release = self.release("1.3.0")
            release["assets"][0][field] = value
            with self.assertRaises(ValueError):
                sync.sync([release], self.path, self.fetch)
        release = self.release("1.3.0")
        release["assets"].pop()
        with self.assertRaises(ValueError):
            sync.sync([release], self.path, self.fetch)
        self.assertEqual(original, self.path.read_bytes())

    def test_manifest_integrity(self):
        release = self.release()
        self.data["SHA256SUMS"] += self.data["SHA256SUMS"]
        for item in [release, self.release()]:
            with self.assertRaises(ValueError):
                sync.sync([item], self.path, self.fetch)
        self.set_manifest()
        self.data[sync.ARCHIVES[0]] = archive("modified")
        with self.assertRaisesRegex(ValueError, "SHA256SUMS mismatch"):
            sync.sync([self.release()], self.path, self.fetch)
        self.assertFalse(self.path.exists())

    def test_archive_layout_and_permissions(self):
        for data in [archive("bad", mode=0o644), archive("bad", link=True)]:
            self.data[sync.ARCHIVES[-1]] = data
            self.set_manifest()
            with self.assertRaises(ValueError):
                sync.sync([self.release()], self.path, self.fetch)
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
