from playwright.sync_api import sync_playwright
import re
import os
import codecs
import shutil

OUTPUT_FILE = "mirti68_ekstra.m3u"
GROUP = "🟨◆  ULUSAL"

# ==================================================
# MIRTI68 EKSTRA OTOMATIK GUNCELLEYICI - KOMPLE v4
# DOSYA YOKSA OLUSTURUR
# SADECE MARKER'LI KAYDA DOKUNUR
# MARKER'SIZ KANALA ASLA DOKUNMAZ
# AYNI URL'LI KANALI SILMEZ
# MC TV + A2TV + BEYAZ TV DUZELTMESI DAHIL
# ==================================================

CHANNELS = {
    "MC TV ⭕": {
        "page": "https://mctv.live/",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/mctv.png",
        "keyword": "mceu",
        "domains": ["jetstre.am", "mceu", "mc2"],
        "marker": "# MIRTI68_EKSTRA_MCTV_AUTO"
    },
    "DMAX ⭕": {
        "page": "https://www.dmax.com.tr/canli-izle",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/dmax.png",
        "keyword": "DMAX",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_DMAX_AUTO"
    },
    "TLC ⭕": {
        "page": "https://www.tlctv.com.tr/canli-izle",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tlc.png",
        "keyword": " 【entity-tlc¦canonical_name=TLC】",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_TLC_AUTO"
    },
    "BI KANAL ⭕": {
        "page": "https://www.bikanal.com/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bikanal.png",
        "keyword": "bikanal",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_BIKANAL_AUTO"
    },
    "TYT TURK ⭕": {
        "page": "https://tytturk.com/",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tytturk.png",
        "keyword": "tyt",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_TYTTURK_AUTO"
    },
    " SHOWMAX ⭕": {
        "page": "https://www.showmax.com.tr/canliyayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/showmax.png",
        "keyword": "showmax",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_SHOWMAX_AUTO"
    },
    "GZT TV ⭕": {
        "page": "https://gzttv.tr/",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/gzt.png",
        "keyword": "gzt",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_GZTTV_AUTO"
    },
    "A2 TV ⭕": {
        "page": "https://www.atv.com.tr/a2tv/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/a2.png",
        "keyword": "a2tv",
        "domains": ["daioncdn.net", "trkvz", "a2tv"],
        "marker": "# MIRTI68_EKSTRA_A2TV_AUTO"
    },
    "BEYAZ TV ⭕": {
        "page": "https://m.beyaztv.com.tr/canli-yayin/",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/beyaztv.png",
        "keyword": "beyaztv",
        "domains": ["daioncdn.net", "beyaztv"],
        "marker": "# MIRTI68_EKSTRA_BEYAZTV_AUTO"
    },
    "TV8 BUCUK ⭕": {
        "page": "https://img.tv8bucuk.com/tv8-5-canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv8bucuk.png",
        "keyword": "tv8",
        "domains": [],
        "marker": "# MIRTI68_EKSTRA_TV8BUCUK_AUTO"
    },
}

def temizle(text):
    return re.sub(r'\s+', ' ', text or '').strip()

def normalize_marker(text):
    return re.sub(r'\s+', '', (text or '').strip().upper())

def extinf_satiri(line):
    return line.lstrip().startswith("#EXTINF:")

def marker_satiri(line):
    return line.strip().startswith("# MIRTI68_")

def url_satiri(line):
    return line.strip().startswith(("http://", "https://"))

def grup_ulusal_mi(group_title):
    temiz = re.sub(r'[^A-Za-z0-9]', '', group_title or '').upper()
    return "ULUSAL" in temiz

def grup_bul(record):
    for line in record:
        if extinf_satiri(line):
            match = re.search(r'group-title="([^"]*)"', line)
            if match:
                return match.group(1)
    return ""

def isim_bul(record):
    for line in record:
        if extinf_satiri(line):
            if "," in line:
                return temizle(line.rsplit(",", 1)[-1])
            m = re.search(r'tvg-name="([^"]*)"', line)
            if m:
                return temizle(m.group(1))
    return ""

def marker_bul(record):
    for line in record:
        if marker_satiri(line):
            return line.strip()
    return None

def kayit_sayisi(records):
    return sum(1 for record in records if any(extinf_satiri(line) for line in record))

