#!/usr/bin/env python3
"""Build the GitHub Pages site by downloading MP3s from a public Yandex Disk folder."""

import json
import os
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

import requests

PUBLIC_KEY = quote(os.environ.get("YANDEX_PUBLIC_KEY", "https://disk.yandex.ru/d/sDqMNThUILUb9w").strip(), safe="")
API = "https://cloud-api.yandex.net/v1/disk/public/resources"
PAGE_SIZE = 100
# GitHub Pages' documented maximum published site size is 1 GB.
# Leave headroom for HTML, images, JSON, and future additions.
MAX_SITE_BYTES = 900 * 1024 * 1024
ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
AUDIO = SITE / "audio"
TIMEOUT = (20, 120)


def api_get(url, *, params=None):
    response = requests.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def list_mp3_files():
    files = []
    offset = 0
    while True:
        data = api_get(API, params={
            "public_key": PUBLIC_KEY,
            "limit": PAGE_SIZE,
            "offset": offset,
        })
        embedded = data.get("_embedded") or {}
        items = embedded.get("items") or []
        for item in items:
            if item.get("type") != "file":
                continue
            name = item.get("name", "")
            if not name.lower().endswith(".mp3"):
                continue
            # The public folder is intentionally flat; reject unsafe paths.
            if not name or name in {".", ".."} or Path(name).name != name:
                raise RuntimeError(f"Unsafe filename returned by Yandex Disk: {name!r}")
            files.append(item)
        offset += len(items)
        total = embedded.get("total")
        if not items or (total is not None and offset >= total) or len(items) < PAGE_SIZE:
            break
    return files


def download_file(item, destination):
    name = item["name"]
    # Yandex's public download endpoint expects a path relative to the shared folder.
    link_data = api_get(
        API + "/download",
        params={"public_key": PUBLIC_KEY, "path": "/" + name},
    )
    href = link_data.get("href")
    if not href:
        raise RuntimeError(f"Yandex did not return a download URL for {name}")

    expected_size = item.get("size")
    downloaded = 0
    with requests.get(href, stream=True, timeout=TIMEOUT) as response:
        response.raise_for_status()
        with destination.open("wb") as output:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                downloaded += len(chunk)
                if downloaded > MAX_SITE_BYTES:
                    raise RuntimeError("Download exceeded the configured GitHub Pages size budget")
                output.write(chunk)
    if expected_size is not None and downloaded != int(expected_size):
        raise RuntimeError(
            f"Incomplete download for {name}: expected {expected_size} bytes, got {downloaded}"
        )
    print(f"Downloaded: {name} ({downloaded / 1024 / 1024:.1f} MiB)")
    return downloaded


def main():
    if not PUBLIC_KEY:
        raise RuntimeError("Missing YANDEX_PUBLIC_KEY environment variable")

    # Start clean so removed files do not survive into the next Pages deployment.
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    AUDIO.mkdir(parents=True)

    # Copy the static page and its optional visual assets.
    for filename in ("index.html", "black.gif", "white.gif"):
        source = ROOT / filename
        if source.exists():
            shutil.copy2(source, SITE / filename)

    files = list_mp3_files()
    total_size = sum(int(item.get("size") or 0) for item in files)
    if total_size > MAX_SITE_BYTES:
        raise RuntimeError(
            f"MP3 collection is {total_size / 1024 / 1024:.1f} MiB; "
            f"configured limit is {MAX_SITE_BYTES / 1024 / 1024:.0f} MiB"
        )

    playlist = []
    actual_total = 0
    for item in files:
        name = item["name"]
        target = AUDIO / name
        actual_total += download_file(item, target)
        playlist.append("audio/" + quote(name, safe=""))

    if actual_total > MAX_SITE_BYTES:
        raise RuntimeError("Downloaded site exceeds the configured size budget")

    (SITE / "playlist.json").write_text(
        json.dumps(playlist, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Build complete: {len(playlist)} MP3 files, {actual_total / 1024 / 1024:.1f} MiB")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
