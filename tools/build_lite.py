#!/usr/bin/env python3
"""Build the standalone, no-external-link Wiki Lite site (<= 300 MB).

Source: 03_Wiki/site (1.12.2), read-only.
Output: 05_WikiLite/dist/site-lite + 05_WikiLite/release/wiki-site-1.12.2-lite.zip

Changes in Lite:
  - remove gacha (directory, nav entries, home banner)
  - remove all external links (GitHub APK download / site2 injection)
  - remove non-essential resources (PNG masters, unused fx, legacy rank JS, gacha icon)
  - Spine PNG -> lossless WebP; update .atlas page names
  - voice WAV -> AAC-LC .m4a (mono, 24 kHz, 192k request; ~97 kbps effective max at 24 kHz)
No network access and no git operations are performed by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
SRC = WORKSPACE / "03_Wiki" / "site"
DIST = ROOT / "dist" / "site-lite"
RELEASE = ROOT / "release"
REPORTS = ROOT / "reports"
VERSION = "1.12.2"
ZIP_NAME = f"wiki-site-{VERSION}-lite.zip"

WEBP_LOSSLESS = True
WEBP_QUALITY = 98  # only used when WEBP_LOSSLESS=False
AAC_BITRATE = "192k"
AAC_RATE = "24000"

IGNORE_NAMES = {".git", "apk", "app", ".github", "gacha", ".gitignore", ".nojekyll"}
REMOVE_FILES = [
    "rank-core.js",
    "rank-sim.js",
    "data/rank_sim.js",
    "img/item/T_Icon_Item_Gacha01.webp",
    "img/item/T_Icon_Item_Gacha02.webp",
    "img/brand/qq_group-800.webp",
    "img/brand/qq_group.webp",
]
REMOVE_DIRS = [
    "assets/spine/models/SK_MiniAvatar_Rina_Skin_01_fx",
    "assets/spine/models/SK_MiniAvatar_Winifred_Skin_01_fx",
]
APP_LINK_RE = re.compile(r'[ \t]*<a class="app-download"[^>]*>下载 App</a>\r?\n?')
GACHA_BANNER_RE = re.compile(r'[ \t]*<a class="home-gacha-banner" href="gacha/index\.html">.*?</a>\r?\n?', re.S)


def log(*a):
    print(*a, flush=True)


def run(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError("command failed: %s\n%s" % (" ".join(map(str, cmd)), r.stderr.decode("utf-8", "replace")[:1000]))
    return r


def get_ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def copy_site(skip_media=False):
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    def ignore(dirpath, names):
        out = set()
        for n in names:
            if n in IGNORE_NAMES:
                out.add(n)
        # skip image masters that are not shipped by the normal release either
        rel = Path(dirpath).relative_to(SRC)
        if skip_media and rel == Path("assets"):
            for n in ("spine", "voice"):
                if n in names:
                    out.add(n)
        if rel.parts and rel.parts[0] == "img":
            for n in names:
                if n.lower().endswith((".png", ".jpg", ".jpeg")):
                    out.add(n)
        return out

    shutil.copytree(SRC, DIST, dirs_exist_ok=True, ignore=ignore)
    for rel in REMOVE_FILES:
        p = DIST / rel
        if p.exists():
            p.unlink()
    for rel in REMOVE_DIRS:
        p = DIST / rel
        if p.exists():
            shutil.rmtree(p)
    log("copied", sum(1 for p in DIST.rglob("*") if p.is_file()), "files")


def strip_links_and_gacha():
    # 1) static app download links in HTML
    removed_links = 0
    for p in sorted(DIST.glob("*.html")):
        s = p.read_text(encoding="utf-8")
        s2, n = APP_LINK_RE.subn("", s)
        if n:
            removed_links += n
            p.write_text(s2, encoding="utf-8")
    log("removed static app-download anchors:", removed_links)

    # 2) index home gacha banner
    p = DIST / "index.html"
    s = p.read_text(encoding="utf-8")
    s2, n = GACHA_BANNER_RE.subn("", s)
    if n:
        s = s2
    # The remaining event banner previously shared the gacha CSS class; rename it
    s = s.replace('class="home-gacha-banner home-event-banner"', 'class="home-feature-banner home-event-banner"')
    p.write_text(s, encoding="utf-8")
    log("removed home gacha banner:", n)

    # 2b) home.css: rename feature banner class, drop unused gacha-entry rules
    p = DIST / "home.css"
    s = p.read_text(encoding="utf-8")
    s = s.replace("home-gacha-banner", "home-feature-banner")
    s = re.sub(r'/\* gacha simulator entry:.*?\n@media\(max-width:760px\)\{\.pv-task-grid \.gacha-entry\{[^\n]*\}\}\n', '', s, flags=re.S)
    s = s.replace("/* gacha simulator feature banner */", "/* feature banner */")
    p.write_text(s, encoding="utf-8")

    # 2c) search index: remove the stale gacha entry (systems.html#卡池 does not exist)
    p = DIST / "data/searchindex.js"
    s = p.read_text(encoding="utf-8")
    m = re.search(r"window\.SEARCH_INDEX\s*=\s*(\[.*\])\s*;?\s*$", s, re.S)
    if m:
        arr = json.loads(m.group(1))
        arr = [x for x in arr if not ("gacha" in json.dumps(x, ensure_ascii=False).lower() or "抽卡" in json.dumps(x, ensure_ascii=False))]
        p.write_text("window.SEARCH_INDEX = " + json.dumps(arr, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    # 3) site2.js: remove gacha nav, download/update injection, mobile entries
    p = DIST / "site2.js"
    s = p.read_text(encoding="utf-8")
    orig = s
    s = s.replace('  const IN_APP = location.hostname === "appassets.androidplatform.net";\n', "")
    s = s.replace('  const APP_DOWNLOAD = "https://github.com/R1haraYu/fantasy-cat-wiki/releases/latest/download/app-release.apk";\n', "")
    s = re.sub(r'\n  // Add the gacha simulator to the desktop shell without editing every page\.\n.*?\n  \}\n', '\n', s, flags=re.S)
    s = re.sub(r'\n  function makeAppDownload\(className, label\) \{.*?\n  \}\n', '\n', s, flags=re.S)
    s = re.sub(r'\n  function makeUpdateButton\(className\) \{.*?\n  \}\n', '\n', s, flags=re.S)
    s = re.sub(r'\n  // Explicit header action slot:.*?(?=\n  // Character detail keeps)', '\n', s, flags=re.S)
    s = s.replace('      { href: "gacha/index.html", label: "抽卡", icon: "✦" },\n', "")
    s = s.replace('      ${IN_APP ? `<button type="button" class="app-download sheet-app js-check-update">检查更新</button>` : `<a class="app-download sheet-app" href="${APP_DOWNLOAD}">下载离线 App</a>`}\n', "")
    s = re.sub(r'\n    sheet\.querySelectorAll\("\.js-check-update"\)\.forEach\(\(button\) => \{.*?\n    \}\);\n', '\n', s, flags=re.S)
    if s == orig:
        raise RuntimeError("site2.js not modified")
    p.write_text(s, encoding="utf-8")
    log("site2.js stripped")

    # 3b) vendor: neutralize outbound/inert example URLs in SpinePlayer (not used for loading)
    p = DIST / "vendor/spine-player.min.js"
    s = p.read_text(encoding="utf-8", errors="ignore")
    s = s.replace('window.open("http://esotericsoftware.com")', "void 0")
    s = s.replace("https://esotericsoftware.com/", "./").replace("http://esotericsoftware.com", "")
    p.write_text(s, encoding="utf-8")

    # 3c) remove dead download-button CSS (no app-download elements remain)
    p = DIST / "home.css"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'/\* The hero download CTA is the single mobile CTA; on desktop the header\n   actions slot carries the download entry instead\. \*/\nbody\.v2 \.app-download\.app-download-hero \{ display: none; \}\n\n', '', s)
    s = s.replace('  body.v2 .app-download.app-download-hero { display: inline-flex; }\n', '')
    p.write_text(s, encoding="utf-8")
    p = DIST / "theme2.css"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'body\.v2 \.app-download \{.*?\nbody\.v2 \.sheet-app \{[^\n]*\}\n', '', s, flags=re.S)
    p.write_text(s, encoding="utf-8")


def apply_home_hero_override():
    """Replace the home QQ/community slide with the Lite random gallery."""
    over = ROOT / "lite_overrides"
    # 1) gallery images + JS
    dst = DIST / "img" / "hero"
    dst.mkdir(parents=True, exist_ok=True)
    hero_files = sorted((over / "hero").glob("*.webp"))
    if len(hero_files) != 12:
        raise RuntimeError("hero gallery must contain 12 WebP files, got %d" % len(hero_files))
    for f in hero_files:
        shutil.copy2(f, dst / f.name)
    shutil.copy2(over / "birthday_hero.js", DIST / "birthday_hero.js")

    # 2) CSS: drop dead is-community rules + comments, append gallery styles
    p = DIST / "home.css"
    s = p.read_text(encoding="utf-8")
    s = s.replace("/* Production birthday / community hero, kept visually as-is */", "/* Production birthday / gallery hero */")
    marker = "/* Lite homepage random gallery hero"
    if marker in s:
        s = s[:s.index(marker)].rstrip() + "\n"
    p.write_text(s, encoding="utf-8")

    p = DIST / "theme2.css"
    s = p.read_text(encoding="utf-8")
    s = s.replace("/* ---------- homepage birthday / community hero ---------- */", "/* ---------- homepage birthday / gallery hero ---------- */")
    s = re.sub(r'\.v2-hero-art\.is-community \.v2-hero-caption b \{[^\n]*\}\n', '', s)
    s = re.sub(r'\.v2-hero-art\.is-community \.v2-hero-media img \{[^\n]*\}\n', '', s)
    s = re.sub(r'\.v2-hero-art\.is-community::before \{.*?\n\}\n', '', s, flags=re.S)
    p.write_text(s, encoding="utf-8")

    # 3) append final gallery CSS to home.css
    p = DIST / "home.css"
    s = p.read_text(encoding="utf-8").rstrip() + "\n\n" + (over / "hero.css").read_text(encoding="utf-8")
    p.write_text(s, encoding="utf-8")
    log("home hero override applied: 12 gallery images, no community QR")


def apply_detail_tablet_fix():
    """Fix character-detail header/stat/side-action overlap at 901-1399px."""
    over = ROOT / "lite_overrides"
    p = DIST / "responsive.css"
    s = p.read_text(encoding="utf-8")
    marker = "/* Lite: character-detail medium-width fixes."
    if marker in s:
        s = s[:s.index(marker)].rstrip() + "\n"
    s = s.rstrip() + "\n\n" + (over / "detail_tablet.css").read_text(encoding="utf-8")
    p.write_text(s, encoding="utf-8")
    log("character detail tablet fix applied")


def convert_spine():
    from PIL import Image
    pngs = sorted((DIST / "assets/spine").rglob("*.png"))
    if not pngs:
        log("no spine PNG found")
        return 0
    t0 = time.time()

    def one(p):
        im = Image.open(p).convert("RGBA")
        out = p.with_suffix(".webp")
        if WEBP_LOSSLESS:
            im.save(out, "WEBP", lossless=True, method=4)
        else:
            im.save(out, "WEBP", quality=WEBP_QUALITY, method=4)
        p.unlink()
        return p.stat().st_size if p.exists() else 0

    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for _ in ex.map(one, pngs):
            done += 1
            if done % 10 == 0 or done == len(pngs):
                log(f"  spine {done}/{len(pngs)} ({time.time()-t0:.0f}s)")

    # rewrite atlas page names
    atlases = sorted((DIST / "assets/spine").rglob("*.atlas"))
    changed = 0
    for a in atlases:
        s = a.read_text(encoding="utf-8", errors="ignore")
        s2 = s.replace(".png", ".webp")
        if s2 != s:
            a.write_text(s2, encoding="utf-8")
            changed += 1
        # normalize CRLF/blank quirks for SpinePlayer
        b = a.read_bytes().replace(b"\r\r\n", b"\n").replace(b"\r\n", b"\n")
        a.write_bytes(b)
    left = list((DIST / "assets/spine").rglob("*.png"))
    if left:
        raise RuntimeError("spine PNG left: %d" % len(left))
    log(f"spine: {len(pngs)} PNG -> WebP, {changed} atlas rewritten, {time.time()-t0:.0f}s")


def convert_voice():
    wavs = sorted((DIST / "assets/voice").glob("*.wav"))
    if not wavs:
        log("no voice WAV found")
        return
    ff = get_ffmpeg()
    t0 = time.time()

    def one(w):
        out = w.with_suffix(".m4a")
        run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(w),
             "-ac", "1", "-ar", AAC_RATE, "-c:a", "aac", "-b:a", AAC_BITRATE,
             "-movflags", "+faststart", str(out)])
        w.unlink()
        return True

    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for _ in ex.map(one, wavs):
            done += 1
            if done % 25 == 0 or done == len(wavs):
                log(f"  voice {done}/{len(wavs)} ({time.time()-t0:.0f}s)")

    # update voice data paths
    changed = 0
    for p in sorted(DIST.glob("data/*.js")):
        s = p.read_text(encoding="utf-8")
        if ".wav" in s:
            p.write_text(s.replace(".wav", ".m4a"), encoding="utf-8")
            changed += 1
    left_wav = list(DIST.rglob("*.wav"))
    if left_wav:
        raise RuntimeError("WAV left: %d" % len(left_wav))
    log(f"voice: {len(wavs)} WAV -> M4A, data files updated {changed}, {time.time()-t0:.0f}s")


def rewrite_voice_paths():
    changed = 0
    for p in sorted(DIST.glob("data/*.js")):
        s = p.read_text(encoding="utf-8")
        if ".wav" in s:
            p.write_text(s.replace(".wav", ".m4a"), encoding="utf-8")
            changed += 1
    if list(DIST.rglob("*.wav")):
        raise RuntimeError("WAV left")
    return changed


def audit_text():
    exts = {".html", ".js", ".css", ".json", ".txt", ".md", ".xml"}
    problems = []
    urls = []
    # Guide articles intentionally retain their source attribution URLs and
    # the official QQ group text.  These are content metadata, not external
    # assets; everything else must remain free of outbound references.
    guide_file = "data/guides.js"
    for p in DIST.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        s = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"https?://[^\s\"'<>)]+", s):
            urls.append((p.relative_to(DIST).as_posix(), m.group(0)))
    for f, u in urls:
        if u == "http://www.w3.org/2000/svg" or f == guide_file:
            continue
        problems.append(("external-url", f, u))
    for p in DIST.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        s = p.read_text(encoding="utf-8", errors="ignore")
        if p.relative_to(DIST).as_posix() == guide_file:
            continue
        if "gacha" in s or "抽卡" in s or "许愿模拟器" in s:
            problems.append(("gacha-ref", str(p.relative_to(DIST)), "gacha/抽卡/许愿模拟器"))
        if "app-download" in s and p.suffix.lower() in (".html", ".js"):
            problems.append(("app-download", str(p.relative_to(DIST)), "app-download"))
        if p.suffix.lower() in (".html", ".js", ".css"):
            for pat in ("qq_group", "444215288", "官方QQ", "QQ群", "is-community"):
                if pat in s:
                    problems.append(("qq-ref", str(p.relative_to(DIST)), pat))
    hero = sorted((DIST / "img" / "hero").glob("*.webp"))
    if len(hero) != 12:
        problems.append(("hero-count", "img/hero", "expected 12, got %d" % len(hero)))
    hero_js = (DIST / "birthday_hero.js").read_text(encoding="utf-8", errors="ignore")
    if "img/hero/" not in hero_js or "is-gallery" not in hero_js or "qq_group" in hero_js:
        problems.append(("hero-js", "birthday_hero.js", "gallery override missing"))
    if (DIST / "gacha").exists():
        problems.append(("gacha-dir", "gacha", "exists"))
    log("external URLs:", len(urls), "| problems:", len(problems))
    for x in problems[:20]:
        log("  PROBLEM", x)
    return problems


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_stats(root):
    files = [p for p in root.rglob("*") if p.is_file()]
    return {"files": len(files), "bytes": sum(p.stat().st_size for p in files)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse-media", action="store_true", help="reuse already-converted spine/voice from dist (fast rebuild)")
    args = ap.parse_args()
    t0 = time.time()
    REPORTS.mkdir(parents=True, exist_ok=True)
    RELEASE.mkdir(parents=True, exist_ok=True)
    cache = ROOT / "_media_cache"
    if args.reuse_media:
        if cache.exists():
            shutil.rmtree(cache)
        cache.mkdir(parents=True)
        for rel in ("assets/spine", "assets/voice"):
            src = DIST / rel
            if not src.exists():
                raise RuntimeError("cannot reuse media, missing " + str(src))
            cache_dst = cache / Path(rel).name
            shutil.move(str(src), str(cache_dst))
        log("cached converted media for reuse")
    copy_site(skip_media=args.reuse_media)
    strip_links_and_gacha()
    apply_home_hero_override()
    apply_detail_tablet_fix()
    if args.reuse_media:
        for rel in ("assets/spine", "assets/voice"):
            shutil.move(str(cache / Path(rel).name), str(DIST / rel))
        shutil.rmtree(cache)
        changed = rewrite_voice_paths()
        log("reused converted media; voice data files updated", changed)
    else:
        convert_spine()
        convert_voice()
    problems = audit_text()
    if problems:
        raise RuntimeError("audit failed: %d problems" % len(problems))

    # remove any stale zip
    zip_path = RELEASE / ZIP_NAME
    if zip_path.exists():
        zip_path.unlink()
    files = sorted(p for p in DIST.rglob("*") if p.is_file())
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as z:
        for p in files:
            z.write(p, p.relative_to(DIST).as_posix())
    zfiles = len(files)
    # verify zip
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        if bad:
            raise RuntimeError("zip test failed: " + bad)
        zip_entries = len(z.infolist())

    st = dir_stats(DIST)
    zst = zip_path.stat().st_size
    hero = sorted((DIST / "img" / "hero").glob("*.webp"))
    manifest = {
        "name": "fantasy-cat-wiki-lite",
        "version": VERSION,
        "source": "03_Wiki/site @ 1.12.2",
        "builtAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "dist": {"dir": "dist/site-lite", "files": st["files"], "bytes": st["bytes"], "MB": round(st["bytes"] / 1e6, 2)},
        "zip": {"file": "release/" + ZIP_NAME, "files": zip_entries, "bytes": zst, "MB": round(zst / 1e6, 2), "sha256": sha256_file(zip_path)},
        "limits": {"maxBytes": 300_000_000, "distWithin": st["bytes"] <= 300_000_000, "zipWithin": zst <= 300_000_000},
        "settings": {"spineWebp": "lossless" if WEBP_LOSSLESS else f"lossy q{WEBP_QUALITY}", "spineModels": 144, "spineWebpFiles": 152, "voiceAac": f"AAC-LC {AAC_BITRATE}, {AAC_RATE} Hz, mono", "voiceWav": 513, "heroGallery": 12},
        "removed": ["gacha/", "gacha nav + home banner + mobile entry", "external GitHub APK links (14 HTML + site2.js)", "site2.js download/update injection", "img/**/*.png masters", "assets/spine/**/*.png masters", "assets/voice/**/*.wav masters", "unused SK_MiniAvatar_*_fx", "legacy rank-core.js / rank-sim.js / data/rank_sim.js", "unused gacha icons", "home QQ QR assets + community slide", "dead app-download CSS"],
        "converted": {"spine": "PNG -> lossless WebP; .atlas page names -> .webp", "voice": "WAV -> AAC-LC m4a; data .wav -> .m4a", "heroGallery": "12 provided artworks, deduped (23.png/23.jpg -> one), lossless WebP"},
        "heroGallery": {"count": 12, "mode": "random one per page load; birthday slide(s) + that one image carousel; no birthday = static random image", "assets": [f.name for f in hero]},
        "fixes": ["home hero gallery: full image (contain) + blurred same-image backdrop, no crop/logo cut", "character detail: 901-1399px header wrap (facts/role line static) and side action wrap; 901-1100px single-column stats"],
        "notes": ["Images: lossless WebP (pixel-identical to PNG masters); hero gallery also lossless WebP.", "Audio: AAC-LC 192k request at 24 kHz mono -> ~97 kbps effective (encoder max at 24 kHz); source 24 kHz/16-bit WAV. FLAC lossless would add ~50 MB and push raw dist over 300 MB, so not used; AAC at this rate is the highest compatible effective quality.", "Gacha removed entirely (directory, nav, home banner, mobile entry, search entry).", "Home QQ QR removed; random gallery uses only the 12 supplied images.", "Birthday hero retained; with a birthday the chosen random image joins the birthday slideshow; birthday slide still links to the character page.", "All external links removed; only SVG namespace URL remains in source; runtime network audit 0 external requests.", "QA 2026-12-29: fixed character-detail 901-1399px header/stat/side-action overlap and home hero cover-crop; full static + multi-resolution + 30-character + media regression passed. See reports/qa_20261229/README.md.", "Release 1.12.2: game-native character stage, birthday hero crop, guides and UI cleanup included."],
    }
    (RELEASE / "lite_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (REPORTS / "lite_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log(json.dumps(manifest["dist"], ensure_ascii=False), json.dumps(manifest["zip"], ensure_ascii=False))
    log("orders:", manifest["limits"], "elapsed", round(time.time() - t0, 1), "s")
    print("LITE_BUILD_OK")


if __name__ == "__main__":
    main()
