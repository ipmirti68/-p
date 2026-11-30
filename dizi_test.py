import re
import os
import requests
import html

BASE_URL = "https://tvdiziler.tv"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Referer": BASE_URL + "/",
}
s = requests.Session()
s.headers.update(HEADERS)

def get(url):
    r = s.get(url, headers=HEADERS, timeout=20)
    print(f"STATUS: {r.status_code} | URL: {url} | BOYUT: {len(r.text)}")
    return r.text

# 1. Dizi sayfası
show = get(BASE_URL + "/dizi/uzak-sehir-son-bolum-izle-31")
# Bölüm linklerini tek tek yaz
print("\n--- BULUNAN BOLUM LINKLERI (ilk 10) ---")
for m in re.finditer(r'href="([^"]+)"', show):
    href = m.group(1)
    if "bolum" in href.lower():
        print(href)
        # ilk 10 ile dur
        # sayacı manuel tut
        # break için liste kullan
        pass

# 2. İlk bölüm sayfasını aç - href'i logdan alıp buraya yazacağız
# Şimdilik en yaygın formatı dene
test_urls = [
    BASE_URL + "/uzak-sehir-1-bolum-izle",
    BASE_URL + "/dizi/uzak-sehir-1-bolum-izle",
]

for url in test_urls:
    print(f"\n========== TEST: {url} ==========")
    try:
        page = get(url)
    except Exception as e:
        print(f"HATA: {e}")
        continue

    print("\n--- IFRAME'LER ---")
    for m in re.finditer(r"<iframe[^>]+src=[\"']([^\"']+)[\"']", page, re.I):
        print(html.unescape(m.group(1)))

    print("\n--- SCRIPT SRC'LER ---")
    for m in re.finditer(r'<script[^>]+src=["\']([^"\']+)["\']', page, re.I):
        print(html.unescape(m.group(1)))

    print("\n--- VIDEO / SOURCE ---")
    for m in re.finditer(r"<(?:video|source)[^>]*>", page, re.I):
        print(m.group(0)[:500])

    print("\n--- PLAYER KELIMESI GECEN SATIRLAR ---")
    for line in page.split("\n"):
        low = line.lower()
        if any(k in low for k in ["player", "embed", "iframe", "video", "m3u8", "mp4", "jwplayer", "videojs", "dood", "vidmoly", "stream", "file:"]):
            print(line.strip()[:800])

    print("\n--- SAYFANIN ILK 3000 KARAKTERI ---")
    print(page[:3000])

    # debug.html olarak kaydet, workflow artifact ile indirebilirsin
    with open("debug.html", "w", encoding="utf-8") as f:
        f.write(page)
    print("\n[OK] debug.html yazıldı")
    break
