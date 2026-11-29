okimport requests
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
ULUSAL_GROUP = "🟨◆  ULUSALᴴᴰ ⭕"
LOGO = "https://i.imgur.com/OqdfQmw.png"
BASE_PATTERN = "https://mahsunsports{}.xyz"

channels = [
    ("androstreamlivebiraz1", " 【entity-beIN SPORTS¦canonical_name=beIN】 1ᴴᴰ Mahsun ⭕"),
    ("androstreamlivebs1", " 【entity-beIN SPORTS¦canonical_name=beIN】 1 Mahsun ⭕"),
    ("androstreamlivebs2", " 【entity-beIN SPORTS¦canonical_name=beIN】 2 Mahsun ⭕"),
    ("androstreamlivebs3", " 【entity-beIN SPORTS¦canonical_name=beIN】 3 Mahsun ⭕"),
    ("androstreamlivebs4", " 【entity-beIN SPORTS¦canonical_name=beIN】 4 Mahsun ⭕"),
    ("androstreamlivebs5", " 【entity-beIN SPORTS¦canonical_name=beIN】 5 Mahsun ⭕"),
    ("androstreamlivebsm1", " 【entity-beIN SPORTS¦canonical_name=beIN】 Max 1 Mahsun ⭕"),
    ("androstreamlivebsm2", " 【entity-beIN SPORTS¦canonical_name=beIN】 Max 2 Mahsun ⭕"),
    ("androstreamlivess1", "S SPORTS 1 Mahsun ⭕"),
    ("androstreamlivess2", "S SPORTS 2 Mahsun ⭕"),
    ("androstreamlivets", "Tivibu SPOR Mahsun ⭕"),
    ("androstreamlivets1", "Tivibu SPOR 1 Mahsun ⭕"),
    ("androstreamlivets2", "Tivibu Sport 2 Mahsun ⭕"),
    ("androstreamlivets3", "Tivibu Sport 3 Mahsun ⭕"),
    ("androstreamlivets4", "Tivibu Sport 4 Mahsun ⭕"),
    ("androstreamlivesm1", "Smart Sport 1 Mahsun ⭕"),
    ("androstreamlivesm2", "Smart Sport 2 Mahsun ⭕"),
    ("androstreamlivees1", "Euro Sport 1 Mahsun ⭕"),
    ("androstreamlivees2", "Euro Sport 2 Mahsun ⭕"),
    ("androstreamlivetb", " Tabii Mahsun ⭕"),
    ("androstreamlivetb1", "Tabii 1 Mahsun ⭕"),
    ("androstreamlivetb2", "Tabii 2 Mahsun ⭕"),
    ("androstreamlivetb3", "Tabii 3 Mahsun ⭕"),
    ("androstreamlivetb4", "Tabii 4 Mahsun ⭕"),
    ("androstreamlivetb5", "Tabii 5 Mahsun ⭕"),
    ("androstreamlivetb6", "Tabii 6 Mahsun ⭕"),
    ("androstreamlivetb7", "Tabii 7 Mahsun ⭕"),
    ("androstreamlivetb8", "Tabii 8 Mahsun ⭕"),
    ("androstreamliveexn", " beIN 1ˢᴰ Mahsun ⭕"),
    ("androstreamliveexn1", "beIN 1ᴴᴰ Mahsun ⭕"),
    ("androstreamliveexn2", "DAZN 1 Mahsun ⭕"),
    ("androstreamliveexn3", "S SPORT+ Mahsun ⭕"),
    ("androstreamliveexn4", "S SPORT + Mahsun ⭕"),
    ("androstreamliveexn5", "S SPORT + Mahsun ⭕"),
    ("androstreamliveexn6", "S SPORT 2 Mahsun ⭕"),
    ("androstreamliveexn7", "AZ TV Mahsun ⭕"),
    ("androstreamliveatv", "ATV Mahsun ⭕"),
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

# --- YARDIMCI: Grup karsilastirmada bosluk / emoji / sembol farkini yok say ---
def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def _grup_of(line):
    m = re.search(r'group-title="([^"]*)"', line)
    return m.group(1) if m else ""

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

    if old_lines and old_lines[0].startswith("#EXTM3U"):
        old_header = old_lines[0]
        final_lines = list(old_lines[1:])
    else:
        old_header = "#EXTM3U"
        final_lines = list(old_lines)

    old_urls = set(L.strip() for L in old_lines if L.strip().startswith("http"))

    def _rebuild_index():
        m = {}
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and "," in L:
                nm = L.split(",", 1)[-1].strip().lower()
                if "mahsun" in nm and nm not in m:
                    m[nm] = idx
        return m

    def _url_sahibi_extinf(url):
        # URL satirini bul, ustundeki EXTINF'i dondur
        for idx, L in enumerate(final_lines):
            if L.strip() == url:
                j = idx - 1
                while j >= 0 and not final_lines[j].startswith("#EXTINF:"):
                    j -= 1
                if j >= 0:
                    return j
        return -1

    def _blok_tasi(extinf_idx, hedef_grup):
        # Blok: EXTINF + altindaki satirlar (sonraki EXTINF'e kadar)
        j = extinf_idx + 1
        end = j
        while end < len(final_lines) and not final_lines[end].startswith("#EXTINF:"):
            end += 1
        blok = final_lines[extinf_idx:end]
        del final_lines[extinf_idx:end]
        # Hedef grubun sonunu bul (normalize ederek)
        last = -1
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and _norm(_grup_of(L)) == _norm(hedef_grup):
                last = idx
        if last == -1:
            final_lines.extend(blok)
            return
        j2 = last + 1
        while j2 < len(final_lines) and not final_lines[j2].startswith("#EXTINF:"):
            j2 += 1
        for k, ln in enumerate(blok):
            final_lines.insert(j2 + k, ln)

    def _ayni_yerde_guncelle_veya_ekle(results, hedef_grup):
        yeniler = []
        for entry in results:
            parts = entry.strip().splitlines()
            if not parts:
                continue
            url = parts[-1].strip()
            name = parts[0].split(",", 1)[-1].strip().lower() if "," in parts[0] else ""
            if not name or "mahsun" not in name:
                continue
            idx_map = _rebuild_index()
            if name in idx_map:
                idx = idx_map[name]
                if "mahsun" not in final_lines[idx].lower():
                    continue
                j = idx + 1
                end = j
                while end < len(final_lines) and not final_lines[end].startswith("#EXTINF:"):
                    end += 1
                yeni_blok = [final_lines[idx]]
                for p in parts:
                    if p.startswith("#EXTVLCOPT"):
                        yeni_blok.append(p)
                yeni_blok.append(url)
                final_lines[idx:end] = yeni_blok
                # Grubu dogru mu? Yanlissa duzelt, tasima sonraki adimda
                # EXTINF'deki group-title'i hedef grupla degistir (sadece bu kanal)
                if _norm(_grup_of(final_lines[idx])) != _norm(hedef_grup):
                    final_lines[idx] = re.sub(
                        r'group-title="[^"]*"',
                        f'group-title="{hedef_grup}"',
                        final_lines[idx]
                    )
                    print(f"[GRUP DUZELTILDI] {name} -> {hedef_grup}")
                    # Yanlis gruptaysa dogru grubun sonuna tasi
                    _blok_tasi(idx, hedef_grup)
                print(f"[GUNCELLENDI - AYNI YERDE] {name}")
                continue
            # Isim bulunamadi ama URL baska isimle / baska grupta var
            if url in old_urls:
                u_idx = _url_sahibi_extinf(url)
                if u_idx != -1 and "mahsun" in final_lines[u_idx].lower():
                    # Ismi ve grubunu duzelt, URL ayni kalir
                    eski_isim = final_lines[u_idx].split(",", 1)[-1].strip()
                    # EXTINF ismini yeni isimle degistir
                    final_lines[u_idx] = final_lines[u_idx].rsplit(",", 1)[0] + "," + parts[0].split(",", 1)[-1].strip()
                    # Referrer guncelle
                    k = u_idx + 1
                    while k < len(final_lines) and not final_lines[k].startswith("#EXTINF:"):
                        if final_lines[k].startswith("#EXTVLCOPT"):
                            for p in parts:
                                if p.startswith("#EXTVLCOPT"):
                                    final_lines[k] = p
                        k += 1
                    if _norm(_grup_of(final_lines[u_idx])) != _norm(hedef_grup):
                        final_lines[u_idx] = re.sub(
                            r'group-title="[^"]*"',
                            f'group-title="{hedef_grup}"',
                            final_lines[u_idx]
                        )
                        _blok_tasi(u_idx, hedef_grup)
                        print(f"[TASINDI - URL'DEN BULUNDU] {eski_isim} -> {name} / {hedef_grup}")
                    else:
                        print(f"[GUNCELLENDI - URL'DEN BULUNDU] {name}")
                    continue
                print(f"[ATLANDI - URL VAR, BASKASININ] {name}")
                continue
            old_urls.add(url)
            yeniler.append(entry)
        return yeniler

    yeni_bein = _ayni_yerde_guncelle_veya_ekle(bein_results, BEIN_GROUP)
    yeni_sports = _ayni_yerde_guncelle_veya_ekle(sports_results, SPORTS_GROUP)
    yeni_ulusal = _ayni_yerde_guncelle_veya_ekle(ulusal_results, ULUSAL_GROUP)

    print(f"beIN: {len(yeni_bein)} yeni eklenecek")
    print(f"SPORTS: {len(yeni_sports)} yeni eklenecek")
    print(f"ULUSAL: {len(yeni_ulusal)} yeni eklenecek")

    def _grubun_sonuna_ekle(grup, yeniler):
        if not yeniler:
            return False
        # Normalize ederek bul: bosluk / emoji farki onemli degil
        last_extinf = -1
        for idx, L in enumerate(final_lines):
            if L.startswith("#EXTINF:") and _norm(_grup_of(L)) == _norm(grup):
                last_extinf = idx
        if last_extinf == -1:
            for e in yeniler:
                for ln in e.strip().splitlines():
                    final_lines.append(ln)
            print(f"Not: {grup} grubu bulunamadi, en sona eklendi.")
            return True
        j = last_extinf + 1
        while j < len(final_lines) and not final_lines[j].startswith("#EXTINF:"):
            j += 1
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

    if not old_lines:
        print("DURDURULDU: mirti68.m3u bulunamadi / bos. Yazilmadi.")
        return
    if len(old_lines) < 100:
        print(f"DURDURULDU: Eski liste cok kucuk ({len(old_lines)} satir). Yazilmadi.")
        return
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
            f.write(old_header + "\n")
            f.write("\n".join(final_lines))
            f.write("\n")
        print("\n========================================")
        print("BASARILI")
        print(f"Kanal sayisi: {len(channels_result)}")
        print(f"Dosya: {OUTPUT_FILENAME}")
        print("Diger kanallara dokunulmadi, sadece Mahsun kanallari guncellendi / tasindi / eklendi.")
        print("========================================")
    except IOError as e:
        print(f"\nDosya yazma hatasi: {e}")

if __name__ == "__main__":
    main()
