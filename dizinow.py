import cloudscraper
from bs4 import BeautifulSoup
import json
import time
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- AYARLAR ---
JSON_SOURCE_URL = "https://raw.githubusercontent.com/mehmetey03/metvvd/refs/heads/main/nowtv_data.json"
BASE_URL = "https://www.nowtv.com.tr"
OUTPUT_FILE = "nowtv.m3u"

def make_scraper():
    return cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True})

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
            from urllib.parse import unquote
            u = clean_m3u8(unquote(m))
            if ".m3u8" in u:
                return u
        except Exception:
            pass
    return ""

def get_single_m3u8(url):
    if not url:
        return ""
    scraper = make_scraper()
    try:
        r = scraper.get(url, timeout=15)
        if r.status_code != 200:
            return ""
        u = extract_m3u8(r.text)
        if u:
            return u
        soup = BeautifulSoup(r.text, 'html.parser')
        for s in soup.find_all('script'):
            t = s.string or s.get_text() or ""
            u = extract_m3u8(t)
            if u:
                return u
        for tag in soup.find_all(True):
            for v in tag.attrs.values():
                if isinstance(v, str):
                    u = extract_m3u8(v)
                    if u:
                        return u
        return ""
    except Exception as e:
        print(f"    [m3u8 hata] {url} -> {e}")
        return ""
    finally:
        try:
            scraper.close()
        except Exception:
            pass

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
    print("🚀 Bot Başlatıldı. M3U taraması yapılıyor...")
    scraper = make_scraper()
    try:
        source_resp = scraper.get(JSON_SOURCE_URL, timeout=15)
        target_series = json.loads(source_resp.text)
    except Exception as e:
        print(f"❌ Kaynak JSON hatası: {e}")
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
        print(f"🔍 {title} analiz ediliyor...", flush=True)

        try:
            response = scraper.get(bolumler_url, timeout=15)
            if response.status_code != 200:
                print(f"  ⚠️ HTTP {response.status_code}")
                continue

            b_soup = BeautifulSoup(response.text, 'html.parser')
            select_box = b_soup.find('select', id='video-finder-changer')
            eps = []

            if select_box:
                options = select_box.find_all('option', {'data-target': True})
                print(f"  ({len(options)} Bölüm - Paralel taranıyor)")
                jobs = []
                for opt in options:
                    t = opt.get_text(strip=True)
                    tg = opt.get('data-target', '')
                    low = (t + " " + tg).lower()
                    if any(x in low for x in ["/ozet", "ozet", "tanitim", "tanıtım", "fragman", "sahne", "foto-galeri"]):
                        continue
                    jobs.append({"ad": t, "target": tg})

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
                u = extract_m3u8(response.text)
                if u:
                    eps = [{"ad": title + " - 1. Bölüm", "link": u}]

            group = title.strip().upper()
            for ep in eps:
                ad = ep["ad"].strip().upper()
                # Grup adı tekrar ediyorsa temizle: "YERALTI - 12. BÖLÜM" -> "YERALTI - 12. BÖLÜM" zaten kalsın
                name = ad if ad.startswith(group) else f"{group} - {ad}"
                # tvg-id: boşlukları kaldır
                tvg_id = re.sub(r'[^A-Z0-9]', '', name)
                lines.append(f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{name}" tvg-logo="{poster}" group-title="{group}",{name}')
                lines.append(ep["link"])
                total += 1

        except Exception as e:
            print(f"⚠️ Hata: {e}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"💾 {OUTPUT_FILE} oluşturuldu: {total} bölüm")

if __name__ == "__main__":
    run_scraper()
