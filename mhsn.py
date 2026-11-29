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
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,/;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

OUTPUT_FILENAME = "mirt.m3u"
BEIN_GROUP = "🟩◆ beIN SPORTS 🖥"
SPORTS_GROUP = "🟩◆ SPORTS ⭕"
ULUSAL_GROUP = "🟨◆ ULUSALᴴᴰ ⭕"
LOGO = "https://i.imgur.com/OqdfQmw.png"
BASE_PATTERN = "https://mahsunsports{}.xyz"

channels = [
    ("androstreamlivebiraz1", "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 1ᴴᴰ Mahsun ⭕"),
    ("androstreamliveatv", "【entity-ATV¦canonical_name=ATV】 Mahsun ⭕"),
]

def remove_duplicate_channels(channel_list):
    unique = []
    seen_names = set()
    for cid, cname in channel_list:
        name_key = cname.strip().lower()
        if name_key in seen_names:
            print(f"[DUPLICATE KANAL ATLANDI] {cname}")
            continue
        seen_names.add(name_key)
        unique.append((cid, cname))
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
    match = re.search(r"baseurls\s*=\s*\((.*?)\)", html, re.DOTALL | re.IGNORECASE)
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
    test_headers = {"User-Agent": HEADERS["User-Agent"], "Referer": active_site + "/", "Accept": "/"}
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
        headers = {"User-Agent": HEADERS["User-Agent"], "Referer": active_site + "/", "Accept": "/"}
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
        return results
    print(f"\nBulunan Domain: {active_site}")
    servers = get_servers(active_site)
    if not servers:
        print("Hicbir sunucu bulunamadi.")
        return results
    print(f"Bulunan sunucu sayisi: {len(servers)}")
    active_servers = find_active_servers(servers, active_site)
    if not active_servers:
        print("\nCalisan sunucu bulunamadi.")
        return results
    print(f"\nToplam calisan sunucu: {len(active_servers)}")
    added_names = set()
    for channel_id, channel_name in clean_channels:
        name_key = channel_name.strip().lower()
        if name_key in added_names:
            print(f"[ATLANDI] Duplicate: {channel_name}")
            continue
        print(f"\nKontrol ediliyor: {channel_name}")
        final_url = find_working_channel_url(channel_id, active_servers, active_site)
        if not final_url:
            print(f"[YOK] {channel_name}")
            continue
        # --- GRUP MANTIGI ---
        low = channel_name.lower()
        if "atv" in low:
            group = ULUSAL_GROUP
        elif "bein sport" in low:
            group = BEIN_GROUP
        else:
            group = SPORTS_GROUP
        entry = (
            f'#EXTINF:-1 tvg-logo="{LOGO}" '
            f'group-title="{group}",'
            f'{channel_name}\n'
            f'#EXTVLCOPT:http-referrer='
            f'{active_site}/\n'
            f'{final_url}'
        )
        results.append(entry)
        added_names.add(name_key)
        print(f"[OK] {channel_name} -> {group}")
        print(f"     {final_url}")
    return results

