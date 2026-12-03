#!/usr/bin/env python3
"""Build the three exact extension release files from the checked-out sources."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {".json", ".js", ".css", ".html", ".png"}
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def package(source, output, version):
    files = sorted(source.iterdir())
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            if path.suffix not in SUFFIXES:
                continue
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Unexpected extension source: {path.name}")
            info = ZipInfo(path.name)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert {"popup.html", "popup.css", "manifest.json"} <= set(archive.namelist())
        assert json.loads(archive.read("manifest.json"))["version"] == version


def main():
    chromium, firefox = ROOT / "chromium", ROOT / "firefox"
    versions = [json.loads((p / "manifest.json").read_text())["version"] for p in (chromium, firefox)]
    version = versions[0]
    if not VERSION.fullmatch(version) or versions[1] != version:
        raise ValueError("Extension manifests must share a stable version")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    release = {}
    for family, source, suffix in (("chrome", chromium, "zip"), ("edge", chromium, "zip"),
                                    ("firefox", firefox, "xpi")):
        path = dist / f"goatEQ-v{version}-{family}.{suffix}"
        package(source, path, version)
        release[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (dist / "SHA256SUMS").write_text("".join(f"{digest}  {name}\n" for name, digest in release.items()))


if __name__ == "__main__":
    main()
