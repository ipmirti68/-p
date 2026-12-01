import os
import re
import subprocess
import sys
import yaml

YAML_DOSYA = "ytube.yml"
HEDEF_DOSYALAR = ["mirti68.m3u", "mirti.m3u"]
WORKER_BASE = "https://yt.alenkara.workers.dev/YouTube.php?ID="

def yt_dlp_id(url):
    """yt-dlp ile canli / son video ID'sini bulur."""
    try:
        r = subprocess.run(
            ["yt-dlp", "--skip-download", "--get-id", "--playlist-end", "1", url],
            capture_output=True, text=True, timeout=60
        )
        vid = (r.stdout or "").strip().splitlines()
        if vid and vid[0].strip():
            return vid[0].strip()
    except Exception as e:
        print(f"yt-dlp hata {url}: {e}")
    return ""

def guncel_id_bul(kaynak):
    kanal_id = (kaynak.get("kanal_id") or "").strip()
    yedek_id = (kaynak.get("yedek_id") or "").strip()
    ad = kaynak.get("ad", "")

    # 1. Once canli sekmesini dene
    if kanal_id:
        vid = yt_dlp_id(f"https://www.youtube.com/channel/{kanal_id}/live")
        if vid:
            print(f"{ad} -> canli bulundu: {vid}")
            return vid
        # 2. Canli yoksa son videoyu dene
        vid = yt_dlp_id(f"https://www.youtube.com/channel/{kanal_id}/videos")
        if vid:
            print(f"{ad} -> canli yok, son video: {vid}")
            return vid

    # 3. Hicbiri olmadiysa yedek ID ile devam et, liste bos kalmasin
    print(f"{ad} -> yeni ID bulunamadi, yedek kullaniliyor: {yedek_id}")
    return yedek_id

def m3u_satiri(kaynak, video_id):
    ad = kaynak.get("ad", "").strip()
    grup = kaynak.get("grup", "").strip()
    logo = (kaynak.get("logo") or "").strip()
    url = f"{WORKER_BASE}{video_id}"
    # grup, logo, isim hepsi yan yana, tek satirda
    return f'#EXTINF:-1 tvg-id="" tvg-logo="{logo}" group-title="{grup}",{ad}\n{url}'

def dosyayi_guncelle(hedef, yeni_satirlar):
    if not os.path.exists(hedef):
        print(f"{hedef} yok, olusturuluyor")
        with open(hedef, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for s in yeni_satirlar:
                f.write(s + "\n")
        return

    with open(hedef, "r", encoding="utf-8", errors="ignore") as f:
        icerik = f.read()

    satirlar = icerik.splitlines()
    # Mevcut ytube satirlarini bul, URL'sine gore degistir
    # Her kanal kendi grubuyla eslesiyor, baska gruba dokunulmaz
    yeni_icerik = []
    i = 0
    degisen_adlar = set()

    while i < len(satirlar):
        satir = satirlar[i]
        # Bu satir bizim gruplarimizdan birine ait mi?
        eslesen = None
        for ns in yeni_satirlar:
            # ns = {'ad':..., 'grup':..., 'satir':...}
            if f'group-title="{ns["grup"]}"' in satir and f',{ns["ad"]}' in satir:
                eslesen = ns
                break

        if eslesen:
            # Eski EXTINF + URL ikilisini yenisiyle degistir, yerinde kalsin
            yeni_icerik.append(eslesen["satir"].split("\n")[0])
            # Bir sonraki satir URL ise atla, yenisini yaz
            if i + 1 < len(satirlar) and satirlar[i + 1].strip().startswith("http"):
                i += 1
            yeni_icerik.append(eslesen["satir"].split("\n")[1])
            degisen_adlar.add(eslesen["ad"])
            i += 1
            continue

        yeni_icerik.append(satir)
        i += 1

    # Hic olmayanlar en alta eklenir, mevcutlar yerinde kalir
    for ns in yeni_satirlar:
        if ns["ad"] not in degisen_adlar:
            # Ayni ad daha once eklenmis mi kontrol et, tekrar ekleme
            if any(f',{ns["ad"]}' in s for s in yeni_icerik):
                continue
            yeni_icerik.append(ns["satir"].split("\n")[0])
            yeni_icerik.append(ns["satir"].split("\n")[1])

    with open(hedef, "w", encoding="utf-8") as f:
        f.write("\n".join(yeni_icerik).strip() + "\n")
    print(f"{hedef} guncellendi")

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"{YAML_DOSYA} bulunamadi")
        sys.exit(1)

    with open(YAML_DOSYA, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    kaynaklar = data.get("kaynaklar", [])
    yeni_satirlar = []

    for k in kaynaklar:
        vid = guncel_id_bul(k)
        if not vid:
            print(f"Atlandi: {k.get('ad')}")
            continue
        yeni_satirlar.append({
            "ad": k.get("ad", "").strip(),
            "grup": k.get("grup", "").strip(),
            "satir": m3u_satiri(k, vid)
        })

    for hedef in HEDEF_DOSYALAR:
        dosyayi_guncelle(hedef, yeni_satirlar)

if __name__ == "__main__":
    main()
