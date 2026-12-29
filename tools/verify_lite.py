#!/usr/bin/env python3
"""Verify the Wiki Lite repo (docs/ + release manifest + optional release zip).

No network, no writes. In a fresh clone the 262 MB zip is not committed (it is a
GitHub Release asset), so zip checks are skipped unless the zip is present.
"""
from __future__ import annotations
import hashlib, json, re, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "docs"
ZIP = ROOT / "release" / "wiki-site-1.12.1-lite.zip"
MAN = ROOT / "release" / "lite_manifest.json"
MAXB = 300_000_000
problems = []

def check(cond, msg):
    if not cond:
        problems.append(msg)

def sizeof(root):
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file())

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

check(DIST.is_dir(), "docs/ missing")
check(MAN.is_file(), "release/lite_manifest.json missing")
if DIST.is_dir() and MAN.is_file():
    m = json.loads(MAN.read_text(encoding="utf-8"))
    dbytes = sizeof(DIST)
    check(dbytes <= MAXB, f"docs {dbytes} > 300MB")
    check(dbytes == m["dist"]["bytes"], "manifest docs bytes mismatch")
    check(m["limits"]["distWithin"], "manifest distWithin false")
    if ZIP.is_file():
        zbytes = ZIP.stat().st_size
        check(zbytes <= MAXB, f"zip {zbytes} > 300MB")
        check(zbytes == m["zip"]["bytes"], "manifest zip bytes mismatch")
        check(sha(ZIP) == m["zip"]["sha256"], "manifest zip sha mismatch")
        check(m["limits"]["zipWithin"], "manifest zipWithin false")
        with zipfile.ZipFile(ZIP) as z:
            check(z.testzip() is None, "zip CRC error")
            check(len(z.infolist()) == m["zip"]["files"], "zip entry count mismatch")
            names = set(z.namelist())
            for f in ("index.html", "data/searchindex.js", "assets/voice/A_Voice_10001_Login.m4a", "img/hero/06_worship.webp", ".nojekyll"):
                check(f in names, f"zip missing {f}")
            check(not any(n.startswith("gacha/") for n in names), "zip contains gacha/")
        print("zip: present, verified against manifest")
    else:
        print("zip: not present (Release asset) - skipped zip checks")
    # filesystem checks
    check((DIST / ".nojekyll").is_file(), "docs/.nojekyll missing")
    check(not (DIST / "gacha").exists(), "gacha dir exists")
    check(not list(DIST.rglob("*.wav")), "WAV left")
    check(not list((DIST / "img").rglob("*.png")), "img PNG left")
    check(not list((DIST / "assets/spine").rglob("*.png")), "spine PNG left")
    check(len(list((DIST / "assets/voice").glob("*.m4a"))) == 513, "voice m4a count != 513")
    check(len(list((DIST / "assets/spine").rglob("*.webp"))) == 152, "spine webp count != 152")
    check(len(list((DIST / "img").rglob("*.webp"))) == 1228, "img webp count != 1228")
    check(len(list((DIST / "media/ultimate").glob("*.mp4"))) == 23, "ultimate mp4 count != 23")
    check(len(list((DIST / "img" / "hero").glob("*.webp"))) == 12, "hero gallery count != 12")
    check(not (DIST / "img/brand/qq_group.webp").exists() and not (DIST / "img/brand/qq_group-800.webp").exists(), "QQ QR assets remain")
    hero_js = (DIST / "birthday_hero.js").read_text(encoding="utf-8")
    check("img/hero/" in hero_js and "is-gallery" in hero_js, "hero gallery JS missing")
    check("qq_group" not in hero_js and "is-community" not in hero_js, "old QQ hero code remains")
    # search index: gacha gone
    si = json.loads(re.search(r"window\.SEARCH_INDEX\s*=\s*(\[.*\])\s*;?", (DIST / "data/searchindex.js").read_text(encoding="utf-8"), re.S).group(1))
    check(len(si) == 995, f"search index {len(si)} != 995")
    check(not any("gacha" in json.dumps(x, ensure_ascii=False).lower() or "抽卡" in json.dumps(x, ensure_ascii=False) for x in si), "search still has gacha")
    # external links / removed features
    urls, badrefs = [], []
    for p in DIST.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in (".html", ".js", ".css", ".json", ".txt", ".md", ".xml"):
            continue
        s = p.read_text(encoding="utf-8", errors="ignore")
        for u in re.findall(r"https?://[^\s\"'<>)]+", s):
            urls.append((str(p.relative_to(DIST)), u))
            if u != "http://www.w3.org/2000/svg":
                badrefs.append(("external", str(p.relative_to(DIST)), u))
        if p.suffix.lower() in (".html", ".js", ".css"):
            for pat in ("gacha", "抽卡", "许愿模拟器", "app-download", "APP_DOWNLOAD", "mobileSummary", "qq_group", "444215288", "官方QQ", "QQ群", "is-community"):
                if pat in s:
                    badrefs.append(("ref", str(p.relative_to(DIST)), pat))
    check(len(urls) == 1, f"unexpected http(s) URL count {len(urls)}: {urls[:3]}")
    check(not badrefs, f"residual refs: {badrefs[:5]}")
    print(json.dumps({"docsMB": round(dbytes / 1e6, 2), "zipMB": round(m["zip"]["bytes"] / 1e6, 2), "zipSha256": m["zip"]["sha256"], "files": m["dist"]["files"], "search": len(si), "httpUrls": urls, "badrefs": badrefs}, ensure_ascii=False))
if problems:
    print("FAIL", len(problems))
    for x in problems:
        print(" -", x)
    sys.exit(1)
print("LITE_VERIFY_OK")
