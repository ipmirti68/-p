import subprocess
import urllib.request
import os
import glob

CHANNEL_ID = "mugeanliatv"
PLAYLIST_URL = f"https://www.youtube.com/@{CHANNEL_ID}/videos"
OUTPUT_DIR = "channels"
ARSIV_SAYISI = 20  # kac bolum arsivde kalsin

os.makedirs(OUTPUT_DIR, exist_ok=True)
COOKIES = "cookies.txt" if os.path.exists("cookies.txt") else None

def get_arsiv_list():
    print("Arsiv listesi aliniyor...")
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--playlist-end", str(ARSIV_SAYISI),
        "--print", "%(id)s|%(title)s",
        "--no-playlist",
        PLAYLIST_URL
    ]
    if COOKIES:
        cmd[1:1] = ["--cookies", COOKIES]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"Arsiv hatasi: {result.stderr.strip()[-400:]}")
        return []

    liste = []
    for line in result.stdout.strip().splitlines():
        if "|" not in line:
            continue
        vid, title = line.split("|", 1)
        liste.append({"id": vid.strip(), "title": title.strip()})
    return liste

def fetch_video(video, index):
    vid = video["id"]
    # basliktan temiz isim
    isim = video["title"].upper().replace("MÜGE ANLI İLE TATLI SERT", "").strip()
    if not isim:
        isim = f"MUGE ANLI BOLUM {index}"
    dosya_id = f"muge_anli_arsiv_{index:02d}"
    print(f"[{index}] {isim} -> {vid}")

    cmd = [
        "yt-dlp", "-g",
        "--extractor-args", "youtube:player_client=web_embedded,android",
        "-f", "95/94/93/best[height<=720][vcodec^=avc1]/best",
        "--no-playlist",
        f"https://www.youtube.com/watch?v={vid}"
    ]
    if COOKIES:
        cmd[1:1] = ["--cookies", COOKIES]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            print(f"  Atlandi, acilmiyor.")
            return None

        urls = result.stdout.strip().splitlines()
        if not urls:
            return None

        req = urllib.request.Request(urls[0], headers={"User-Agent": "Mozilla/5.0"})
        manifest = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")

        cleaned = []
        for line in manifest.splitlines():
            if not line.strip():
                continue
            if line.startswith("#EXT-X-CUEPOINT"):
                continue
            if line.startswith("#EXT-X-DATERANGE"):
                continue
            if line.startswith("#EXT-X-DISCONTINUITY"):
                continue
            cleaned.append(line)

        if len(cleaned) < 5:
            return None

        path = os.path.join(OUTPUT_DIR, f"{dosya_id}.m3u8")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(cleaned) + "\n")
        return {"name": isim, "file": f"channels/{dosya_id}.m3u8"}
    except Exception as e:
        print(f"  Hata: {e}")
        return None

def clean_old_arsiv():
    for path in glob.glob(os.path.join(OUTPUT_DIR, "muge_anli_arsiv_*.m3u8")):
        os.remove(path)
    print("Eski arsiv temizlendi.")

if __name__ == "__main__":
    clean_old_arsiv()
    arsiv = get_arsiv_list()

    master = ["#EXTM3U"]
    for i, video in enumerate(arsiv, start=1):
        out = fetch_video(video, i)
        if out:
            master.append(f'#EXTINF:-1 tvg-name="{out["name"]}" group-title="MUGE ANLI ARSIV",{out["name"]}')
            master.append(out["file"])

    with open("youtube.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(master) + "\n")
    print("Arsiv tamam!")
