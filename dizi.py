import re
import os
import sys
import html
import json
import subprocess
import unicodedata
import requests

KAYNAK = "https://raw.githubusercontent.com/kimbumuratyavuz/capcanli/refs/heads/main/dizi.m3u"
DDIZI = "https://www.ddizi.im"
OUT_DIR = "dizi"

HEADERS = {"User-Agent": "Mozilla/5.0"}

def tr_to_en(s):
    if not s:
        return ""
    s = str(s)
    mp = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")
    s = s.translate(mp)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s

def norm(s):
    return re.sub(r"[^a-z0-9]", "", tr_to_en(s).lower())

def safe_filename(title):
    t = re.sub(r"[^A-Za-z0-9 ]+", " ", tr_to_en(title))
    return re.sub(r"\s+", " ", t).strip() or "Dizi"

def load_queries():
    if len(sys.argv) > 1:
        return [a.strip() for a in sys.argv[1:] if a.strip()]
    for fname in ["diziler.txt", "DIZILER.txt"]:
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                qs = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            if qs:
                return qs
    return []

def parse_m3u(text):
    lines = text.splitlines()
    items = []
    i, idx = 0, 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("#EXTINF"):
            group = re.search(r'group-title="([^"]*)"', line)
            logo = re.search(r'tvg-logo="([^"]*)"', line)
            tvg_id = re.search(r'tvg-id="([^"]*)"', line)
            group = group.group(1) if group else ""
            logo = logo.group(1) if logo else ""
            tvg_id = tvg_id.group(1) if tvg_id else ""
            name = line.split(",", 1)[1].strip() if "," in line else ""
            url = ""
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if nxt and not nxt.startswith("#"):
                    url = nxt
                    break
                j += 1
            if url:
                items.append({"idx": idx, "group": group, "logo": logo, "tvg_id": tvg_id, "name": html.unescape(name), "url": url})
                idx += 1
            i = j
        i += 1
    return items

def season_episode(name, group, url):
    text = f"{group} {name} {url}"
    m = re.search(r"[Ss](\d{1,2})\s*[Ee](\d{1,3})", text)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d{1,2})\s*\.?\s*sezon\s*(\d{1,
