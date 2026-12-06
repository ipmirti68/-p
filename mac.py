from pathlib import Path
import requests

API_URL = "https://macizle1.com/api/channels"
OUTPUT_FILE = Path("mirti.m3u")

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json, text/plain, */*",
}

VLC_OPTS = [
    "#EXTVLCOPT:http-referrer=https://macizle1.com/",
    "#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
]

# Yeni eklenecek kanallar bu gruba düşer
YENI_GRUP = "MACIZLE"

def fetch_channel_links() -> dict[str, str]:
    response = requests.get(API_URL, headers=HEADERS, timeout=15)
    response.raise_for_status()

    data = response.json()
    channels = data.get("channels", [])

    updates: dict[str, str] = {}
    for ch in channels:
        raw_name = (ch.get("name") or "").strip()
        m3u8_url = (ch.get("m3u8_url") or "").strip()

        if not raw_name or not m3u8_url:
            continue

        target_name = raw_name if raw_name.endswith("-Mİ") else f"{raw_name}-Mİ"
        updates[target_name] = m3u8_url

    return updates

def extract_extinf_channel_name(extinf_line: str) -> str:
    if "," not in extinf_line:
        return ""
    return extinf_line.split(",", 1)[1].strip()

def update_m3u(file_path: Path, updates: dict[str, str]) -> tuple[int, int]:
    # Dosya yoksa boş liste ile başlat, header ekle
    if not file_path.exists():
        file_path.write_text("#EXTM3U\n", encoding="utf-8")

    raw_text = file_path.read_text(encoding="utf-8")
    lines = raw_text.splitlines()
    new_lines: list[str] = []
    updated_count = 0
    found_names: set[str] = set()

    i = 0
    while i < len(lines):
        line = lines[i]

        if line.startswith("#EXTINF:"):
            channel_name = extract_extinf_channel_name(line)
            found_names.add(channel_name)
            new_lines.append(line)

            j = i + 1
            existing_opts: list[str] = []
            while j < len(lines) and lines[j].startswith("#EXTVLCOPT:"):
                existing_opts.append(lines[j])
                j += 1

            old_url = lines[j].strip() if j < len(lines) else ""

            if channel_name in updates:
                new_url = updates[channel_name]
                new_lines.extend(VLC_OPTS)
                new_lines.append(new_url)
                if old_url != new_url or existing_opts != VLC_OPTS:
                    updated_count += 1
            else:
                new_lines.extend(existing_opts)
                if j < len(lines):
                    new_lines.append(lines[j])

            i = j + 1 if j < len(lines) else j
            continue

        new_lines.append(line)
        i += 1

    # Listede olmayanları en sona yeni kanal olarak ekle
    added_count = 0
    for name, url in updates.items():
        if name in found_names:
            continue

        new_lines.append(f'#EXTINF:-1 tvg-id="" tvg-logo="" group-title="{YENI_GRUP}",{name}')
        new_lines.extend(VLC_OPTS)
        new_lines.append(url)
        added_count += 1

    trailing_newline = "\n" if raw_text.endswith("\n") or not raw_text else "\n"
    # Son satır boş değilse araya boşluk koyma, direkt ekle
    file_path.write_text("\n".join(new_lines) + trailing_newline, encoding="utf-8")
    return updated_count, added_count

def main() -> None:
    updates = fetch_channel_links()
    updated_count, added_count = update_m3u(OUTPUT_FILE, updates)
    print(f"{OUTPUT_FILE} işlendi. Güncellenen: {updated_count} | Yeni eklenen: {added_count}")

if __name__ == "__main__":
    main()