# ==================================================
# DOSYA OKUMA - YOKSA OLUSTURUR
# ==================================================

def dosyayi_oku():
    if not os.path.exists(OUTPUT_FILE):
        print(f"[BILGI] {OUTPUT_FILE} yok, yeni olusturulacak.")
        baslik = ['#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"']
        return (baslik, [], "utf-8", "\n")

    with open(OUTPUT_FILE, "rb") as f:
        raw = f.read()

    bom = raw.startswith(codecs.BOM_UTF8)
    metin = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()

    ilk_kayit = next(
        (i for i, line in enumerate(satirlar) if extinf_satiri(line) or marker_satiri(line)),
        len(satirlar)
    )
    baslik = satirlar[:ilk_kayit]
    govde = satirlar[ilk_kayit:]

    records = []
    current = []

    for line in govde:
        is_marker = marker_satiri(line)
        is_extinf = extinf_satiri(line)

        if is_marker:
            onceki_yayin_var = any(url_satiri(x) for x in current)
            onceki_extinf_var = any(extinf_satiri(x) for x in current)
            if current and onceki_extinf_var and onceki_yayin_var:
                records.append(current)
                current = []
            current.append(line)
            continue

        if is_extinf:
            onceki_extinf_var = any(extinf_satiri(x) for x in current)
            if current and onceki_extinf_var:
                records.append(current)
                current = []
            current.append(line)
            continue

        current.append(line)

    if current:
        records.append(current)

    if not any(x.lstrip().startswith("#EXTM3U") for x in baslik):
        raise ValueError("M3U basligi bulunamadi!")

    return (baslik, records, "utf-8-sig" if bom else "utf-8", newline)

# ==================================================
# ESKI KAYIT - SADECE MARKER ILE
# ==================================================

def eski_kayit_bul(records, marker):
    hedef = normalize_marker(marker)
    for record in records:
        m = marker_bul(record)
        if m and normalize_marker(m) == hedef:
            return record
    return None

def eski_url_bul(records, marker):
    record = eski_kayit_bul(records, marker)
    if not record:
        return None
    for line in reversed(record):
        if url_satiri(line):
            return line.strip()
    return None

# ==================================================
# PLAYWRIGHT YAYIN BULMA - IFRAME + DOMAIN DESTEKLİ
# ==================================================

def get_link(page_url, keyword, domains=None):
    domains = domains or []
    domains_lower = [d.lower() for d in domains]
    found = []
    keyword_lower = keyword.lower()

    def kabul_mu(url):
        u = url.lower()
        if keyword_lower in u:
            return True
        if "daioncdn.net" in u or "ercdn.net" in u:
            return True
        if any(d in u for d in domains_lower):
            return True
        return False

    def ekle(url):
        if url and kabul_mu(url) and url not in found:
            print(f"  [BULUNDU] {url[:150]}...")
            found.append(url)

    def on_dialog(dialog):
        urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', dialog.message)
        for u in urls:
            ekle(u)
        try:
            dialog.accept()
        except Exception:
            pass

    def on_response(response):
        url = response.url
        if ".m3u8" not in url.lower():
            return
        ekle(url)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
        )
        page.on("dialog", on_dialog)
        page.on("response", on_response)
        print(f"[*] {keyword} -> {page_url}")
        try:
            page.goto(page_url, timeout=60000, wait_until="domcontentloaded")
            page.wait_for_timeout(5000)

            try:
                frames = page.frames
                print(f"  [FRAME] {len(frames)} frame bulundu")
                for fr in frames:
                    try:
                        content = fr.content()
                        urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', content)
                        for url in urls:
                            ekle(url)
                        src = fr.url or ""
                        if ".m3u8" in src:
                            ekle(src)
                    except Exception:
                        continue
            except Exception as e:
                print(f"  [FRAME HATA] {e}")

            for selector in ["video", "button", ".play-button", ".vjs-big-play-button", "[class*=play]", ".atv-player", ".ciner-player", ".player", "#player"]:
                try:
                    page.click(selector, timeout=1200)
                    page.wait_for_timeout(1500)
                except Exception:
                    pass
                try:
                    for fr in page.frames:
                        try:
                            fr.click(selector, timeout=800)
                        except Exception:
                            pass
                except Exception:
                    pass

            page.wait_for_timeout(8000)

            try:
                for fr in page.frames:
                    try:
                        content = fr.content()
                        urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', content)
                        for url in urls:
                            ekle(url)
                    except Exception:
                        continue
            except Exception:
                pass

            try:
                iframes = page.eval_on_selector_all("iframe", "els => els.map(e => e.src)")
                for src in iframes:
                    if src:
                        print(f"  [IFRAME SRC] {src[:150]}")
            except Exception:
                pass

        except Exception as e:
            print(f"  [!] Hata: {e}")
        finally:
            browser.close()

    # Secim onceligi
    for url in found:
        if "beyaztv" in url.lower():
            return url
    for url in found:
        if "a2tv" in url.lower():
            return url
    for url in found:
        if "mc2" in url.lower() or "mceu" in url.lower():
            return url
    for url in found:
        if keyword_lower in url.lower() and "daioncdn.net" in url.lower():
            return url
    for url in found:
        if "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
            return url
    return found[0] if found else None

