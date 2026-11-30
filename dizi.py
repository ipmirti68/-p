import re
import os
import sys
import subprocess
import json
import html
import unicodedata
import requests
from urllib.parse import quote, urljoin

BASE_URL = "https://tvdiziler.tv"
OUT_DIR = "dizi"
MAX_EP = int(os.environ.get("MAX_EP", "0"))  # test için: MAX_EP=3 yaparsan sadece 3 bölüm dener

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Referer": BASE_URL + "/",
}
session = requests.Session()
session.headers.update(HEADERS)

def tr_to_en(s):
    if not s: return ""
    s = str(s)
    mp = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")
    s = s.translate(mp)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s

def safe_filename(title):
    t = tr_to_en(title)
    t = re.sub(r"[^A-Za-z0-9 ]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t or "Dizi"

def clean_text(s):
    if not s: return ""
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()

def get(url, timeout=20):
    r = session.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text

# --- yt-dlp ile link çıkar ---
def extract_with_ytdlp(page_url):
    try:
        # Önce sayfadaki iframe / embed linkini bul, yt-dlp'ye onu ver
        page = get(page_url)
        candidates = []
        for m in re.finditer(r"""<iframe[^>]+src=["']([^"']+)["']""", page, re.I):
            src = html.unescape(m.group(1))
            if src.startswith("//"): src = "https:" + src
            elif src.startswith("/"): src = urljoin(BASE_URL, src)
            if src.startswith("http") and "google" not in src.lower():
                candidates.append(src)
        # iframe yoksa sayfanın kendisini dene
        if not candidates:
            candidates = [page_url]
        else:
            candidates.append(page_url)

        for url in candidates:
            try:
                out = subprocess.run(
                    ["yt-dlp", "--no-warnings", "-j", "--no-playlist", url],
                    capture_output=True, text=True, timeout=30
                )
                if out.stdout.strip():
                    d = json.loads(out.stdout.strip().splitlines()[0])
                    # En iyi format
                    if d.get("url"):
                        return d["url"]
                    for f in d.get("formats") or []:
                        if f.get("url") and (".m3u8" in f["url"] or ".mp4" in f["url"]):
                            return f["url"]
            except Exception:
                continue
    except Exception as e:
        print(f"  yt-dlp hata: {e}")
    return None

def search_series(query):
    try:
        r = session.post(BASE_URL + "/search?qr=" + quote(query),
            headers={**HEADERS, "X-Requested-With": "XMLHttpRequest", "Accept": "application/json, text/javascript, */*; q=0.01"},
            timeout=15)
        j = r.json()
        data = j.get("data", "") if isinstance(j, dict) else ""
    except Exception:
        data = ""
    items = []
    for m in re.finditer(r"""<a[^>]+href=["'](?:https://tvdiziler\.tv/)?(dizi/[^"']+)["'][^>]*>([\s\S]*?)</a>""", data, re.I):
        slug, inner = m.group(1), m.group(2)
        tm = re.search(r"<h[23][^>]*>([\s\S]*?)</h[23]>", inner, re.I)
        title = clean_text(tm.group(1)) if tm else ""
        im = re.search(r"""(?:data-src|src)=["']([^"']+)["']""", inner, re.I)
        poster = im.group(1) if im else ""
        if slug and title:
            items.append({"slug": slug, "title": title, "poster": poster})
    return items

def get_episodes(show_slug):
    page = get(BASE_URL + "/" + show_slug.lstrip("/"))
    title_m = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", page, re.I) or re.search(r"<title>([^<]+)</title>", page, re.I)
    show_title = clean_text(title_m.group(1)) if title_m else show_slug
    show_title = re.sub(r"\s*\(?\d{4}\)?\s*$", "", show_title).strip()
    og = re.search(r"""property=["']og:image["'][^>]+content=["']([^"']+)["']""", page, re.I)
    poster = og.group(1) if og else ""
    episodes = []
    seen = set()
    pat = re.compile(r"""<a data-navigo class="truncate" href="([^"]+)">Bölüm <data[^>]*>([^<]+)</data></a>\s*<h6[^>]*>\s*<a[^>]*itemprop="name">([^<]+)</a>""", re.I)
    for m in pat.finditer(page):
        href, ep_no, ep_title = m.group(1), m.group(2), clean_text(m.group(3))
        if href in seen: continue
        seen.add(href)
        ep_num = int(ep_no) if ep_no.isdigit() else 0
        sm = re.search(r"(\d+)\s*\.?\s*sezon\s*(\d+)\s*\.?\s*bölüm", ep_title, re.I)
        if sm: season, episode = int(sm.group(1)), int(sm.group(2))
        else: season, episode = 1, ep_num
        episodes.append({"href": href, "season": season, "episode": episode, "title": ep_title})
    episodes.sort(key=lambda x: (x["season"], x["episode"]))
    return show_title, poster, episodes

def write_m3u(show_title, poster, eps):
    folder = safe_filename(show_title)
    first = folder[0].upper() if folder else "D"
    if not first.isalpha(): first = "#"
    d = os.path.join(OUT_DIR, first)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, folder + ".m3u")
    group = f"🟪◆ DIZI - {show_title.upper()}"
    lines = ["#EXTM3U"]
    for ep in eps:
        name = f"S{ep['season']:02d}E{ep['episode']:02d}"
        lines.append(f'#EXTINF:-1 tvg-id="" tvg-logo="{poster}" group-title="{group}",{name}')
        lines.append(ep["url"])
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path

