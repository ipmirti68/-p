import requests
import re
import urllib3
import warnings
import concurrent.futures
import os
import shutil

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

OUTPUT_FILENAME = "mirti68.m3u"
BEIN_GROUP = "🟩◆ beIN SPORTS 🖥"
SPORTS_GROUP = "🟩◆ SPORTS ⭕"

# EPG kaynağı - eski header'da yoksa bunu ekler, varsa eskisini korur
DEFAULT_EPG_URL = "http://epg.one/epg2.xml.gz"

# Kanal başına EPG ID + Logo
# tvg-id: EPG'deki karşılığı, tvg-logo: kanala özel logo
DEFAULT_LOGO = "https://i.imgur.com/OqdfQmw.png"

# id, isim, epg_id, logo, grup
channels = [
    ("androstreamlivebiraz1", "beIN SPORTS 1ᴴᴰ Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 1 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebs1", "beIN SPORTS 1 Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 1 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebs2", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 2 Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 2 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebs3", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 3 Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 3 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebs4", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 4 Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 4 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebs5", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 5 Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 5 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebsm1", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 Max 1 Mahsun ⭕", "beIN Sports MAX 1 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivebsm2", "beIN SPORTS Max 2 Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 MAX 2 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamlivess1", "S SPORTS 1 Mahsun ⭕", "【entity-S Sport¦canonical_name=S Sport】 1 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivess2", "S SPORTS 2 Mahsun ⭕", "【entity-S Sport¦canonical_name=S Sport】 2 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivets", "Tivibu SPOR Mahsun ⭕", "Tivibu Spor HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivets1", "Tivibu SPOR 1 Mahsun ⭕", "Tivibu Spor 1 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivets2", "Tivibu Sport 2 Mahsun ⭕", "Tivibu Spor 2 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivets3", "Tivibu Sport 3 Mahsun ⭕", "Tivibu Spor 3 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivets4", "Tivibu Sport 4 Mahsun ⭕", "Tivibu Spor 4 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivesm1", "Smart Sport 1 Mahsun ⭕", "Smart Spor 1 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivesm2", "Smart Sport 2 Mahsun ⭕", "Smart Spor 2 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivees1", "Euro Sport 1 Mahsun ⭕", "Eurosport 1 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivees2", "Euro Sport 2 Mahsun ⭕", "Eurosport 2 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb", "【entity-Tabii¦canonical_name=Tabii】 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb1", "【entity-Tabii¦canonical_name=Tabii】 1 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 1", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb2", "【entity-Tabii¦canonical_name=Tabii】 2 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 2", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb3", "【entity-Tabii¦canonical_name=Tabii】 3 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 3", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb4", "【entity-Tabii¦canonical_name=Tabii】 4 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 4", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb5", "【entity-Tabii¦canonical_name=Tabii】 5 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 5", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb6", "【entity-Tabii¦canonical_name=Tabii】 6 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 6", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb7", "【entity-Tabii¦canonical_name=Tabii】 7 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 7", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamlivetb8", "【entity-Tabii¦canonical_name=Tabii】 8 Mahsun ⭕", "【entity-tabii¦canonical_name=Tabii】 8", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 1ˢᴰ Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 1 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamliveexn1", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 1ᴴᴰ Mahsun ⭕", "【entity-beIN Sports¦canonical_name=beIN SPORTS】 1 HD", DEFAULT_LOGO, BEIN_GROUP),
    ("androstreamliveexn2", "DAZN 1 Mahsun ⭕", "DAZN 1 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn3", "【entity-S SPORT¦canonical_name=S Sport】+ Mahsun ⭕", "【entity-S Sport¦canonical_name=S Sport】 Plus HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn4", "【entity-S SPORT¦canonical_name=S Sport】 + Mahsun ⭕", "【entity-S Sport¦canonical_name=S Sport】 Plus HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn5", "【entity-S SPORT¦canonical_name=S Sport】 + Mahsun ⭕", "【entity-S Sport¦canonical_name=S Sport】 Plus HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn6", "【entity-S SPORT¦canonical_name=S Sport】 2 Mahsun ⭕", "【entity-S Sport¦canonical_name=S Sport】 2 HD", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn7", "AZ TV Mahsun ⭕", "Az TV", DEFAULT_LOGO, SPORTS_GROUP),
    ("androstreamliveexn8", "TRT TÜRK Mahsun ⭕", "TRT Turk", DEFAULT_LOGO, SPORTS_GROUP),
]

BASE_PATTERN = "https://mahsunsports{}.xyz"

def remove_duplicate_channels(channel_list):
    unique = []
    seen_names = set()
    for item in channel_list:
        cname = item[1]
        name_key = cname.strip().lower()
        if name_key in seen_names:
            print(f"[DUPLICATE KANAL ATLANDI] {cname}")
            continue
        seen_names.add(name_key)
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
        if not server:
            continue
        if not server.startswith("http"):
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
    url = url.replace("checklist//", "checklist/")
    return url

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
    unique_active_servers = []
    for server in active_servers:
        if server not in unique_active_servers:
            unique_active_servers.append(server)
    return unique_active_servers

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

def get_andro_content():
    print("\n--- Andro Panel Taramasi Baslatildi ---")
    results = []
    clean_channels = remove_duplicate_channels(channels)
    print(f"Tanimli kanal sayisi: {len(channels)}")
    print(f"Benzersiz kanal sayisi: {len(clean_channels)}")
    active_site = find_active_domain()
    if not active_site:
        print("\nAktif site bulunamadi.")
        return results, None
    print(f"\nBulunan Domain: {active_site}")
    servers = get_servers(active_site)
    if not servers:
        print("Hicbir sunucu bulunamadi.")
        return results, active_site
    print(f"Bulunan sunucu sayisi: {len(servers)}")
    active_servers = find_active_servers(servers, active_site)
    if not active_servers:
        print("\nCalisan sunucu bulunamadi.")
        return results, active_site
    print(f"\nToplam calisan sunucu: {len(active_servers)}")
    added_names = set()
    for channel_id, channel_name, epg_id, logo, group in clean_channels:
        name_key = channel_name.strip().lower()
        if name_key in added_names:
            print(f"[ATLANDI] Duplicate: {channel_name}")
            continue
        print(f"\nKontrol ediliyor: {channel_name}")
        final_url = find_working_channel_url(channel_id, active_servers, active_site)
        if not final_url:
            print(f"[YOK] {channel_name}")
            continue
        # EPG ID + LOGO + GRUP yan yana
        entry = (
            f'#EXTINF:-1 tvg-id="{epg_id}" tvg-name="{channel_name}" tvg-logo="{logo}" '
            f'group-title="{group}",{channel_name}\n'
            f'#EXTVLCOPT:http-referrer={active_site}/\n'
            f'{final_url}'
        )
        results.append((channel_name, group, entry))
        added_names.add(name_key)
        print(f"[OK] {channel_name} | {group} | EPG: {epg_id}")
    return results, active_site

def main():
    print("========================================")
    print("        MAHSUN M3U GUNCELLEYICI")
    print("========================================")
    print("\nIslem Basladi...")
    channels_result, active_site = get_andro_content()
    if not channels_result:
        print("\nHic kanal bulunamadi, dosya degistirilmedi.")
        return

    if not os.path.exists(OUTPUT_FILENAME):
        print("DURDURULDU: mirti68.m3u bulunamadi / bos. Yazilmadi.")
        return

    with open(OUTPUT_FILENAME, "r", encoding="utf-8") as f:
        old_lines = f.read().splitlines()

    if len(old_lines) < 100:
        print(f"DURDURULDU: Eski liste cok kucuk ({len(old_lines)} satir). Yazilmadi.")
        return

    # --- EPG HEADER KORUMA ---
    old_header = [L.strip() for L in old_lines if L.strip().startswith("#EXTM3U")]
    if not old_header:
        old_header = [f'#EXTM3U url-tvg="{DEFAULT_EPG_URL}"']
    elif "url-tvg" not in old_header[0]:
        # Eski header varsa ama EPG yoksa, EPG ekle, diğerini bozma
        old_header[0] = old_header[0].rstrip() + f' url-tvg="{DEFAULT_EPG_URL}"'

    final_lines = []
    for line in old_lines:
        if line.startswith("#EXTM3U"):
            continue
        if line.strip() == "":
            continue
        final_lines.append(line)

    # Eski isim -> satir index haritasi
    def isim_haritasi():
        harita = {}
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and "," in L:
                isim = L.split(",", 1)[-1].strip().lower()
                if isim not in harita:
                    harita[isim] = idx
        return harita

    yeni_bein = []
    yeni_sports = []
    guncellenen = 0

    for channel_name, group, entry in channels_result:
        harita = isim_haritasi()
        name_key = channel_name.strip().lower()
        entry_lines = entry.splitlines()
        new_url = entry_lines[-1].strip()

        if name_key in harita:
            # Kanal zaten var: yerinde güncelle, taşıma yok, silme yok
            idx = harita[name_key]
            # EXTINF satırını EPG ID + LOGO + GRUP ile yenile
            final_lines[idx] = entry_lines[0]
            # URL satırını bul (EXTINF'ten sonraki 2 satır içinde)
            for j in range(idx + 1, min(idx + 4, len(final_lines))):
                if final_lines[j].strip().startswith("http"):
                    final_lines[j] = new_url
                    break
                if final_lines[j].startswith("#EXTVLCOPT:http-referrer=") and active_site:
                    final_lines[j] = f"#EXTVLCOPT:http-referrer={active_site}/"
            guncellenen += 1
            print(f"[GUNCELLENDI] {channel_name} -> {group}")
        else:
            # Yeni kanal: kendi grubuna eklenecek
            if group == BEIN_GROUP:
                yeni_bein.append(entry)
            else:
                yeni_sports.append(entry)

    def grubun_sonuna_ekle(grup, yeniler):
        if not yeniler:
            return False
        last_extinf = -1
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and grup in L:
                last_extinf = idx
        if last_extinf == -1:
            final_lines.extend(yeniler)
            print(f"Not: {grup} grubu bulunamadi, en sona eklendi.")
            return True
        j = last_extinf + 1
        while j < len(final_lines) and not final_lines[j].startswith("#EXTINF:"):
            j += 1
        for k, e in enumerate(yeniler):
            final_lines.insert(j + k, e)
        return True

    grubun_sonuna_ekle(BEIN_GROUP, yeni_bein)
    grubun_sonuna_ekle(SPORTS_GROUP, yeni_sports)

    print(f"Guncellenen: {guncellenen} | Yeni beIN: {len(yeni_bein)} | Yeni SPORTS: {len(yeni_sports)}")

    # --- GUVENLIK ---
    if len(final_lines) < len(old_lines) * 0.5:
        print(f"DURDURULDU: Yeni liste eski listenin yarisindan kucuk. Yazilmadi.")
        return
    try:
        shutil.copy(OUTPUT_FILENAME, OUTPUT_FILENAME + ".bak")
        print("Yedek alindi: mirti68.m3u.bak")
    except Exception as e:
        print(f"Yedek alinamadi: {e}")
    try:
        with open(OUTPUT_FILENAME, "w", encoding="utf-8") as f:
            for h in old_header:
                f.write(h + "\n")
            f.write("\n".join(final_lines))
            f.write("\n")
        print("\n========================================")
        print("BASARILI")
        print(f"Kanal sayisi: {len(channels_result)}")
        print(f"Dosya: {OUTPUT_FILENAME}")
        print("Gruplar silinmedi, EPG ID + Logo + Grup yazildi.")
        print("========================================")
    except IOError as e:
        print(f"\nDosya yazma hatasi: {e}")

if __name__ == "__main__":
    main()
