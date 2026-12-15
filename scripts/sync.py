"""Generate the Homebrew formula from a verified stable OctoFHIR CLI release."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen


REPO = "octofhir/fhir-toolbox"
FORMULA = Path("Formula/octofhir.rb")
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
SYSTEMS = {"macos": "apple-darwin", "linux": "unknown-linux-gnu"}
CPUS = {"arm": "aarch64", "intel": "x86_64"}
ARCHIVES = [
    f"octofhir-{cpu}-{system}.tar.gz"
    for system in SYSTEMS.values()
    for cpu in CPUS.values()
]
CONTENTS = {"octofhir", "LICENSE", "NOTICE", "README.md"}


def latest(releases):
    candidates = {}
    for release in releases:
        tag = release["tag_name"]
        if release["draft"] or release["prerelease"] or not re.fullmatch("cli-v" + VERSION, tag):
            continue
        key = tuple(map(int, tag.removeprefix("cli-v").split(".")))
        candidates[key] = release
    return candidates[max(candidates)] if candidates else None


def asset_url(version, name):
    return f"https://github.com/{REPO}/releases/download/cli-v{version}/{name}"


def fetch(url, path):
    with urlopen(url, timeout=90) as response, path.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            output.write(chunk)


def download(release, name, directory, fetcher):
    assets = [a for a in release["assets"] if a["name"] == name]
    if len(assets) != 1 or assets[0]["state"] != "uploaded":
        raise ValueError(f"Missing or duplicate uploaded asset {name}")
    asset = assets[0]
    url = asset_url(release["tag_name"][5:], name)
    if asset["browser_download_url"] != url:
        raise ValueError(f"Unexpected release URL for {name}")
    path = directory / name
    fetcher(url, path)
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            sha.update(chunk)
    digest = sha.hexdigest()
    if asset["size"] != path.stat().st_size or asset["digest"] != "sha256:" + digest:
        raise ValueError(f"GitHub size or digest mismatch for {name}")
    return path, digest


def read_sums(path):
    checksums = {}
    for line in path.read_text(encoding="ascii").splitlines():
        entry = re.fullmatch(r"([a-f0-9]{64})  ([a-zA-Z0-9_.-]+)", line)
        if not entry or entry[2] in checksums:
            raise ValueError("Malformed or duplicate SHA256SUMS entry")
        checksums[entry[2]] = entry[1]
    if not set(ARCHIVES) <= checksums.keys():
        raise ValueError("Missing native archive in SHA256SUMS")
    return checksums


def verify_archive(path):
    with tarfile.open(path, mode="r:gz") as archive:
        members = archive.getmembers()
        if len(members) != len(CONTENTS) or set(archive.getnames()) != CONTENTS:
            raise ValueError(f"Unexpected archive layout in {path.name}")
        if not all(m.isfile() and m.size > 0 for m in members):
            raise ValueError(f"Expected nonempty regular files in {path.name}")
        if not archive.getmember("octofhir").mode & 0o111:
            raise ValueError(f"Missing executable permission in {path.name}")


def formula(version, sums):
    lines = [
        "class Octofhir < Formula",
        '  desc "Command-line tools for FHIR validation, queries and HTTP clients"',
        f'  homepage "https://github.com/{REPO}"',
        f'  version "{version}"',
        '  license "Apache-2.0"',
    ]
    for platform, system in SYSTEMS.items():
        lines.extend(["", f"  on_{platform} do"])
        for arch, cpu in CPUS.items():
            name = f"octofhir-{cpu}-{system}.tar.gz"
            lines.extend([
                f"    on_{arch} do",
                f'      url "{asset_url(version, name)}"',
                f'      sha256 "{sums[name]}"',
                "    end",
            ])
        lines.append("  end")
    return "\n".join(lines) + """

  def install
    bin.install "octofhir"
    doc.install "README.md", "LICENSE", "NOTICE"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/octofhir --version")
    assert_match "validate", shell_output("#{bin}/octofhir --offline doctor --format json")
  end
end
"""


def sync(releases, destination=FORMULA, fetcher=fetch):
    release = latest(releases)
    if not release:
        if destination.exists():
            raise ValueError("Existing formula but no stable CLI release found")
        print("Waiting for the first stable CLI release")
        return
    version = release["tag_name"][5:]
    previous = destination.read_text() if destination.exists() else None
    if previous:
        match = re.search(r'^  version "(' + VERSION + ')"$', previous, re.MULTILINE)
        if not match or tuple(map(int, match[1].split("."))) > tuple(map(int, version.split("."))):
            raise ValueError("Cannot establish a safe version upgrade")
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        manifest, _ = download(release, "SHA256SUMS", directory, fetcher)
        sums = read_sums(manifest)
        text = formula(version, sums)
        if previous and match[1] == version:
            if text != previous:
                raise ValueError("Refusing to replace an existing version")
            print(f"Already at {version}")
            return
        for name in ARCHIVES:
            path, digest = download(release, name, directory, fetcher)
            if digest != sums[name]:
                raise ValueError(f"SHA256SUMS mismatch for {name}")
            verify_archive(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text)
    print(f"Verified all four archives for {version}")


if __name__ == "__main__":
    result = subprocess.check_output([
        "gh", "api", "--paginate", "--slurp", f"repos/{REPO}/releases?per_page=100"
    ])
    sync(release for page in json.loads(result) for release in page)
