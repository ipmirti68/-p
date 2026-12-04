#!/usr/bin/env python3
import re
import requests
from pathlib import Path

URL = "https://www.atv.com.tr/canli-yayin"
OUT = Path("streams/ulusal/atv.m3u8")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.atv.com.tr/canli-yayin",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

print(f"ATV sayfasi aciliyor: {URL}")
r = requests.get(URL, headers=headers, timeout=25)
print(f"Status: {r.status_code} - Boyut: {len(r.text)}")

# Sayfa icinde m3u8 ara
patterns = [
    r'https?://[^\s"\'\\]+\.m3u8[^\s"\'\\]*',
    r'https?://[^\s"\'\\]+atv[^\s"\'\\]*\.m3u8[^\s"\'\\]*',
]

found = None
for pat in patterns:
    m = re.findall(pat, r.text)
    if m:
        # En uzun / token'li olani sec
        m = sorted(set(m), key=len, reverse=True)
        print(f"Bulunan adaylar: {m[:3]}")
        found = m[0]
        break

if not found:
    print("❌ m3u8 bulunamadi, sayfa yapisi degismis olabilir")
    # Debug icin ilk 2000 karakteri yaz
    print(r.text[:2000])
    raise SystemExit(1)

print(f"✓ m3u8 bulundu: {found[:120]}...")

# m3u8 icerigini cek
r2 = requests.get(found, headers=headers, timeout=25)
if "#EXTM3U" not in r2.text and "#EXT-X-STREAM-INF" not in r2.text:
    print("❌ m3u8 icerigi gecersiz, ilk 500 karakter:")
    print(r2.text[:500])
    raise SystemExit(1)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(r2.text, encoding="utf-8")
print(f"✓ Kaydedildi: {OUT}")
