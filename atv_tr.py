#!/usr/bin/env python3
import requests
import urllib.parse
import re
from pathlib import Path

OUT = Path("streams/ulusal/atv.m3u8")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.atv.com.tr/canli-yayin",
    "Origin": "https://www.atv.com.tr",
    "Accept": "*/*",
}

BASES = [
    "https://trkvz.daioncdn.net/atv/atv.m3u8?ce=3&app=d1ce2d40-5256-4550-b02e-e73c185a314e",
]

def token_al(base_url):
    enc = urllib.parse.quote(base_url, safe="")
    token_url = f"https://securevideotoken.tmgrup.com.tr/webtv/secure?000000&url={enc}"
    print(f"Token isteniyor...")
    r = requests.get(token_url, headers=headers, timeout=25)
    print(f"Token status: {r.status_code}")
    j = r.json()
    print(f"Token cevabi: {str(j)[:300]}")
    # Buyuk U ile Url geliyor, onu aliyoruz
    url = j.get("Url") or j.get("url") or j.get("URL")
    return url

def relative_linkleri_mutlak_yap(content, base_url):
    # base: https://trkvz.daioncdn.net/atv/atv.m3u8?....
    # kok: https://trkvz.daioncdn.net/atv/
    kok = base_url.split("atv.m3u8")[0]
    lines = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            lines.append(line)
            continue
        # Zaten tam link ise dokunma
        if line.startswith("http"):
            lines.append(line)
        else:
            # atv_1080p.m3u8?.... -> tam link yap
            lines.append(kok + line)
    return "\n".join(lines) + "\n"

for base in BASES:
    print(f"\n--- Deneniyor: {base} ---")
    final_url = token_al(base)
    if not final_url:
        print("❌ Token alinamadi")
        continue

    print(f"✓ Token'li URL: {final_url[:150]}...")
    r2 = requests.get(final_url, headers=headers, timeout=25)
    print(f"m3u8 status: {r2.status_code} - boyut: {len(r2.text)}")

    if "#EXTM3U" in r2.text:
        fixed = relative_linkleri_mutlak_yap(r2.text, final_url)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(fixed, encoding="utf-8")
        print(f"✓ Kaydedildi: {OUT}")
        print("Ilk 5 satir:")
        print("\n".join(fixed.splitlines()[:5]))
        break
    else:
        print(f"❌ Gecersiz icerik: {r2.text[:500]}")
else:
    print("\n❌ Calisan m3u8 alinamadi")
    raise SystemExit(1)
