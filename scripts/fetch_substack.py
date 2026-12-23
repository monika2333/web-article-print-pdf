#!/usr/bin/env python3
"""Fetch a public Substack post and its figures for a print reading edition.

Usage:
    python fetch_substack.py https://blog.eladgil.com/p/ai-10x-in-2027 --out-dir build

Outputs inside --out-dir:
    post.json               full /api/v1/posts/<slug> response (body_html etc.)
    original-article.html   saved public article page
    assets/figures/figure-01.<ext> ...  normalized RGB images, in body order
    images.json             figure number, source URL, dimensions, alt text

Only fetch content the user is entitled to read; this script does not bypass
paywalls or logins. It follows the public Substack API and CDN image URLs.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from lxml import html as LH
from PIL import Image


UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def fetch_bytes(url: str, referer: str | None = None, timeout: int = 60) -> bytes:
    """Download bytes.

    Tries the system proxy first, then a direct connection (a stale local
    proxy is a common cause of "connection reset" on Windows), then curl.
    """
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    errors: list[str] = []

    # Direct first on localhost-heavy Windows setups; system proxy fallback
    # covers corporate networks where a proxy is the only egress.
    for use_proxy in (False, True):
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({} if not use_proxy else None)
        )
        try:
            with opener.open(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            errors.append(f"urllib(proxy={use_proxy}): {e}")

    # Last resort: curl. Windows Schannel can fail its revocation check, so
    # supply --ssl-no-revoke there. Both direct and proxy attempts are made.
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if curl:
        for direct in (True, False):
            cmd = [curl, "-L", "--fail", "--silent", "--show-error", "--max-time", str(timeout)]
            if direct:
                cmd += ["--noproxy", "*"]
            if os.name == "nt":
                cmd.append("--ssl-no-revoke")
            cmd += ["-A", UA]
            if referer:
                cmd += ["-e", referer]
            cmd += ["-o", "-", url]
            r = subprocess.run(cmd, capture_output=True)
            if r.returncode == 0:
                return r.stdout
            errors.append(f"curl(direct={direct}): {r.stderr.decode(errors='replace')[:500]}")
    raise RuntimeError("Download failed: " + url + "\n" + "\n".join(errors))


def parse_post_url(url: str) -> tuple[str, str]:
    u = urllib.parse.urlsplit(url.strip())
    if not u.scheme or not u.netloc:
        raise ValueError("Pass a full article URL, e.g. https://example.substack.com/p/slug")
    m = re.search(r"/p/([^/?#]+)", u.path)
    if not m:
        raise ValueError("Could not find '/p/<slug>' in the article URL")
    return f"{u.scheme}://{u.netloc}", m.group(1)


def normalize_image(data: bytes, out_base: Path, index: int) -> tuple[Path, int, int, str]:
    """Decode, convert to RGB, and save a print asset. Detect the real format."""
    im = Image.open(io.BytesIO(data))
    fmt = (im.format or "").upper()
    width, height = im.size
    if im.mode in ("RGBA", "LA", "P"):
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if fmt == "PNG":
        out = out_base / f"figure-{index:02d}.png"
        im.save(out, "PNG", optimize=True)
        return out, width, height, "PNG"
    out = out_base / f"figure-{index:02d}.jpg"
    im.save(out, "JPEG", quality=94, subsampling=0, optimize=True)
    return out, width, height, fmt or "JPEG"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Public Substack article URL (…/p/<slug>)")
    ap.add_argument("--out-dir", default="build", help="Output directory (default: build)")
    ap.add_argument("--html-name", default="original-article.html")
    args = ap.parse_args()

    origin, slug = parse_post_url(args.url)
    out = Path(args.out_dir).resolve()
    (out / "assets" / "figures").mkdir(parents=True, exist_ok=True)

    api_url = f"{origin}/api/v1/posts/{slug}"
    print(f"[fetch] API: {api_url}")
    post = json.loads(fetch_bytes(api_url).decode("utf-8"))
    (out / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[fetch] page: {args.url}")
    try:
        page_html = fetch_bytes(args.url).decode("utf-8", errors="replace")
        (out / args.html_name).write_text(page_html, encoding="utf-8")
    except Exception as e:
        print(f"[warn] could not save original page HTML: {e}", file=sys.stderr)

    body = post.get("body_html") or ""
    if not body.strip():
        raise SystemExit("No body_html in API response (paid/empty/deleted post?). Stop and inspect in a browser.")
    root = LH.fromstring(body)
    imgs = root.xpath(".//img")
    if not imgs:
        print("[warn] no images found in body_html")

    manifest = []
    for i, img in enumerate(imgs, 1):
        attrs = {}
        if img.get("data-attrs"):
            try:
                attrs = json.loads(img.get("data-attrs"))
            except Exception:
                pass
        # The Substack CDN URL (img@src) is generally fetchable; the raw
        # substack-post-media S3 URL can reset connections on some networks.
        src = img.get("src") or attrs.get("src") or ""
        alt = img.get("alt") or attrs.get("alt") or ""
        if not src:
            print(f"[warn] figure {i}: no src, skipped")
            continue
        try:
            raw = fetch_bytes(src, referer=args.url)
            out_path, w, h, fmt = normalize_image(raw, out / "assets" / "figures", i)
            manifest.append(
                {
                    "number": i,
                    "source_url": src,
                    "file": str(out_path.relative_to(out)).replace("\\", "/"),
                    "width": w,
                    "height": h,
                    "format": fmt,
                    "alt": " ".join(str(alt).split()),
                }
            )
            print(f"[img {i:02d}] {w}x{h} {fmt:4s} -> {out_path.name} ({out_path.stat().st_size:,} bytes)")
            time.sleep(0.15)
        except Exception as e:
            print(f"[error] figure {i}: {e}", file=sys.stderr)

    (out / "images.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # Make image counts and dimensions easy to scan before designing the layout.
    print("\n[summary]")
    print(f"  title       : {post.get('title')}")
    print(f"  subtitle    : {post.get('subtitle')}")
    print(f"  date        : {post.get('post_date')}")
    print(f"  words       : {post.get('wordcount')}")
    print(f"  images      : {len(manifest)}")
    print(f"  output      : {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
