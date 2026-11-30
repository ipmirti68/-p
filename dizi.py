import re
import os
import sys
import html
import json
import base64
import unicodedata
import requests
from urllib.parse import quote, urljoin

BASE_URL = "https://tvdiziler.tv"
OUT_DIR = "dizi"
DEBUG = os.environ.get("DEBUG", "") == "1"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Referer": BASE_URL + "/",
}

YT_KEY = "AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8"

session = requests.Session()
session.headers.update(HEADERS)

def tr_to_en(s):
    if not s:
        return ""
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
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()

def get(url, timeout=20, referer=None):
    h = dict(HEADERS)
    if referer:
        h["Referer"] = referer
    r = session.get(url, headers=h, timeout=timeout)
    r.raise_for_status()
    return r.text

# ---------------- YouTube ----------------

def youtube_stream(yt_id):
    try:
        r = session.post(
            "https://www.youtube.com/youtubei/v1/player?key=" + YT_KEY,
            headers={"Content-Type": "application/json", "User-Agent": "com.google.android.youtube/20.10.38 (Linux; U; Android 11) gzip"},
            json={"context": {"client": {"clientName": "ANDROID", "clientVersion": "20.10.38"}}, "videoId": yt_id},
            timeout=10,
        )
        d = r.json()
        sd = d.get("streamingData") or {}
        if sd.get("hlsManifestUrl"):
            return sd["hlsManifestUrl"]
        for f in sd.get("formats") or []:
            if f.get("url") and "mp4" in (f.get("mimeType") or ""):
                return f["url"]
    except Exception:
        pass
    return None

# ---------------- Link çıkarma - GÜÇLÜ ----------------

def unescape_js(s):
    if not s:
        return ""
    s = html.unescape(s)
    # \u0026 -> &, \/ -> /, \x.. vs
    try:
        s = s.encode("utf-8").decode("unicode_escape")
    except Exception:
        pass
    s = s.replace("\\/", "/").replace("\\u0026", "&").replace("\\&", "&")
    return s

def find_media_urls(page_html):
    urls = []
    if not page_html:
        return urls
    text = unescape_js(page_html)

    # 1. Düz m3u8 / mp4
    for m in re.finditer(r"""https?://[^\s"'\\<>]+\.(?:m3u8|mp4)(?:\?[^\s"'\\<>]*)?""", text, re.I):
        urls.append(m.group(0))

    # 2. file: "...", source: "...", src: "..."
    for m in re.finditer(r"""(?:file|source|src|url|videoUrl|streamUrl)\s*[:=]\s*["'](https?://[^"']+)["']""", text, re.I):
        u = m.group(1)
        if any(x in u.lower() for x in [".m3u8", ".mp4", "video", "stream", "cdn", "embed", "player"]):
            urls.append(u)

    # 3. data-xxx="https://..."
    for m in re.finditer(r"""data-[a-z-]+\s*=\s*["'](https?://[^"']+)["']""", text, re.I):
        u = m.group(1)
        if any(x in u.lower() for x in [".m3u8", ".mp4", "embed", "player", "video"]):
            urls.append(u)

    # 4. Base64 içinde gizli m3u8/mp4
    for m in re.finditer(r"""["']([A-Za-z0-9+/=]{40,})["']""", text):
        try:
            dec = base64.b64decode(m.group(1)).decode("utf-8", errors="ignore")
            if "http" in dec and (".m3u8" in dec or ".mp4" in dec):
                for u in re.findall(r"""https?://[^\s"'\\<>]+\.(?:m3u8|mp4)(?:\?[^\s"'\\<>]*)?""", dec):
                    urls.append(u)
        except Exception:
            pass

    # Temizle + tekrarı at
    out = []
    seen = set()
    for u in urls:
        u = html.unescape(u).strip().rstrip(",;")
        if u and u not in seen and u.startswith("http"):
            seen.add(u)
            out.append(u)
    return out

