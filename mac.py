from pathlib import Path
import re
import requests

API_URL = "https://macizle1.com/api/channels"
OUTPUT_FILE = Path("mirti68.m3u")

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json, text/plain, */*",
}

VLC_OPTS = [
    "#EXTVLCOPT:http-referrer=https://macizle1.com/",
    "#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
]

HEDEF_GRUP = "🟩◆  beIN SPORTS 🖥"
SUFFIX = " ⭕●"

def temizle_isim(s: str) -> str:
    # 【entity-bein¦canonical_name=beIN】 / beın / beınsports gibi yazımları tek tipe indir
    s = s.lower()
    s = s.replace("ı", "i").replace("İ", "i")
    s = re.sub(r"[^a-z0-9]", "", s)
    return s

def bein_mi(raw_name: str) -> bool:
    t = temizle_isim(raw_name)
    return "bein" in t

def epg_id_yap(name: str) -> str:
    # beIN SPORTS 1 ⭕● -> beIN SPORTS 1
    n = name.replace("⭕●", "").replace("", "").strip()
    # EPG tarafında genelde bu format kullanılıyor
    return f"{n}.tr"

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

        # SADECE beIN SPORTS
        if not bein_mi(raw_name):
            continue

        # beIN SPORTS 1 -> beIN SPORTS 1-Mİ ⭕●
        base = raw_name if raw_name.endswith("-Mİ") else f"{raw_name}-Mİ"
        # Zaten suffix varsa tekrar ekleme
        target_name = base if base.endswith("⭕●") else f"{base}{SUFFIX}"
        updates[target_name] = m3u8_url

    return updates

def extract_extinf_channel_name(extinf_line: str) -> str:
    if "," not in extinf_line:
        return ""
    return extinf_line.split(",", 1)[1].strip()

def extinf_duzenle(extinf_line: str, channel_name: str) -> str:
    # group-title ve tvg-id'yi zorla beIN grubuna + EPG id'ye çevir
    # İsim kısmını koru, öznitelikleri güncelle
    if "," not in extinf_line:
        return extinf_line

    head, _ = extinf_line.split(",", 1)
    # Eski group-title / tvg-id varsa sil
    head = re.sub(r'\s+group-title="[^"]*"', "", head)
    head = re.sub(r'\s+tvg-id="[^"]*"', "", head)
    head = head.replace("#EXTINF:-1", "#EXTINF:-1", 1)

    epg = epg_id_yap(channel_name)
    # tvg-id ve group-title ekle
    head = head.replace(
        "#EXTINF:-1",
        f'#EXTINF:-1 tvg-id="{epg}" group-title="{HEDEF_GRUP}"',
        1,
    )
    return f"{head},{channel_name}"

def normalize_bulunmus_isim(name: str) -> str:
    # Dosyada eski isim varsa (suffixsuz / -Mİ siz) yine yakala
    # beIN SPORTS 1, beIN SPORTS 1-Mİ, beIN SPORTS 1-Mİ ⭕● hepsi aynı
    n = name.replace("⭕●", "").replace("-Mİ", "").strip().upper()
    return n

def update_m3u(file_path: Path, updates: dict[str, str]) -> tuple[int, int]:
    if not file_path.exists():
        file_path.write_text("#EXTM3U\n", encoding="utf-8")

    raw_text = file_path.read_text(encoding="utf-8")
    lines = raw_text.splitlines()
    new_lines: list[str] = []
    updated_count = 0

    # updates'ı normalize isim -> (gerçek isim, url) olarak sakla
    norm_updates: dict[str, tuple[str, str]] = {}
    for real_name, url in updates.items():
        norm_updates[normalize_bulunmus_isim(real_name)] = (real_name, url)

    found_norm: set[str] = set()

    i = 0
    while i < len(lines):
        line = lines[i]

        if line.startswith("#EXTINF:"):
            channel_name = extract_extinf_channel_name(line)
            norm = normalize_bulunmus_isim(channel_name)

            new_lines.append(line)  # birazdan gerekirse düzeltilecek

            j = i + 1
            existing_opts: list[str] = []
            while j < len(lines) and lines[j].startswith("#EXTVLCOPT:"):
                existing_opts.append(lines[j])
                j += 1

            old_url = lines[j].strip() if j < len(lines) else ""

            if norm in norm_updates:
                real_name, new_url = norm_updates[norm]
                found_norm.add(norm)
                # EXTINF'i beIN grubuna + EPG'ye + yeni isme çevir
                new_lines[-1] = extinf_duzenle(line, real_name)
                new_lines.extend(VLC_OPTS)
                new_lines.append(new_url)
                if old_url != new_url:
                    updated_count += 1
            else:
                new_lines.extend(existing_opts)
                if j < len(lines):
                    new_lines.append(lines[j])

            i = j + 1 if j < len(lines) else j
            continue

        new_lines.append(line)
        i += 1

    # Listede hiç olmayan beIN kanalı varsa SADECE 1 kere ekle, sonra hep yerinde güncellenir
    added_count = 0
    for norm, (real_name, url) in norm_updates.items():
        if norm in found_norm:
            continue

        epg = epg_id_yap(real_name)
        new_lines.append(f'#EXTINF:-1 tvg-id="{epg}" group-title="{HEDEF_GRUP}",{real_name}')
        new_lines.extend(VLC_OPTS)
        new_lines.append(url)
        added_count += 1

    file_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return updated_count, added_count

def main() -> None:
    updates = fetch_channel_links()
    updated_count, added_count = update_m3u(OUTPUT_FILE, updates)
    print(f"{OUTPUT_FILE} işlendi. beIN Güncellenen: {updated_count} | Yeni eklenen: {added_count}")

if __name__ == "__main__":
    main()
