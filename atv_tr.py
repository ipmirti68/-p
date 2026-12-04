#!/usr/bin/env python3
import requests
import urllib.parse
from pathlib import Path

OUT = Path("streams/ulusal/【entity-atv¦canonical_name=ATV】.m3u8")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.atv.com.tr/canli-yayin",
    "Origin": "https://www.atv.com.tr",
    "Accept": "*/*",
}

# ATV'nin ham adresleri - token'suz calismaz, token sunucusundan alacagiz
BASES = [
    "https://trkvz.daioncdn.net/atv/atv.m3u8?ce=3&app=d1ce2d40-5256-4550-b02e-e73c185a314e",
    "https://trkvz.daioncdn.net/atv/atv_720p.m3u8?ce=3&app=d1ce2d40-5256-4550-b02e-e73c185a314e",
    "https://trkvz.daioncdn.net/atv/atv_480p.m3u8?ce=3&app=d1ce2d40-5256-4550-b02e-e73c185a314e",
]

def token_al(base_url):
    enc = urllib.parse.quote(base_url, safe="")
    token_url = f"https://securevideotoken.tmgrup.com.tr/webtv/secure?000000&url={enc}"
    print(f"Token isteniyor: {token_url[:100]}...")
    r = requests.get(token_url, headers=headers, timeout=25)
    print(f"Token status: {r.status_code}")
    try:
        j = r.json()
        print(f"Token cevabi: {str(j)[:500]}")
    except:
        print(f"Token cevabi JSON degil: {r.text[:500]}")
        return None

    # JSON icinde url / Url / streamUrl olabilir
    if isinstance(j, dict):
        for k in ["url", "Url", "URL", "streamUrl", "stream_url", "data"]:
            if k in j and isinstance(j[k], str) and ".m3u8" in j[k]:
                return j[k]
        # ic ice dict varsa
        for v in j.values():
            if isinstance(v, dict):
                for k2 in ["url", "Url", "URL"]:
                    if k2 in v and ".m3u8" in str(v[k2]):
                        return v[k2]
            if isinstance(v, str) and ".m3u8" in v:
                return v
    if isinstance(j, str) and ".m3u8" in j:
        return j
    return None

for base in BASES:
    print(f"\n--- Deneniyor: {base} ---")
    final_url = token_al(base)
    if not final_url:
        print("❌ Bu base'den token alinamadi, sonrakine geciliyor")
        continue

    print(f"✓ Token'li URL: {final_url[:150]}...")

    # Token'li URL'nin icerigini cek
    r2 = requests.get(final_url, headers=headers, timeout=25)
    print(f"m3u8 status: {r2.status_code} - boyut: {len(r2.text)}")
    if "#EXTM3U" in r2.text or "#EXT-X-STREAM-INF" in r2.text:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        # m3u8 icine token'li URL'yi degil, icerigi yaziyoruz
        # Ama icerikteki alt parcalar relative ise bozulur, o yuzden icerik yerine
        # dogrudan token'li URL'yi kaydeden bir m3u8 de olur. Biz icerigi yaziyoruz:
        OUT.write_text(r2.text, encoding="utf-8")
        print(f"✓ Kaydedildi: {OUT}")
        print("Ilk 5 satir:")
        print("\n".join(r2.text.splitlines()[:5]))
        break
    else:
        print(f"❌ Gecersiz icerik: {r2.text[:500]}")
else:
    print("\n❌ Hicbir base'den calisan m3u8 alinamadi")
    raise SystemExit(1)
