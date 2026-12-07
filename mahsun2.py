import requests
import re
import urllib3
import warnings
import concurrent.futures
import os
import shutil

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")

# ==================================================
# MIRTI68 MAHSUN M3U GUNCELLEYICI
# GUVENLI SURUM - MEVCUT LISTEYE DOKUNMAZ
# YENI KANAL GRUBUN EN BASINA EKLENIR
# ==================================================

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

OUTPUT_FILENAME = "mirti68.m3u"
DEFAULT_LOGO = "https://i.imgur.com/OqdfQmw.png"

# ==================================================
# KANALLAR
# ==================================================

channels = [
    ("androstreamlivebiraz1", "beIN SPORTS 1ᴴᴰ ᵐ⭕", "beinsports 1.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebs1", "beIN SPORTS 1 ᵐ⭕", "beinsports 1.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebs2", "beIN SPORTS 2 ᵐ⭕", "beinsports 2.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebs3", "beIN SPORTS 3 ᵐ⭕", "beinsports 3.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebs4", "beIN SPORTS 4 ᵐ⭕", "beinsports 4.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebs5", "beIN SPORTS 5 v⭕", "beinsports 5.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebsm1", "beIN SPORTS Max 1 ᵐ⭕", "beIN Sports MAX 1.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamlivebsm2", "beIN SPORTS Max 2 ᵐ⭕", "beIN SPORTS max 2.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),

    ("androstreamlivess1", "S SPORTS 1 ᵐ⭕", "S Sport 1 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivess2", "S SPORTS 2 ᵐ⭕", "S Sport 2 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),

    ("androstreamlivets", "Tivibu SPOR ᵐ⭕", "Tivibu Spor HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntivibu.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivets1", "Tivibu SPOR 1 ᵐ⭕", "Tivibu Spor 1 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntivibu.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivets2", "Tivibu Sport 2 ᵐ⭕", "Tivibu Spor 2 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntivibu.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivets3", "Tivibu Sport 3 ᵐ⭕", "Tivibu Spor 3 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntivibu.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivets4", "Tivibu Sport 4 ᵐ⭕", "Tivibu Spor 4 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntivibu.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),

    ("androstreamlivesm1", "Smart Sport 1 ᵐ⭕", "Smart Spor 1 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunsmart.jpg", "🟩◆ SPOR 🏟️"),
    ("androstreamlivesm2", "Smart Sport 2 ᵐ⭕", "Smart Spor 2 HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunsmart.jpg", "🟩◆ SPOR 🏟️"),

    ("androstreamlivees1", "Euro Sport 1 ᵐ⭕", "Eurosport 1 HD", DEFAULT_LOGO, "🟩◆ SPOR 🏟️"),
    ("androstreamlivees2", "Euro Sport 2 ᵐ⭕", "Eurosport 2 HD", DEFAULT_LOGO, "🟩◆ SPOR 🏟️"),

    ("androstreamlivetb", "Tabii ᵐ ⭕", "Tabii", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb1", "Tabii 1 ᵐ⭕", "Tabii 1", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb2", "Tabii 2 ᵐ⭕", "Tabii 2", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb3", "Tabii 3 ᵐ⭕", "Tabii 3", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb4", "Tabii 4 ᵐ⭕", "Tabii 4", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb5", "Tabii 5 ᵐ⭕", "Tabii 5", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb6", "Tabii 6 ᵐ⭕", "Tabii 6", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb7", "Tabii 7 ᵐ⭕", "TABii 7", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamlivetb8", "TABii 8 ᵐ⭕", "TABii 8", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsuntabi.jpg", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),

    ("androstreamliveexn", "beIN SPORTS 1ˢᴰᵐ⭕", "beinsports 1.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamliveexn1", "beIN SPORTS 1ᵁᴴᴰ ᵐ⭕", "beinsports 1.tr", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunbein.jpg", "🟩◆  beIN SPORTS 🖥"),
    ("androstreamliveexn2", "DAZN 1 ᵐ⭕", "DAZN 1 HD", DEFAULT_LOGO, "🟩◆ SPOR 🏟️"),
    ("androstreamliveexn3", "S SPORT+ ᵐ⭕", " ", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamliveexn4", "S SPORT + ᵐ⭕", "", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamliveexn5", "S SPORT + ᵐ⭕", "S Sport Plus HD", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamliveexn6", "S SPORT 2 ᵐ⭕", "S Sport", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamliveexn7", "AZ TV ᵐ⭕", "Az TV", DEFAULT_LOGO, "🟩◆ SPOR 🏟️"),
    ("androstreamliveexn8", "S SPORT ᵐ⭕", "ssport", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mahsunssport.png", "🟩◆  S | TABii |TİVİBU SPOR ⚽"),
    ("androstreamliveatv", "ATV ᵐ⭕", "atv", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/atv.png", "🟨◆  ULUSAL⭕"),

    ("androstreamlivetrt1", "TRT 1 ᵐ⭕", "TRT 1", "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/trt1.png", "🟨◆  ULUSAL⭕"),
]

BASE_PATTERN = "https://mahsunsports{}.xyz"

# ==================================================
# YARDIMCI FONKSIYONLAR
# ==================================================

def remove_duplicate_channels(channel_list):
    unique = []
    seen_ids = set()
    for item in channel_list:
        channel_id = item[0]
        if channel_id in seen_ids:
            print(f"[DUPLICATE ID ATLANDI] {channel_id}")
            continue
        seen_ids.add(channel_id)
        unique.append(item)
    return unique

def find_active_domain():
    print("Aktif domain araniyor (10-99)...")
    def check_domain(index):
        url = BASE_PATTERN.format(index)
        try:
            response = requests.get(url, headers=HEADERS, timeout=5, verify=False, allow_redirects=True)
            if response.status_code == 200:
                return url
        except Exception:
            pass
        return None
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(check_domain, i) for i in range(10, 100)]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result:
                return result
    return None

def get_servers(active_site):
    event_url = f"{active_site}/event.html?id=androstreamlivebs1"
    print(f"Event sayfasi aliniyor: {event_url}")
    try:
        response = requests.get(event_url, headers=HEADERS, verify=False, timeout=10)
        response.raise_for_status()
        html = response.text
    except Exception as e:
        print(f"Event sayfasi hatasi: {e}")
        return []
    match = re.search(r"baseurls\s*=\s*\[(.*?)\]", html, re.DOTALL | re.IGNORECASE)
    if not match:
        print("Sunucu adresleri bulunamadi.")
        return []
    urls_text = match.group(1)
    urls_text = urls_text.replace('"', "").replace("'", "").replace("\n", "").replace("\r", "").replace(" ", "")
    raw_servers = urls_text.split(",")
    servers = []
    for server in raw_servers:
        server = server.strip()
        if not server or not server.startswith("http"):
            continue
        server = server.rstrip("/")
        if server not in servers:
            servers.append(server)
    return servers

def build_stream_url(server, channel_id):
    server = server.rstrip("/")
    if "checklist" in server.lower():
        url = f"{server}/{channel_id}.m3u8"
    else:
        url = f"{server}/checklist/{channel_id}.m3u8"
    return url.replace("checklist//", "checklist/")

def test_server(server, active_site):
    test_id = "androstreamlivebs1"
    test_url = build_stream_url(server, test_id)
    test_headers = {"User-Agent": HEADERS["User-Agent"], "Referer": active_site + "/", "Accept": "*/*"}
    try:
        response = requests.get(test_url, headers=test_headers, verify=False, timeout=7, allow_redirects=True)
        if response.status_code == 200:
            return server
    except Exception:
        pass
    return None

def find_active_servers(servers, active_site):
    active_servers = []
    print(f"Sunucu sayisi: {len(servers)}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_map = {executor.submit(test_server, server, active_site): server for server in servers}
        for future in concurrent.futures.as_completed(future_map):
            server = future_map[future]
            try:
                result = future.result()
            except Exception:
                result = None
            if result:
                print(f"[AKTIF] {result}")
                active_servers.append(result)
            else:
                print(f"[PASIF] {server}")
    unique = []
    for server in active_servers:
        if server not in unique:
            unique.append(server)
    return unique

def find_working_channel_url(channel_id, active_servers, active_site):
    for server in active_servers:
        stream_url = build_stream_url(server, channel_id)
        headers = {"User-Agent": HEADERS["User-Agent"], "Referer": active_site + "/", "Accept": "*/*"}
        try:
            response = requests.get(stream_url, headers=headers, verify=False, timeout=6, allow_redirects=True)
            if response.status_code == 200:
                return stream_url
        except Exception:
            continue
    return None

# ==================================================
# KANAL TARAMA
# ==================================================

def get_andro_content():
    print("\n--- Andro Panel Taramasi Baslatildi ---")
    results = []
    clean_channels = remove_duplicate_channels(channels)
    print(f"Tanimli kanal sayisi: {len(channels)}")
    print(f"Benzersiz kanal sayisi: {len(clean_channels)}")
    active_site = find_active_domain()
    if not active_site:
        print("Aktif site bulunamadi.")
        return results, None
    print(f"\nBulunan Domain: {active_site}")
    servers = get_servers(active_site)
    if not servers:
        print("Hicbir sunucu bulunamadi.")
        return results, active_site
    print(f"Bulunan sunucu sayisi: {len(servers)}")
    active_servers = find_active_servers(servers, active_site)
    if not active_servers:
        print("Calisan sunucu bulunamadi.")
        return results, active_site
    print(f"\nToplam calisan sunucu: {len(active_servers)}")
    for channel_id, channel_name, epg_id, logo, group in clean_channels:
        print(f"\nKontrol ediliyor: {channel_name}")
        final_url = find_working_channel_url(channel_id, active_servers, active_site)
        if not final_url:
            print(f"[YOK] {channel_name}")
            continue
        entry = (
            f'#EXTINF:-1 tvg-id="{epg_id}" tvg-name="{channel_name}" '
            f'tvg-logo="{logo}" group-title="{group}",{channel_name}\n'
            f'#EXTVLCOPT:http-referrer={active_site}/\n'
            f'{final_url}'
        )
        results.append((channel_id, channel_name, group, entry))
        print(f"[OK] {channel_name} | {group} | EPG: {epg_id}")
    return results, active_site

# ==================================================




# ==================================================
# MIRTI68 MAHSUN - GUVENLI MARKER TABANLI M3U
# ESKI KANALLARI KORUYAN SURUM
# ==================================================

import os
import re


# ==================================================
# BLOK AYIRMA
# ==================================================

def parse_blocks(lines):

    starts = [
        i for i, line in enumerate(lines)
        if line.startswith("#EXTINF:")
    ]

    blocks = []

    for pos, start in enumerate(starts):

        if pos + 1 < len(starts):
            end = starts[pos + 1]
        else:
            end = len(lines)

        blocks.append((start, end))

    return blocks


def parse_extinf_group(line):

    match = re.search(r'group-title="([^"]*)"', line)

    return match.group(1) if match else None


# ==================================================
# MARKERSIZ KANALLARI KORUMA
# ==================================================

def get_unmanaged_snapshot(lines):

    snapshot = []

    for start, end in parse_blocks(lines):

        block = lines[start:end]

        managed = any(
            line.startswith("#MIRTI68-MAHSUN-ID:")
            for line in block
        )

        if not managed:
            snapshot.append(tuple(block))

    return snapshot


def verify_unmanaged_snapshot(lines, snapshot):

    current = get_unmanaged_snapshot(lines)

    if current != snapshot:

        print("[GUVENLIK] MARKERSIZ KANAL DEGISIKLIGI!")
        return False

    print("[GUVENLIK] ESKI KANALLAR AYNEN KORUNDU")

    return True


# ==================================================
# TVG-REC AYARLA
# ==================================================

def ensure_tvg_rec(extinf_line, rec_value="3"):

    if 'tvg-rec="' in extinf_line:

        return re.sub(
            r'tvg-rec="[^"]*"',
            f'tvg-rec="{rec_value}"',
            extinf_line
        )

    if 'group-title="' in extinf_line:

        return re.sub(
            r'(group-title="[^"]*")',
            rf'\1 tvg-rec="{rec_value}"',
            extinf_line,
            count=1
        )

    if 'tvg-logo="' in extinf_line:

        return re.sub(
            r'(tvg-logo="[^"]*")',
            rf'\1 tvg-rec="{rec_value}"',
            extinf_line,
            count=1
        )

    return re.sub(
        r'(#EXTINF:-?\d+)',
        rf'\1 tvg-rec="{rec_value}"',
        extinf_line,
        count=1
    )


# ==================================================
# MARKER ILE KANAL BUL
# ==================================================

def find_managed_block(lines, channel_id):

    marker = f"#MIRTI68-MAHSUN-ID:{channel_id}"

    for start, end in parse_blocks(lines):

        block = lines[start:end]

        if marker in block:
            return start, end

    return None


# ==================================================
# MEVCUT KANALI AYNI YERINDE GUNCELLE
# ==================================================

def update_managed_block(
    lines, start, end, channel_id, entry, active_site
):

    new_entry = entry.splitlines()

    if not new_entry or not new_entry[0].startswith("#EXTINF:"):

        print(f"[GECERSIZ KAYIT] {channel_id}")
        return False

    new_extinf = ensure_tvg_rec(new_entry[0], "3")

    new_url = next(
        (
            line for line in reversed(new_entry)
            if line.startswith(("http://", "https://"))
        ),
        None
    )

    if not new_url:

        print(f"[URL BULUNAMADI] {channel_id}")
        return False

    block = lines[start:end]

    # Yalnizca kendi EXTINF satirini guncelle
    block[0] = new_extinf

    marker = f"#MIRTI68-MAHSUN-ID:{channel_id}"

    if marker not in block:
        block.insert(1, marker)

    # Referer
    referrer = f"#EXTVLCOPT:http-referrer={active_site}/"

    referrer_found = False

    for i, line in enumerate(block):

        if line.startswith("#EXTVLCOPT:http-referrer="):

            block[i] = referrer
            referrer_found = True
            break

    if not referrer_found:
        block.insert(2, referrer)

    # Yalnizca ilk yayin adresini degistir
    url_found = False

    for i, line in enumerate(block):

        if line.startswith(("http://", "https://")):

            block[i] = new_url
            url_found = True
            break

    if not url_found:
        block.append(new_url)

    # Ayni konuma geri yaz
    lines[start:end] = block

    print(f"[AYNI YERDE GUNCELLENDI] {channel_id}")

    return True


# ==================================================
# YENI KANALI GRUBUN EN USTUNE EKLE
# ==================================================

def insert_new_channel(lines, group, entry, channel_id):

    new_block = entry.splitlines()

    if not new_block or not new_block[0].startswith("#EXTINF:"):

        print(f"[GECERSIZ YENI KANAL] {channel_id}")
        return False

    new_block[0] = ensure_tvg_rec(new_block[0], "3")

    marker = f"#MIRTI68-MAHSUN-ID:{channel_id}"

    if marker not in new_block:
        new_block.insert(1, marker)

    # Ayni marker varsa tekrar ekleme
    if find_managed_block(lines, channel_id):

        print(f"[ZATEN MEVCUT] {channel_id}")
        return False

    matching_blocks = []

    for start, end in parse_blocks(lines):

        existing_group = parse_extinf_group(lines[start])

        if existing_group == group:
            matching_blocks.append((start, end))

    if matching_blocks:

        insert_position = matching_blocks[0][0]

        lines[insert_position:insert_position] = new_block

        print(f"[YENI KANAL GRUP BASINA EKLENDI] {group}")

    else:

        if lines and lines[-1].strip():
            lines.append("")

        lines.extend(new_block)

        print(f"[YENI GRUP EKLENDI] {group}")

    return True


# ==================================================
# ANA PROGRAM
# ==================================================

def main():

    print("========================================")
    print(" MIRTI68 MAHSUN GUVENLI GUNCELLEYICI")
    print("========================================")

    if not os.path.isfile(OUTPUT_FILENAME):

        print("HATA: M3U DOSYASI BULUNAMADI")
        return

    # ==================================================
    # MEVCUT LISTEYI OKU
    # ==================================================

    try:

        with open(
            OUTPUT_FILENAME,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as f:

            original_content = f.read()

    except Exception as e:

        print(f"DOSYA OKUMA HATASI: {e}")
        return

    if "#EXTM3U" not in original_content:

        print("GECERSIZ M3U BASLIGI")
        return

    if original_content.count("#EXTINF:") < 10:

        print("LISTE BEKLENENDEN KUCUK")
        print("DOSYAYA DOKUNULMADI")
        return

    # ==================================================
    # SATIRLARI OKU
    # ==================================================

    final_lines = original_content.splitlines()

    old_channel_count = sum(
        1 for line in final_lines
        if line.startswith("#EXTINF:")
    )

    # Mevcut markersiz kanallari kaydet
    unmanaged_snapshot = get_unmanaged_snapshot(final_lines)

    print(
        f"[KORUMA] {len(unmanaged_snapshot)} "
        "markersiz kanal korumaya alindi."
    )

    # ==================================================
    # YENI KANALLARI AL
    # ==================================================

    channels_result, active_site = get_andro_content()

    if not channels_result:

        print("CALISAN KANAL BULUNAMADI")
        print("MEVCUT LISTE KORUNDU")
        return

    updated = 0
    added = 0
    skipped = 0

    print("\nGUVENLI GUNCELLEME BASLADI")

    # ==================================================
    # KANALLARI ISLE
    # ==================================================

    for channel_id, channel_name, group, entry in channels_result:

        print("\n----------------------------------------")
        print(f"KANAL: {channel_name}")
        print(f"ID: {channel_id}")

        found = find_managed_block(
            final_lines,
            channel_id
        )

        if found:

            start, end = found

            result = update_managed_block(
                final_lines,
                start,
                end,
                channel_id,
                entry,
                active_site
            )

            if result:
                updated += 1
            else:
                skipped += 1

        else:

            result = insert_new_channel(
                final_lines,
                group,
                entry,
                channel_id
            )

            if result:
                added += 1
            else:
                skipped += 1

    # ==================================================
    # GUVENLIK KONTROLLERI
    # ==================================================

    new_channel_count = sum(
        1 for line in final_lines
        if line.startswith("#EXTINF:")
    )

    if new_channel_count < old_channel_count:

        print("GUVENLIK HATASI: KANAL SAYISI AZALDI")
        print("DOSYA YAZILMADI")
        return

    # Eski markersiz kanallari birebir kontrol et
    if not verify_unmanaged_snapshot(
        final_lines,
        unmanaged_snapshot
    ):

        print("ESKI KANALLARDA DEGISIKLIK TESPIT EDILDI")
        print("DOSYA YAZILMADI")
        return

    # EPG ve dosya basligi kontrolu
    if not final_lines or not final_lines[0].startswith("#EXTM3U"):

        print("M3U BASLIGI BOZULDU")
        print("DOSYA YAZILMADI")
        return

    # ==================================================
    # GECICI DOSYAYA YAZ
    # ==================================================

    temp_file = OUTPUT_FILENAME + ".tmp"

    try:

        with open(
            temp_file,
            "w",
            encoding="utf-8",
            newline="\n"
        ) as f:

            f.write("\n".join(final_lines))
            f.write("\n")

        # Yazilan dosyayi tekrar kontrol et
        with open(
            temp_file,
            "r",
            encoding="utf-8"
        ) as f:

            check = f.read()

        if "#EXTM3U" not in check:
            raise ValueError("M3U basligi bulunamadi")

        if check.count("#EXTINF:") < old_channel_count:
            raise ValueError("Kanal sayisi azaldi")

        # Yazilan dosyadaki eski kanallari kontrol et
        check_lines = check.splitlines()

        if not verify_unmanaged_snapshot(
            check_lines,
            unmanaged_snapshot
        ):

            raise ValueError("Eski kanallar korunamadi")

        # Kontroller basariliysa dosyayi degistir
        os.replace(temp_file, OUTPUT_FILENAME)

    except Exception as e:

        if os.path.exists(temp_file):
            os.remove(temp_file)

        print(f"DOSYA YAZMA HATASI: {e}")
        print("MEVCUT LISTE KORUNDU")
        return

    # ==================================================
    # SONUC
    # ==================================================

    print("\n========================================")
    print("       BASARIYLA TAMAMLANDI")
    print("========================================")

    print(f"Guncellenen kanal : {updated}")
    print(f"Yeni eklenen kanal: {added}")
    print(f"Atlanan kanal     : {skipped}")
    print(f"Bulunan kanal     : {len(channels_result)}")

    print(f"Onceki kanal      : {old_channel_count}")
    print(f"Son kanal         : {new_channel_count}")

    print("----------------------------------------")

    print("MARKER SISTEMI AKTIF")
    print("ESKI MARKERSIZ KANALLAR KORUNDU")
    print("YENI KANALLAR GRUP BASINA EKLENDI")
    print("AYNI KANAL TEKRAR EKLENMEDI")
    print("MARKERLI KANALLAR AYNI YERDE GUNCELLENDI")

    print("EPG VE DIGER SATIRLAR KORUNDU")
    print("YEDEK OLUSTURULMADI")

    print("----------------------------------------")
    print(f"DOSYA: {OUTPUT_FILENAME}")
    print("========================================")


# ==================================================
# PROGRAMI BASLAT
# ==================================================

if __name__ == "__main__":
    main()
