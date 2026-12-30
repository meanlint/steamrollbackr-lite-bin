#!/usr/bin/env python3
"""Check foodiemonster/SteamRollbackrLite GitHub Releases and update PKGBUILD."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

RELEASE_API_URL = "https://api.github.com/repos/foodiemonster/SteamRollbackrLite/releases/latest"
ASSET_NAME = "steamrollbackr-lite-linux-x86_64.tar.gz"
USER_AGENT = "steamrollbackr-lite-bin-aur-updater/1.0"


def make_request(url: str) -> urllib.request.Request:
    headers = {"User-Agent": USER_AGENT}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
    return urllib.request.Request(url, headers=headers)


def http_get_json(url: str, timeout: int = 30) -> dict:
    with urllib.request.urlopen(make_request(url), timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_remote_sha256(url: str, timeout: int = 120) -> str:
    h = hashlib.sha256()
    with urllib.request.urlopen(make_request(url), timeout=timeout) as resp:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def read_field(text: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}=([^\n]+)$", text, flags=re.MULTILINE)
    if not match:
        raise ValueError(f"Field '{key}' not found in PKGBUILD")
    return match.group(1).strip().strip("'\"")


def replace_field(text: str, key: str, value: str) -> str:
    updated, count = re.subn(
        rf"^({re.escape(key)}=).*$",
        rf"\g<1>{value}",
        text,
        count=1,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError(f"Failed to replace field '{key}' in PKGBUILD")
    return updated


def write_github_output(outputs: dict[str, str]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as fh:
        for k, v in outputs.items():
            fh.write(f"{k}={v}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pkgbuild",
        type=Path,
        default=Path("PKGBUILD"),
        help="Path to PKGBUILD (default: ./PKGBUILD)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check upstream without modifying PKGBUILD",
    )
    args = parser.parse_args()

    pkgbuild_text = args.pkgbuild.read_text(encoding="utf-8")
    current_pkgver = read_field(pkgbuild_text, "pkgver")
    current_pkgrel = int(read_field(pkgbuild_text, "pkgrel"))

    release = http_get_json(RELEASE_API_URL)
    tag_name = str(release.get("tag_name", "")).strip()
    match = re.fullmatch(r"v?(\d+\.\d+\.\d+)", tag_name)
    if not match:
        raise ValueError(f"Unexpected release tag_name: {tag_name!r}")
    latest_ver = match.group(1)

    if latest_ver == current_pkgver:
        print(f"Already up to date: v{current_pkgver}-{current_pkgrel}")
        write_github_output(
            {
                "updated": "false",
                "pkgver": current_pkgver,
                "pkgrel": str(current_pkgrel),
            }
        )
        return 0

    asset_url = None
    for asset in release.get("assets", []):
        if asset.get("name") == ASSET_NAME:
            asset_url = asset.get("browser_download_url")
            break
    if not asset_url:
        raise ValueError(f"Release {tag_name} is missing expected asset {ASSET_NAME!r}")

    print(f"Update detected: v{current_pkgver}-{current_pkgrel} -> v{latest_ver}-1")
    print(f"Downloading {asset_url} to compute SHA256...")
    latest_sha256 = compute_remote_sha256(asset_url)
    print(f"SHA256: {latest_sha256}")

    if not args.dry_run:
        new_text = pkgbuild_text
        new_text = replace_field(new_text, "pkgver", latest_ver)
        new_text = replace_field(new_text, "pkgrel", "1")
        new_text = replace_field(new_text, "sha256sums", f"('{latest_sha256}')")
        args.pkgbuild.write_text(new_text, encoding="utf-8")
        print(f"Updated {args.pkgbuild}")

    write_github_output(
        {
            "updated": "true",
            "pkgver": latest_ver,
            "pkgrel": "1",
        }
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (urllib.error.URLError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