# ==================================================
# EXTINF GUNCELLE
# ==================================================

def extinf_hazirla(name, info, eski_extinf):
    logo = info["logo"]
    if eski_extinf:
        extinf = eski_extinf.strip()
        if 'tvg-logo="' in extinf:
            extinf = re.sub(r'tvg-logo="[^"]*"', f'tvg-logo="{logo}"', extinf)
        else:
            extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-logo="{logo}"', 1)
        if 'group-title="' in extinf:
            extinf = re.sub(r'group-title="[^"]*"', f'group-title="{GROUP}"', extinf)
        else:
            extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{GROUP}"', 1)
        if "," in extinf:
            bas, _ = extinf.rsplit(",", 1)
            extinf = bas + "," + temizle(name)
        return extinf

    display_name = temizle(name)
    return f'#EXTINF:-1 tvg-name="{display_name}" tvg-logo="{logo}" group-title="{GROUP}",{display_name}'

def yeni_kayit_olustur(name, info, url, eski_record=None):
    eski_extinf = None
    extra_options = []
    if eski_record:
        for line in eski_record:
            if extinf_satiri(line):
                eski_extinf = line
            elif line.startswith(("#EXTVLCOPT:", "#KODIPROP:")):
                extra_options.append(line)

    extinf = extinf_hazirla(name, info, eski_extinf)
    record = [info["marker"], extinf]
    record.extend(extra_options)
    record.append(url)
    return record

# ==================================================
# ANA GUNCELLEME
# ==================================================

