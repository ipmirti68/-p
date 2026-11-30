import json
import re
import subprocess

PLAYLIST = "PLm3-FYEZRvRdkideeb2_juarKcUgUrC_X"
BASE = "https://yt.alenkara.workers.dev/YouTube.php?ID="
OUT = "dizi/I/Iz Pesinde.m3u"

def get_ids():
    url = f"https://www.youtube.com/playlist?list={PLAYLIST}"
    print(f"[PLAYLIST] {url}")
    out = subprocess.run(
        ["yt-dlp", "--flat-playlist", "-J", url],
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
    # "İz Peşinde 5. Bölüm" -> 5
    m = re.search(r"(\d{1,3})\s*\.?\s*bölüm", title, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d{1,3})\s*\.?\s*bolum", title, re.I)
    if m:
        return int(m.group(1))
    # Baslikta sayi yoksa siraya gore ver
    return index + 1

def main():
    items = get_ids()
    print(f"[BULUNDU] {len(items)} bolum")
    if not items:
        return
    lines = ["#EXTM3U"]
    for i, (vid, title) in enumerate(items):
        no = bolum_no(title, i)
        # Temiz baslik
        clean = re.sub(r"\s+", " ", title).strip()
        name = f"Iz Pesinde S01E{no:02d} - {clean}"
        # Grup: NOSTALJI, cunku 1990 dizisi
        ext = (
            f'#EXTINF:-1 tvg-id="" tvg-logo="" '
            f'group-title="NOSTALJI DIZI - IZ PESINDE",{name}'
        )
        lines.append(ext)
        lines.append(f"{BASE}{vid}")
        print(f"[EKLENDI] S01E{no:02d} {vid} {clean[:60]}")
    import os
    os.makedirs("dizi/I", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[YAZILDI] {OUT} - {len(items)} bolum")

if __name__ == "__main__":
    main()
