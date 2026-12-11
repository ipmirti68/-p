import json
import re
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import unquote

# --- AYARLAR ---
JSON_SOURCE_URL = "https://raw.githubusercontent.com/mehmetey03/metvvd/refs/heads/main/nowtv_data.json"
BASE_URL = "https://www.nowtv.com.tr"
OUTPUT_FILE = "dizinow.m3u"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": "https://www.nowtv.com.tr/",
}

def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        charset = r.headers.get_content_charset() or "utf-8"
        return r.read().decode(charset, errors="ignore")

def clean_m3u8(u):
    if not u:
        return ""
    u = u.replace('\\/', '/').replace('&amp;', '&').strip()
    u = u.replace('\\u0026', '&').replace('\\u003d', '=')
    return u

def extract_m3u8(text):
    if not text:
        return ""
    for pat in [
        r'https?://[^\s"\'\\,<>]+\.m3u8[^\s"\'\\,<>]*',
        r'https?://[^\s"\'\\,<>]*(?:playlist|media)[^\s"\'\\,<>]*\.m3u8[^\s"\'\\,<>]*',
    ]:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            u = clean_m3u8(m.group(0))
            if ".m3u8" in u:
                return u
    for m in re.findall(r'https?%3A%2F%2F[^"\'\\s]+?\.m3u8[^"\'\\s]*', text, re.IGNORECASE):
        try:
            u = clean_m3u8(unquote(m))
            if ".m3u8" in u:
                return u
        except Exception:
            pass
    return ""

def parse_options(html_text):
    """bs4 yok, regex ile <select id=video-finder-changer> içini çöz."""
    m = re.search(r'<select[^>]*id=["\']video-finder-changer["\'][^>]*>(.*?)</select>', html_text, re.DOTALL | re.IGNORECASE)
    if not m:
        return []
    inner = m.group(1)
    opts = []
    for om in re.finditer(r'<option[^>]*data-target=["\']([^"\']+)["\'][^>]*>(.*?)</option>', inner, re.DOTALL | re.IGNORECASE):
        target = om.group(1).strip()
        title = re.sub(r'<[^>]+>', '', om.group(2)).strip()
        title = re.sub(r'\s+', ' ', title)
        opts.append({"ad": title, "target": target})
    return opts

def get_single_m3u8(url):
    if not url:
        return ""
    try:
        text = http_get(url, timeout=15)
        return extract_m3u8(text)
    except Exception as e:
        print(f"    [m3u8 hata] {url} -> {e}")
        return ""

def process_option(opt):
    b_title = opt.get('ad', '').strip()
    b_target = opt.get('target', '').strip()
    if not b_target:
        return None
    if not b_target.startswith('http'):
        b_target = BASE_URL + b_target if b_target.startswith('/') else BASE_URL + '/' + b_target
    if ".m3u8" in b_target:
        return {"ad": b_title, "link": clean_m3u8(b_target)}
    m3u8 = get_single_m3u8(b_target)
    if m3u8:
        return {"ad": b_title, "link": m3u8}
    print(f"    [atlandi] {b_title} - m3u8 yok")
    return None

def run_scraper():
    print("===================================")
    print("MIRTI68 - NOW TV")
    print("===================================")
    try:
        target_series = json.loads(http_get(JSON_SOURCE_URL, timeout=15))
    except Exception as e:
        print(f"❌ Kaynak JSON hatasi: {e}")
        return

    lines = ["#EXTM3U"]
    total = 0

    for dizi_key, info in target_series.items():
        title = info.get('isim', 'Dizi')
        dizi_url = info.get('link', '')
        poster = info.get('resim', '')
        if not dizi_url:
            continue

        bolumler_url = dizi_url.split('/izle')[0].rstrip('/') + "/bolumler"
        print(f"[DIZI] {title}", flush=True)

        try:
            html_text = http_get(bolumler_url, timeout=15)
            options = parse_options(html_text)
            eps = []

            if options:
                print(f"  ({len(options)} Bolum - Paralel taraniyor)")
                jobs = []
                for opt in options:
                    low = (opt["ad"] + " " + opt["target"]).lower()
                    if any(x in low for x in ["/ozet", "ozet", "tanitim", "tanıtım", "fragman", "sahne", "foto-galeri"]):
                        continue
                    jobs.append(opt)

                eps_unsorted = [None] * len(jobs)
                with ThreadPoolExecutor(max_workers=5) as executor:
                    futures = {executor.submit(process_option, j): i for i, j in enumerate(jobs)}
                    for future in as_completed(futures):
                        idx = futures[future]
                        try:
                            res = future.result()
                        except Exception as e:
                            print(f"    [thread hata] {e}")
                            res = None
                        eps_unsorted[idx] = res
                        time.sleep(0.05)
                eps = [e for e in eps_unsorted if e]
                print(f"   ✅ {title}: {len(eps)}/{len(jobs)} m3u8 bulundu.")
            else:
                u = extract_m3u8(html_text)
                if u:
                    eps = [{"ad": title + " - 1. Bölüm", "link": u}]

            group = title.strip().upper()
            for ep in eps:
                ad = ep["ad"].strip().upper()
                name = ad if ad.startswith(group) else f"{group} - {ad}"
                tvg_id = re.sub(r'[^A-Z0-9]', '', name)
                lines.append(f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{name}" tvg-logo="{poster}" group-title="{group}",{name}')
                lines.append(ep["link"])
                total += 1

        except Exception as e:
            print(f"⚠️ Hata: {e}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"💾 {OUTPUT_FILE} olusturuldu: {total} bolum")

if __name__ == "__main__":
    run_scraper()
