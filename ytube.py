import os
import re
import shutil
import subprocess
import sys

YAML_DOSYA = "ytube.yml"
KAYNAK_LISTE = "mirti68.m3u"
TEST_DOSYA = "ytube_test.m3u"
WORKER_BASE = "https://yt.alenkara.workers.dev/YouTube.php?ID="

# --- YAML okumadan, satir satir oku ---
def yml_oku(dosya):
    kaynaklar = []
    cur = None
    with open(dosya, "r", encoding="utf-8", errors="ignore") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#"):
                continue
            if satir.startswith("kaynaklar:"):
                continue
            # yeni kayit: - ad: "..."
            if satir.startswith("- ad:"):
                if cur:
                    kaynaklar.append(cur)
                cur = {"ad": "", "grup": "", "logo": "", "kanal_id": "", "yedek_id": ""}
                cur["ad"] = temizle(satir[len("- ad:"):])
                continue
            if cur is None:
                continue
            if satir.startswith("grup:"):
                cur["grup"] = temizle(satir[len("grup:"):])
            elif satir.startswith("logo:"):
                cur["logo"] = temizle(satir[len("logo:"):])
            elif satir.startswith("kanal_id:"):
                cur["kanal_id"] = temizle(satir[len("kanal_id:"):])
            elif satir.startswith("yedek_id:"):
                cur["yedek_id"] = temizle(satir[len("yedek_id:"):])
    if cur:
        kaynaklar.append(cur)
    return kaynaklar

def temizle(v):
    v = v.strip()
    # basindaki ve sonundaki tirnagi at
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        v = v[1:-1]
    return v.strip()

def yt_dlp_id(url):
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

    # UC... sahte ise deneme, direk yedege dus
    if kanal_id and kanal_id.startswith("UC") and "xxx" not in kanal_id.lower():
        vid = yt_dlp_id(f"https://www.youtube.com/channel/{kanal_id}/live")
        if vid:
            print(f"{ad} -> canli bulundu: {vid}")
            return vid
        vid = yt_dlp_id(f"https://www.youtube.com/channel/{kanal_id}/videos")
        if vid:
            print(f"{ad} -> canli yok, son video: {vid}")
            return vid

    print(f"{ad} -> yeni ID bulunamadi, yedek kullaniliyor: {yedek_id}")
    return yedek_id

def m3u_satiri(kaynak, video_id):
    ad = kaynak.get("ad", "").strip()
    grup = kaynak.get("grup", "").strip()
    logo = (kaynak.get("logo") or "").strip()
    url = f"{WORKER_BASE}{video_id}"
    return f'#EXTINF:-1 tvg-id="" tvg-logo="{logo}" group-title="{grup}",{ad}\n{url}'

def test_dosyasini_hazirla():
    if os.path.exists(KAYNAK_LISTE):
        shutil.copyfile(KAYNAK_LISTE, TEST_DOSYA)
        print(f"{KAYNAK_LISTE} -> {TEST_DOSYA} kopyalandi")
    else:
        with open(TEST_DOSYA, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
        print(f"{KAYNAK_LISTE} yok, bos {TEST_DOSYA} olusturuldu")

def dosyayi_guncelle(yeni_satirlar):
    with open(TEST_DOSYA, "r", encoding="utf-8", errors="ignore") as f:
        satirlar = f.read().splitlines()

    yeni_icerik = []
    i = 0
    degisen_adlar = set()

    while i < len(satirlar):
        satir = satirlar[i]
        eslesen = None
        for ns in yeni_satirlar:
            if f'group-title="{ns["grup"]}"' in satir and f',{ns["ad"]}' in satir:
                eslesen = ns
                break

        if eslesen:
            yeni_icerik.append(eslesen["satir"].split("\n")[0])
            if i + 1 < len(satirlar) and satirlar[i + 1].strip().startswith("http"):
                i += 1
            yeni_icerik.append(eslesen["satir"].split("\n")[1])
            degisen_adlar.add(eslesen["ad"])
            i += 1
            continue

        yeni_icerik.append(satir)
        i += 1

    for ns in yeni_satirlar:
        if ns["ad"] not in degisen_adlar:
            if any(f',{ns["ad"]}' in s for s in yeni_icerik):
                continue
            yeni_icerik.append(ns["satir"].split("\n")[0])
            yeni_icerik.append(ns["satir"].split("\n")[1])

    with open(TEST_DOSYA, "w", encoding="utf-8") as f:
        f.write("\n".join(yeni_icerik).strip() + "\n")
    print(f"TEST TAMAM: {TEST_DOSYA} guncellendi, ana listeye dokunulmadi")

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"{YAML_DOSYA} bulunamadi")
        sys.exit(1)

    test_dosyasini_hazirla()
    kaynaklar = yml_oku(YAML_DOSYA)
    print(f"Okunan kaynak: {len(kaynaklar)}")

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

    dosyayi_guncelle(yeni_satirlar)

if __name__ == "__main__":
    main()
