import json
import os
import re
import subprocess
import sys
import urllib.request
import urllib.parse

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

def oembed_al(video_id):
    """YouTube oEmbed: engellenmeyen acik API, kanal + kapak verir."""
    try:
        url = "https://www.youtube.com/oembed?url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}") + "&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode("utf-8"))
            # author_url: https://www.youtube.com/@KanalAdi
            # thumbnail_url: video kapagi, logo bos ise bunu kullanacagiz
            return data
    except Exception as e:
        print(f"  oEmbed hata: {e}")
        return {}

def handle_den_kanal_id_bul(author_url):
    """@handle sayfasindan UC... kanal ID'sini cikarir."""
    if not author_url:
        return ""
    try:
        req = urllib.request.Request(author_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read().decode("utf-8", errors="ignore")
            m = re.search(r'"channelId":"(UC[\w-]{22})"', html)
            if m:
                return m.group(1)
            m = re.search(r'/channel/(UC[\w-]{22})', html)
            if m:
                return m.group(1)
    except Exception as e:
        print(f"  kanal ID bulunamadi: {e}")
    return ""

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
        print(f"  yt-dlp hata: {e}")
    return ""

def guncel_id_bul(kaynak):
    kanal_id = (kaynak.get("kanal_id") or "").strip()
    yedek_id = (kaynak.get("yedek_id") or "").strip()
    ad = kaynak.get("ad", "")

    # 1. Logo bos ise oEmbed'den kapak al
    if not (kaynak.get("logo") or "").strip() and yedek_id:
        print(f"{ad} -> logo icin oEmbed bakiliyor...")
        oe = oembed_al(yedek_id)
        if oe.get("thumbnail_url"):
            kaynak["oto_logo"] = oe["thumbnail_url"]
            print(f"{ad} -> logo bulundu: {oe.get('author_name','')}")
        # 2. Ayni anda kanal ID'sini de oEmbed author_url'den bul
        if (not kanal_id or "xxx" in kanal_id.lower()) and oe.get("author_url"):
            cid = handle_den_kanal_id_bul(oe["author_url"])
            if cid:
                kanal_id = cid
                print(f"{ad} -> kanal bulundu: {cid}")

    # 3. YML'de gercek UC varsa kullan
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
    if not logo and kaynak.get("oto_logo"):
        logo = kaynak.get("oto_logo")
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
