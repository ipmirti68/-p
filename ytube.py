import json
import os
import subprocess
import sys

YAML_DOSYA = "ytube.yml"
TEST_DOSYA = "ytube_test.m3u"
WORKER_BASE = "https://yt.alenkara.workers.dev/YouTube.php?ID="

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

def videodan_kanal_id_bul(video_id):
    """Yedek videodan gercek UC... kanal ID'sini bulur."""
    try:
        r = subprocess.run(
            ["yt-dlp", "--skip-download", "--dump-json", f"https://www.youtube.com/watch?v={video_id}"],
            capture_output=True, text=True, timeout=60
        )
        data = json.loads(r.stdout or "{}")
        cid = data.get("channel_id") or data.get("uploader_id") or ""
        if cid:
            print(f"  kanal bulundu: {cid}")
            return cid
    except Exception as e:
        print(f"  kanal bulunamadi: {e}")
    return ""

def guncel_id_bul(kaynak):
    kanal_id = (kaynak.get("kanal_id") or "").strip()
    yedek_id = (kaynak.get("yedek_id") or "").strip()
    ad = kaynak.get("ad", "")

    # 1. YML'de gercek UC varsa onu kullan
    if kanal_id and kanal_id.startswith("UC") and "xxx" not in kanal_id.lower():
        pass
    # 2. Yoksa yedek videodan kanali bul
    elif yedek_id:
        print(f"{ad} -> yedek videodan kanal araniyor...")
        kanal_id = videodan_kanal_id_bul(yedek_id)
        if kanal_id:
            print(f"{ad} -> kanal: {kanal_id}")

    if kanal_id:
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

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"{YAML_DOSYA} bulunamadi")
        sys.exit(1)

    kaynaklar = yml_oku(YAML_DOSYA)
    print(f"Okunan kaynak: {len(kaynaklar)}")

    with open(TEST_DOSYA, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for k in kaynaklar:
            vid = guncel_id_bul(k)
            if not vid:
                print(f"Atlandi: {k.get('ad')}")
                continue
            f.write(m3u_satiri(k, vid) + "\n")

    print(f"TEST TAMAM: {TEST_DOSYA} sadece ytube kanallariyla yazildi")

if __name__ == "__main__":
    main()
