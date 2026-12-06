#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MUGE ANLI - PLAYLIST -> M3U - YAML'SIZ
Playlist ID'ler py icinde, yaml dosyasi yok
mugeanli_test.m3u -> kontrol -> mugeanli.m3u
"""

import re
import shutil
import subprocess
import json

TEST_FILE = "mugeanli_test.m3u"
HEDEF_DOSYA = "mugeanli.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
GRUP = "MUGE ANLI ILE TATLI SERT"

# ad, playlist_id - alt alta, yeni sezon eklemek icin buraya satir ekle
KAYNAKLAR = [
    ("MUGE ANLI ILE TATLI SERT - BOLUMER", "PLFkkEhr_4KKROz00sIRknckHWiUjK7pL0"),
    ("MUGE ANLI ILE TATLI SERT - 2017-2018", "PLFkkEhr_4KKR2HOU7FL-uJ4sR4wl-kGht"),
    ("MUGE ANLI ILE TATLI SERT - 2019-2020", "PLFkkEhr_4KKT-cgPCqj4KM_lRjknTTvJU"),
    ("MUGE ANLI ILE TATLI SERT - 2021-2022", "PLFkkEhr_4KKQVEsiFvoZ8F4oexKehphg7"),
    ("MUGE ANLI ILE TATLI SERT - 2023-2024", "PLFkkEhr_4KKSVoSF3dRCQBzvGFUPJOeDx"),
]

def playlist_videolarini_al(playlist_id):
    url = f"https://www.youtube.com/playlist?list={playlist_id}"
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        "--no-warnings",
        url
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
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
    baslik = baslik.replace(",", " ").replace("\n", " ").replace("\r", " ")
    baslik = re.sub(r"\s+", " ", baslik).strip()
    if len(baslik) > 120:
        baslik = baslik[:120].strip()
    return baslik

def main():
    satirlar = []
    satirlar.append('#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"')
    satirlar.append("")

    gorulen_id = set()
    toplam = 0

    for ad, pid in KAYNAKLAR:
        print(f"[OKUNUYOR] {ad} -> {pid}")
        videolar = playlist_videolarini_al(pid)
        print(f"[BILGI] {len(videolar)} video bulundu: {ad}")

        for vid, baslik in videolar:
            if vid in gorulen_id:
                continue
            gorulen_id.add(vid)
            temiz = isim_temizle(baslik)
            url = f"{WORKER_BASE}{vid}"
            satirlar.append(f'#EXTINF:-1 tvg-id="" tvg-logo="" group-title="{GRUP}",{temiz}')
            satirlar.append(url)
            toplam += 1

    with open(TEST_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")

    print(f"[BILGI] TEST yazildi: {TEST_FILE} - {toplam} bolum")
    shutil.copyfile(TEST_FILE, HEDEF_DOSYA)
    print(f"[TAMAM] {HEDEF_DOSYA} olusturuldu - {toplam} bolum")

if __name__ == "__main__":
    main()
