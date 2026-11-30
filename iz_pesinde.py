import json
import re
import subprocess
import os

PLAYLIST = "PLm3-FYEZRvRdkideeb2_juarKcUgUrC_X"
FALLBACK = "https://yt.alenkara.workers.dev/YouTube.php?ID="
OUT = "dizi/I/Iz Pesinde.m3u"

def get_ids():
    url = (
        "https://www.youtube.com/playlist?list="
        + PLAYLIST
    )
    print(f"[PLAYLIST] {url}")
    out = subprocess.run(
        [
            "yt-dlp",
            "--flat-playlist",
            "-J",
            "--extractor-args",
            "youtube:player_client=android,ios",
            url
        ],
        capture_output=True,
        text=True,
        timeout=120
    )
    if not out.stdout.strip():
        print("[HATA] yt-dlp bos dondu")
        print(out.stderr[:1000])
        return []
    data = json.loads(out.stdout)
    items = []
    for e in data.get("entries", []):
        vid = e.get("id") or ""
        title = e.get("title") or ""
        if vid:
            items.append((vid, title))
    return items

def bolum_no(title, index):
    m = re.search(
        r"(\d{1,3})\s*\.?\s*bölüm",
        title,
        re.I
    )
    if m:
        return int(m.group(1))
    m = re.search(
        r"(\d{1,3})\s*\.?\s*bolum",
        title,
        re.I
    )
    if m:
        return int(m.group(1))
    return index + 1

def googlevideo_url(vid):
    url = f"https://www.youtube.com/watch?v={vid}"
    out = subprocess.run(
        [
            "yt-dlp",
            "-g",
            "-f",
            "best[ext=mp4]/best",
            "--no-playlist",
            "--extractor-args",
            "youtube:player_client=android,ios",
            url
        ],
        capture_output=True,
        text=True,
        timeout=60
    )
    direct = out.stdout.strip().splitlines()
    if direct and "googlevideo.com" in direct[0]:
        print(f"  [GOOGLEVIDEO] alindi")
        return direct[0].strip()
    print(f"  [GOOGLEVIDEO] alinamadi, yedek kullaniliyor")
    print(f"  hata: {out.stderr[:500]}")
    return f"{FALLBACK}{vid}"

def main():
    items = get_ids()
    print(f"[BULUNDU] {len(items)} bolum")
    if not items:
        return
    lines = ["#EXTM3U"]
    for i, (vid, title) in enumerate(items):
        no = bolum_no(title, i)
        name = f"S01E{no:02d}"
        logo = (
            "https://i.ytimg.com/vi/"
            + vid
            + "/hqdefault.jpg"
        )
        print(f"[ISLENIYOR] {name} {vid}")
        stream = googlevideo_url(vid)
        ext = (
            '#EXTINF:-1 tvg-id="" '
            f'tvg-logo="{logo}" '
            'group-title="NOSTALJI DIZI - IZ PESINDE",'
            + name
        )
        lines.append(ext)
        lines.append(stream)
        print(f"[EKLENDI] {name}")
    os.makedirs("dizi/I", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[YAZILDI] {OUT} - {len(items)} bolum")

if __name__ == "__main__":
    main()