def run_one(query):
    results = search_series(query)
    if not results:
        print(f"[YOK] {query}"); return
    item = results[0]
    print(f"[BULUNDU] {item['title']} -> {item['slug']}")
    show_title, poster, episodes = get_episodes(item["slug"])
    print(f"[BOLUM] {len(episodes)} bölüm bulundu")
    if MAX_EP > 0:
        episodes = episodes[:MAX_EP]
        print(f"[TEST] Sadece ilk {MAX_EP} bölüm deneniyor")
    done = []
    for ep in episodes:
        ep_url = urljoin(BASE_URL + "/", ep["href"].lstrip("/"))
        url = extract_with_ytdlp(ep_url)
        if url:
            done.append({"season": ep["season"], "episode": ep["episode"], "url": url})
            print(f"  + S{ep['season']:02d}E{ep['episode']:02d} -> {url[:90]}")
        else:
            print(f"  - S{ep['season']:02d}E{ep['episode']:02d} link yok")
    if done:
        path = write_m3u(show_title, poster, done)
        print(f"[YAZILDI] {path} ({len(done)} bölüm)")
    else:
        print("[BOS] Hiç link bulunamadı")

def load_queries():
    if len(sys.argv) > 1:
        return [a.strip() for a in sys.argv[1:] if a.strip()]
    env = os.environ.get("DIZILER", "").strip()
    if env:
        return [a.strip() for a in env.replace("\n", ",").split(",") if a.strip()]
    for fname in ["diziler.txt", "dizi_listesi.txt", "DIZILER.txt"]:
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                qs = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            if qs: return qs
    return []

if __name__ == "__main__":
    queries = load_queries()
    if not queries:
        print("Kullanım: python dizi.py \"Uzak Sehir\""); sys.exit(0)
    for q in queries:
        run_one(q)first)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, folder + ".m3u")
    group = f"🟪◆ DIZI - {show_title.upper()}"
    lines = ["#EXTM3U"]
    for ep in episodes_with_url:
        s, e = ep["season"], ep["episode"]
        name = f"S{s:02d}E{e:02d}"
        lines.append(f'#EXTINF:-1 tvg-id="" tvg-logo="{poster}" group-title="{group}",{name}')
        lines.append(ep["url"])
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path

def run_one(query):
    results = search_series(query)
    if not results:
        print(f"[YOK] {query}")
        return
    item = results[0]
    print(f"[BULUNDU] {item['title']} -> {item['slug']}")
    show_title, poster, episodes = get_episodes(item["slug"])
    print(f"[BOLUM] {len(episodes)} bölüm bulundu")
    done = []
    for ep in episodes:
        try:
            ep_url = BASE_URL + "/" + ep["href"].lstrip("/")
            if not ep_url.startswith(BASE_URL + "/dizi/") and not ep_url.startswith(BASE_URL + "/"):
                ep_url = urljoin(BASE_URL + "/", ep["href"])
            page = get(ep_url)
            url = extract_stream_from_episode_page(page, ep_url)
            if url:
                done.append({"season": ep["season"], "episode": ep["episode"], "url": url})
                print(f"  + S{ep['season']:02d}E{ep['episode']:02d} -> {url[:90]}")
            else:
                print(f"  - S{ep['season']:02d}E{ep['episode']:02d} link yok")
        except Exception as ex:
            print(f"  ! S{ep['season']:02d}E{ep['episode']:02d} hata: {ex}")
    if done:
        path = write_m3u(show_title, poster, done)
        print(f"[YAZILDI] {path} ({len(done)} bölüm)")
    else:
        print("[BOS] Hiç link bulunamadı")

def load_queries():
    if len(sys.argv) > 1:
        return [a.strip() for a in sys.argv[1:] if a.strip()]
    env = os.environ.get("DIZILER", "").strip()
    if env:
        return [a.strip() for a in env.replace("\n", ",").split(",") if a.strip()]
    for fname in ["diziler.txt", "dizi_listesi.txt"]:
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                qs = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            if qs:
                return qs
    return []

if __name__ == "__main__":
    queries = load_queries()
    if not queries:
        print("Kullanım: python dizi.py \"Uzak Sehir\"")
        sys.exit(0)
    for q in queries:
        run_one(q)
