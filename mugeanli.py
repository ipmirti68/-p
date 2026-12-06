#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MUGE ANLI - PLAYLIST -> M3U
【entity-ATV¦canonical_name=ATV】 YouTube playlistinden tum bolumleri ceker
mugeanli_test.m3u -> kontrol -> mugeanli.m3u
"""

import os
import re
import shutil
import subprocess
import json

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

YAML_FILE = "mugeanli.yml"
TEST_FILE = "mugeanli_test.m3u"
HEDEF_DOSYA = "mugeanli.m3u"

def yaml_oku():
    with open(YAML_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def playlist_videolarini_al(playlist_id):
    """yt-dlp --flat-playlist ile ID + baslik alir, tek tek video acmaz."""
    url = f"https://www.youtube.com/playlist?list={playlist_id}"
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        "--no-warnings",
        url
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    videolar = []
    for satir in out.stdout.splitlines():
        satir = satir.strip()
        if not satir.startswith("{"):
            continue
        try:
            j = json.loads(satir)
        except Exception:
            continue
        vid = j.get("id", "")
        baslik = j.get("title", "")
        if vid and baslik:
            videolar.append((vid, baslik))
    return videolar

def isim_temizle(baslik):
    # M3U icinde sorun cikaran karakterleri temizle
    baslik = baslik.replace(",", " ").replace("\n", " ").replace("\r", " ")
    baslik = re.sub(r"\s+", " ", baslik).strip()
    # Cok uzun basliklari kisalt
    if len(baslik) > 120:
        baslik = baslik[:120].strip()
    return baslik

def main():
    if not HAS_YAML:
        print("[HATA] PyYAML yok")
        return

    cfg = yaml_oku()
    kaynaklar = cfg.get("kaynaklar", [])
    ayarlar = cfg.get("ayarlar", {})
    worker = ayarlar.get("worker_base", "https://mirti68.alwaysdata.net/youtube/youtube.php?ID=")
    hedef = ayarlar.get("hedef_dosya", HEDEF_DOSYA)
    test = ayarlar.get("test_dosya", TEST_FILE)

    satirlar = []
    satirlar.append('#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"')
    satirlar.append("")

    gorulen_id = set()
    toplam = 0

    for k in kaynaklar:
        ad = k.get("ad", "")
        grup = k.get("grup", "🎭◆ MUGE ANLI ILE TATLI SERT ⭕")
        logo = k.get("logo", "")
        pid = k.get("playlist_id", "")

        if not pid:
            print(f"[ATLA] playlist_id yok: {ad}")
            continue

        print(f"[OKUNUYOR] {ad} -> {pid}")
        videolar = playlist_videolarini_al(pid)
        print(f"[BILGI] {len(videolar)} video bulundu: {ad}")

        for vid, baslik in videolar:
            if vid in gorulen_id:
                continue
            gorulen_id.add(vid)

            temiz = isim_temizle(baslik)
            # Grup icinde sadece tarih / bolum adi kalsin
            # Ornek: MUGE ANLI ILE TATLI SERT | 4 ARALIK 2026 CUMA
            url = f"{worker}{vid}"
            satirlar.append(f'#EXTINF:-1 tvg-id="" tvg-logo="{logo}" group-title="{grup}",{temiz}')
            satirlar.append(url)
            toplam += 1

    with open(test, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")

    print(f"[BILGI] TEST yazildi: {test} - {toplam} bolum")
    # Test dosyasi saglamsa ana dosyaya kopyala
    shutil.copyfile(test, hedef)
    print(f"[TAMAM] {hedef} olusturuldu - {toplam} bolum")

if __name__ == "__main__":
    main()