def main():
    print("=" * 55)
    print(" MIRTI68 EKSTRA OTOMATIK GUNCELLEYICI")
    print(" SADECE MARKER'LI KAYIT GUNCELLENIR")
    print("=" * 55)

    baslik, records, encoding, newline = dosyayi_oku()
    eski_toplam = kayit_sayisi(records)
    print(f"[BILGI] Mevcut kayit: {eski_toplam}")
    print(f"[BILGI] Hedef dosya: {OUTPUT_FILE}")
    print(f"[BILGI] Hedef grup: {GROUP}")

    # 1. YAYINLARI BUL
    results = {}
    for name, info in CHANNELS.items():
        print("\n" + "-" * 45)
        print(f"KANAL: {name}")
        url = get_link(info["page"], info["keyword"], info.get("domains")) if not info.get("direct") else info["direct"]
        if not url:
            url = eski_url_bul(records, info["marker"])
            if url:
                print("[ESKI YAYIN KORUNDU]")
            else:
                print("[YAYIN BULUNAMADI] Yeni kayit eklenmeyecek, mevcutlara dokunulmayacak")
                continue
        else:
            print(f"[YAYIN BULUNDU] {url[:100]}")
        results[name] = url

    if not results:
        print("\nHICBIR YAYIN BULUNAMADI. DOSYAYA DOKUNULMADI.")
        return

    # 2. YENI OTOMATIK KAYITLARI HAZIRLA
    yeni_kayitlar = []
    aktif_markerlar = set()
    for name, info in CHANNELS.items():
        if name not in results:
            continue
        aktif_markerlar.add(normalize_marker(info["marker"]))
        eski_record = eski_kayit_bul(records, info["marker"])
        yeni_kayitlar.append(yeni_kayit_olustur(name, info, results[name], eski_record))

    # 3. SADECE MARKER'LI ESKI KAYITLARI CIKAR
    korunacak_kayitlar = []
    silinen_otomatik = 0
    silinen_extinf = 0
    for record in records:
        m = marker_bul(record)
        if m and normalize_marker(m) in aktif_markerlar:
            silinen_otomatik += 1
            if any(extinf_satiri(line) for line in record):
                silinen_extinf += 1
            print(f"[OTOMATIK KAYIT YENILENECEK] {m} - {isim_bul(record)}")
            continue
        korunacak_kayitlar.append(record)

    # 4. ILK ULUSAL KAYDIN YERINI BUL
    ulusal_index = None
    for i, record in enumerate(korunacak_kayitlar):
        if grup_ulusal_mi(grup_bul(record)):
            ulusal_index = i
            break

    # 5. OTOMATIK KANALLARI YERLESTIR
    if ulusal_index is None:
        print("\n[BILGI] ULUSAL grubu bulunamadi, kanallar sona eklenecek.")
        son_records = korunacak_kayitlar + yeni_kayitlar
    else:
        son_records = korunacak_kayitlar[:ulusal_index] + yeni_kayitlar + korunacak_kayitlar[ulusal_index:]

    # 6. GUVENLIK KONTROLU
    yeni_toplam = kayit_sayisi(son_records)
    beklenen = eski_toplam - silinen_extinf + len(yeni_kayitlar)
    print("\n[GUVENLIK KONTROLU]")
    print(f"Eski toplam          : {eski_toplam}")
    print(f"Silinen marker'li     : {silinen_extinf}")
    print(f"Yeni otomatik        : {len(yeni_kayitlar)}")
    print(f"Beklenen toplam      : {beklenen}")
    print(f"Hazirlanan toplam    : {yeni_toplam}")

    if yeni_toplam != beklenen:
        print("\n[GUVENLIK HATASI] Sayi tutmadi. DOSYAYA DOKUNULMADI.")
        return

    # 7. YEDEK AL - dosya ilk kez olusuyorsa yedek yok, devam et
    backup_file = OUTPUT_FILE + ".bak"
    if os.path.exists(OUTPUT_FILE):
        try:
            shutil.copy2(OUTPUT_FILE, backup_file)
            print(f"\n[YEDEK ALINDI] {backup_file}")
        except Exception as e:
            print(f"\n[YEDEK HATASI] {e}. DOSYAYA DOKUNULMADI.")
            return
    else:
        print(f"\n[BILGI] Ilk olusturma, yedek alinmadi.")

    # 8. GECICI DOSYAYA YAZ VE KONTROL ET
    temp_file = OUTPUT_FILE + ".tmp"
    try:
        sonuc = list(baslik)
        for record in son_records:
            sonuc.extend(record)
        yeni_metin = newline.join(sonuc) + newline
        with open(temp_file, "w", encoding=encoding, newline="") as f:
            f.write(yeni_metin)
        with open(temp_file, "r", encoding="utf-8-sig") as f:
            kontrol = f.read()
        gercek_sayi = sum(1 for line in kontrol.splitlines() if extinf_satiri(line))
        if gercek_sayi != yeni_toplam:
            raise ValueError(f"Kanal sayisi uyusmuyor! Hazirlanan: {yeni_toplam}, Dosyadaki: {gercek_sayi}")
        if not kontrol.startswith("#EXTM3U"):
            raise ValueError("M3U basligi kontrolu basarisiz.")
        os.replace(temp_file, OUTPUT_FILE)
    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"\n[DOSYA YAZMA HATASI] {e}. Orijinal dosya korunuyor.")
        return

    print("\n" + "=" * 55)
    print("          GUNCELLEME TAMAMLANDI")
    print("=" * 55)
    print(f"Onceki toplam kanal    : {eski_toplam}")
    print(f"Yeni toplam kanal      : {gercek_sayi}")
    print(f"Yenilenen marker'li    : {silinen_otomatik}")
    print(f"Korunan diger kayit    : {len(korunacak_kayitlar)}")
    print(f"GRUP: {GROUP} - OTOMATIK KANALLAR ILK SIRADA")
    print(f"DOSYA : {OUTPUT_FILE} / YEDEK : {backup_file}")
    print("=" * 55)

if __name__ == "__main__":
    main()