def extract_stream_from_episode_page(page_html, page_url, depth=0):
    if depth > 2:
        return None
    if DEBUG:
        print(f"  [DEBUG] sayfa boyutu: {len(page_html)} | url: {page_url}")
        # İlk 1500 karakteri loga bas, player nerede görelim
        snippet = re.sub(r"\s+", " ", page_html[:2000])
        print(f"  [DEBUG] snippet: {snippet[:1500]}")

    # A. Sayfada direkt medya var mı?
    urls = find_media_urls(page_html)
    for u in urls:
        if ".m3u8" in u or ".mp4" in u:
            return u

    # B. YouTube ID
    m = re.search(r"""(?:youtube\.com/(?:embed|watch\?v=)|youtu\.be/|youtube-nocookie\.com/embed/)([A-Za-z0-9_-]{11})""", page_html)
    if not m:
        m = re.search(r""""videoId"\s*:\s*"([A-Za-z0-9_-]{11})""", page_html)
    if m:
        yt = youtube_stream(m.group(1))
        if yt:
            return yt

    # C. Bütün iframe'leri dene
    iframes = re.findall(r"""<iframe[^>]+src=["']([^"']+)["']""", page_html, re.I)
    if DEBUG and iframes:
        print(f"  [DEBUG] iframe sayısı: {len(iframes)} -> {iframes}")
    for src in iframes:
        src = html.unescape(src)
        if src.startswith("//"):
            src = "https:" + src
        elif src.startswith("/"):
            src = urljoin(BASE_URL, src)
        if not src.startswith("http"):
            continue
        # Reklam / boş iframe'leri atla
        if any(x in src.lower() for x in ["google", "facebook", "twitter.com/widgets", "ads"]):
            continue
        try:
            inner = get(src, referer=page_url)
            found = extract_stream_from_episode_page(inner, src, depth + 1)
            if found:
                return found
            # iframe sayfası kendisi bir m3u8 ise
            if ".m3u8" in src or ".mp4" in src:
                return src
        except Exception as e:
            if DEBUG:
                print(f"  [DEBUG] iframe hata: {src} -> {e}")
            continue

    # D. Sayfadaki <video><source> + <a> linkleri
    for m in re.finditer(r"""<a[^>]+href=["']([^"']+)["']""", page_html, re.I):
        href = html.unescape(m.group(1))
        if ".m3u8" in href or ".mp4" in href:
            return href if href.startswith("http") else urljoin(page_url, href)

    # E. JS içinde /player, /embed, /api, /video linki var mı?
    for m in re.finditer(r"""["']([^"']*(?:player|embed|api|video|stream)[^"']*)["']""", page_html, re.I):
        cand = html.unescape(m.group(1))
        if cand.startswith("/") and len(cand) > 3:
            try:
                inner = get(urljoin(page_url, cand), referer=page_url)
                found = extract_stream_from_episode_page(inner, urljoin(page_url, cand), depth + 1)
                if found:
                    return found
            except Exception:
                pass

    return None

# ---------------- TvDiziler ----------------

def search_series(query):
    try:
        r = session.post(
            BASE_URL + "/search?qr=" + quote(query),
            headers={**HEADERS, "X-Requested-With": "XMLHttpRequest", "Accept": "application/json, text/javascript, */*; q=0.01"},
            timeout=15,
        )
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
        if href in seen:
            continue
        seen.add(href)
        ep_num = int(ep_no) if ep_no.isdigit() else 0
        sm = re.search(r"(\d+)\s*\.?\s*sezon\s*(\d+)\s*\.?\s*bölüm", ep_title, re.I)
        if sm:
            season, episode = int(sm.group(1)), int(sm.group(2))
        else:
            season, episode = 1, ep_num
        episodes.append({"href": href, "season": season, "episode": episode, "title": ep_title})
    if not episodes:
        for m in re.finditer(r"""<a[^>]+href=["'](?:https://tvdiziler\.tv/)?([A-Za-z0-9_-]*bolum[^"']*)["'][^>]*>([\s\S]*?)</a>""", page, re.I):
            href, inner = m.group(1), clean_text(m.group(2))
            if href in seen:
                continue
            seen.add(href)
            nm = re.search(r"(\d+)", inner)
            ep_num = int(nm.group(1)) if nm else 0
            episodes.append({"href": href, "season": 1, "episode": ep_num, "title": inner})
    episodes.sort(key=lambda x: (x["season"], x["episode"]))
    return show_title, poster, episodes

def write_m3u(show_title, poster, episodes_with_url):
    folder = safe_filename(show_title)
    first = folder[0].upper() if folder else "D"
    if not first.isalpha():
        first = "#"
    d = os.path.join(OUT_DIR, first)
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
