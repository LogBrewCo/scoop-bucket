#!/usr/bin/env python3
"""Validate Scoop manifest schema, autoupdate consistency, and live release checksum."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
EXPECTED_AUTOUPDATE_URL = (
    "https://github.com/LogBrewCo/cli/releases/download/v$version/logbrew-cli-x86_64-pc-windows-msvc.zip"
)
REQUIRED_FIELDS = (
    "version",
    "description",
    "homepage",
    "license",
    "architecture",
    "bin",
    "checkver",
    "autoupdate",
)


def validate_manifest_data(manifest: object) -> tuple[str, str, str]:
    if not isinstance(manifest, dict):
        raise TypeError("manifest root must be a JSON object")

    for key in REQUIRED_FIELDS:
        if key not in manifest or not manifest[key]:
            raise ValueError(f"missing required field: {key}")

    version = manifest["version"]
    if not isinstance(version, str) or not SEMVER_RE.fullmatch(version):
        raise ValueError(f"invalid version: {version!r}")

    description = manifest["description"]
    if not isinstance(description, str) or not description.strip():
        raise ValueError("description must be a non-empty string")

    if manifest["homepage"] != "https://logbrew.co":
        raise ValueError(f"unexpected homepage: {manifest['homepage']!r}")
    if manifest["license"] != "MIT":
        raise ValueError(f"unexpected license: {manifest['license']!r}")
    if manifest["bin"] != "logbrew.exe":
        raise ValueError(f"unexpected bin: {manifest['bin']!r}")

    architecture = manifest["architecture"]
    if not isinstance(architecture, dict) or not isinstance(architecture.get("64bit"), dict):
        raise TypeError("architecture.64bit must be a JSON object")
    arch64 = architecture["64bit"]

    url = arch64.get("url")
    expected_url = EXPECTED_AUTOUPDATE_URL.replace("$version", version)
    if url != expected_url:
        raise ValueError(f"unexpected url: {url!r}")

    expected_hash = arch64.get("hash")
    if not isinstance(expected_hash, str) or not SHA256_RE.fullmatch(expected_hash):
        raise ValueError(f"invalid sha256 hash: {expected_hash!r}")

    checkver = manifest["checkver"]
    if not isinstance(checkver, dict) or checkver.get("github") != "https://github.com/LogBrewCo/cli":
        raise ValueError("unexpected checkver.github")

    autoupdate = manifest["autoupdate"]
    if not isinstance(autoupdate, dict):
        raise TypeError("autoupdate must be a JSON object")
    auto_arch = autoupdate.get("architecture")
    if not isinstance(auto_arch, dict) or not isinstance(auto_arch.get("64bit"), dict):
        raise TypeError("autoupdate.architecture.64bit must be a JSON object")
    auto_url = auto_arch["64bit"].get("url")
    if auto_url != EXPECTED_AUTOUPDATE_URL:
        raise ValueError(f"unexpected autoupdate url: {auto_url!r}")

    auto_hash = autoupdate.get("hash")
    if not isinstance(auto_hash, dict) or auto_hash.get("url") != "$url.sha256":
        raise ValueError("unexpected autoupdate hash url")

    return version, url, expected_hash


def validate_manifest_text(text: str) -> tuple[str, str, str]:
    manifest = json.loads(text)
    return validate_manifest_data(manifest)


def verify_live_release(url: str, expected_hash: str) -> None:
    if not url.startswith("https://github.com/LogBrewCo/cli/releases/download/"):
        raise ValueError(f"refusing to fetch untrusted release URL: {url!r}")

    curl_bin = shutil.which("curl") or "/usr/bin/curl"
    subprocess.run(
        [
            curl_bin,
            "--proto",
            "=https",
            "--tlsv1.2",
            "--location",
            "--head",
            "--fail",
            "--silent",
            "--show-error",
            "--max-time",
            "30",
            "--user-agent",
            "logbrew-scoop-bucket-ci",
            url,
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    sha_proc = subprocess.run(
        [
            curl_bin,
            "--proto",
            "=https",
            "--tlsv1.2",
            "--location",
            "--fail",
            "--silent",
            "--show-error",
            "--max-time",
            "30",
            "--user-agent",
            "logbrew-scoop-bucket-ci",
            f"{url}.sha256",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    parts = sha_proc.stdout.strip().split()
    if not parts:
        raise ValueError("empty sha256 file from release asset")
    actual_hash = parts[0].lower()
    if actual_hash != expected_hash:
        raise ValueError(f"hash mismatch: {actual_hash} != {expected_hash}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Scoop manifest schema and release hash.")
    parser.add_argument(
        "manifest",
        nargs="?",
        default=str(pathlib.Path(__file__).resolve().parent.parent / "bucket" / "logbrew.json"),
        help="Path to the Scoop manifest JSON file.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Validate schema and autoupdate rules without contacting GitHub.",
    )
    args = parser.parse_args(argv)

    manifest_path = pathlib.Path(args.manifest)
    version, url, expected_hash = validate_manifest_text(manifest_path.read_text(encoding="utf-8"))
    if not args.offline:
        verify_live_release(url, expected_hash)
    print(f"Validated {manifest_path} for v{version} ({expected_hash})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