def main():
    print("========================================")
    print("        MAHSUN M3U GUNCELLEYICI")
    print("========================================")
    print("\nIslem Basladi...")
    channels_result = get_andro_content()
    if not channels_result:
        print("\nHic kanal bulunamadi, dosya degistirilmedi.")
        return

    bein_results = []
    sports_results = []
    ulusal_results = []
    for entry in channels_result:
        if ULUSAL_GROUP in entry:
            ulusal_results.append(entry)
        elif BEIN_GROUP in entry:
            bein_results.append(entry)
        else:
            sports_results.append(entry)

    old_lines = []
    if os.path.exists(OUTPUT_FILENAME):
        with open(OUTPUT_FILENAME, "r", encoding="utf-8") as f:
            old_lines = f.read().splitlines()

    # --- EPG KORUMA: Header aynen, el değmeden ---
    old_header = ""
    if old_lines and old_lines[0].startswith("#EXTM3U"):
        old_header = old_lines[0]  # x-tvg-url dahil aynen
    else:
        old_header = '#EXTM3U x-tvg-url="https://epg"'

    # Eski liste aynen korunur, hicbir satir silinmez
    old_text = "\n".join(old_lines)
    old_urls = set(L.strip() for L in old_lines if L.strip().startswith("http"))
    # isim -> EXTINF satir indexi
    old_name_to_idx = {}
    for idx, L in enumerate(old_lines):
        if L.startswith("#EXTINF:") and "," in L:
            nm = L.split(",", 1)[-1].strip().lower()
            if nm not in old_name_to_idx:
                old_name_to_idx[nm] = idx

    final_lines = []
    for line in old_lines:
        if line.startswith("#EXTM3U"):
            continue
        if line.strip() == "":
            continue
        final_lines.append(line)

    # final_lines icindeki isim -> index haritasi (header atildigi icin -1 kayma olabilir, yeniden kur)
    def _rebuild_index():
        m = {}
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and "," in L:
                nm = L.split(",", 1)[-1].strip().lower()
                if nm not in m:
                    m[nm] = idx
        return m

    def _entry_parcala(entry):
        parts = entry.strip().splitlines()
        if not parts:
            return "", "", ""
        url = parts[-1].strip()
        name = parts[0].split(",", 1)[-1].strip().lower() if "," in parts[0] else ""
        return name, url, parts

    def _ayni_yerde_guncelle_veya_ekle(results):
        """Varsa ayni yerinde guncelle, yoksa listeye dondur. Dondurulenler grubun sonuna eklenecek."""
        yeniler = []
        for entry in results:
            name, url, parts = _entry_parcala(entry)
            if not name:
                continue
            idx_map = _rebuild_index()
            if name in idx_map:
                # Ayni yerde guncelle: EXTINF satiri aynen kalsin (EPG / logo / grup bozulmasin)
                # Sadece referrer + URL satirlarini guncelle
                idx = idx_map[name]
                j = idx + 1
                # Bu kanalin blok sonuna kadar git (sonraki EXTINF'e kadar)
                end = j
                while end < len(final_lines) and not final_lines[end].startswith("#EXTINF:"):
                    end += 1
                # Eski blok: [idx ... end-1]
                # Yeni blok: EXTINF aynen + referrer + yeni url
                # Eger eski EXTINF'de grup yanlissa bile elleme, sadece URL guncelle
                yeni_blok = [final_lines[idx]]  # EXTINF aynen
                # referrer satiri
                referrer = ""
                for p in parts:
                    if p.startswith("#EXTVLCOPT"):
                        referrer = p
                if referrer:
                    yeni_blok.append(referrer)
                yeni_blok.append(url)
                final_lines[idx:end] = yeni_blok
                print(f"[GUNCELLENDI - AYNI YERDE] {name} -> {url}")
                continue
            # Yoksa, URL zaten varsa ekleme
            if url in old_urls:
                print(f"[ATLANDI - URL VAR] {name}")
                continue
            old_urls.add(url)
            yeniler.append(entry)
        return yeniler

    yeni_bein = _ayni_yerde_guncelle_veya_ekle(bein_results)
    yeni_sports = _ayni_yerde_guncelle_veya_ekle(sports_results)
    yeni_ulusal = _ayni_yerde_guncelle_veya_ekle(ulusal_results)

    print(f"beIN: {len(yeni_bein)} yeni eklenecek")
    print(f"SPORTS: {len(yeni_sports)} yeni eklenecek")
    print(f"ULUSAL: {len(yeni_ulusal)} yeni eklenecek")

    def _grubun_sonuna_ekle(grup, yeniler):
        if not yeniler:
            return False
        last_extinf = -1
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and grup in L:
                last_extinf = idx
        if last_extinf == -1:
            # Grup yoksa en sona ekle
            for e in yeniler:
                for ln in e.strip().splitlines():
                    final_lines.append(ln)
            print(f"Not: {grup} grubu bulunamadi, en sona eklendi.")
            return True
        j = last_extinf + 1
        while j < len(final_lines) and not final_lines[j].startswith("#EXTINF:"):
            j += 1
        # j = grubun bitis yeri
        insert_pos = j
        for e in yeniler:
            lines = e.strip().splitlines()
            for k, ln in enumerate(lines):
                final_lines.insert(insert_pos + k, ln)
            insert_pos += len(lines)
        return True

    _grubun_sonuna_ekle(BEIN_GROUP, yeni_bein)
    _grubun_sonuna_ekle(SPORTS_GROUP, yeni_sports)
    _grubun_sonuna_ekle(ULUSAL_GROUP, yeni_ulusal)

    # --- GUVENLIK: mirt.m3u deneme dosyasi icin 100 satir kilidi KALDIRILDI ---
    # Sadece kuculme varsa durdur. Yoksa / kucukse ilk olusumda yaz.
    if old_lines and len(final_lines) < len(old_lines) * 0.5:
        print(f"DURDURULDU: Yeni liste eski listenin yarisindan kucuk. Yazilmadi.")
        return

    try:
        if os.path.exists(OUTPUT_FILENAME):
            shutil.copy(OUTPUT_FILENAME, OUTPUT_FILENAME + ".bak")
            print(f"Yedek alindi: {OUTPUT_FILENAME}.bak")
    except Exception as e:
        print(f"Yedek alinamadi: {e}")

    try:
        with open(OUTPUT_FILENAME, "w", encoding="utf-8") as f:
            f.write(old_header + "\n")
            f.write("\n".join(final_lines))
            f.write("\n")
        print("\n========================================")
        print("BASARILI")
        print(f"Kanal sayisi: {len(channels_result)}")
        print(f"Dosya: {OUTPUT_FILENAME}")
        print("Gruplar silinmedi, sadece yeni kanallar ilave / ayni yerde guncellendi.")
        print("EPG header aynen korundu.")
        print("========================================")
    except IOError as e:
        print(f"\nDosya yazma hatasi: {e}")

if __name__ == "__main__":
    main()
