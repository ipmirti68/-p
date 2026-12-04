
from playwright.sync_api import sync_playwright
import re
import os
import codecs
import shutil

OUTPUT_FILE = "mirti68.m3u"
GROUP = "🟨◆  ULUSAL"

# ==================================================
# MIRTI68 ULUSAL OTOMATIK GUNCELLEYICI
# MEVCUT KANALLARI SILMEZ
# OTOMATIK KANALLARI ILK SIRAYA YERLESTIRIR
# ==================================================

CHANNELS = {
    "TRT 1 ": {
        "page": "",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/trt1.png",
        "keyword": "TRT 1",
        "marker": "# MIRTI68_TRT1_AUTO",
        "direct": "https://tv-trt1.medya.trt.com.tr/master.m3u8"
    },
    "ATV": {
        "page": "",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/atv.png",
        "keyword": "ATV.tr",
        "marker": "# MIRTI68_ATV_AUTO",
        "direct": "https://raw.githubusercontent.com/yaskar661-lgtm/stream/refs/heads/main/trkvz/atv.m3u8"
    },
    "SHOW  ⭕": {
        "page": "https://www.showtv.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/show.png",
        "keyword": "Show Tv",
        "marker": "# MIRTI68_SHOWTV_AUTO"
    },
    "KANAL D ⭕": {
        "page": "https://www.kanald.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/kanald.png",
        "keyword": "kanal d HD.tr",
        "marker": "# MIRTI68_KANALD_AUTO"
    },
    "STAR  ⭕": {
        "page": "https://www.startv.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/star.png",
        "keyword": "Star TV",
        "marker": "# MIRTI68_STARTV_AUTO"
    },
    "NOW ⭕": {
        "page": "https://www.nowtv.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/nowtv.png",
        "keyword": "fox.tr",
        "marker": "# MIRTI68_NOWTV_AUTO"
    },
    "KANAL 7 ⭕": {
        "page": "https://www.kanal7.com/canli-izle",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/kanal7.png",
        "keyword": "KANAL 7.tr",
        "marker": "# MIRTI68_KANAL7_AUTO"
    },
    "TV8 ⭕": {
        "page": "https://www.tv8.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv8.png",
        "keyword": "TV8",
        "marker": "# MIRTI68_TV8_AUTO"
    },
    "360 ⭕": {
        "page": "https://www.tv360.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/360.png",
        "keyword": "360.tr",
        "marker": "# MIRTI68_360_AUTO"
    },
    "TV 4 ⭕": {
        "page": "https://www.tv4.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv4.png",
        "keyword": "TV4.tr",
        "marker": "# MIRTI68_TV4_AUTO"
    },
    "TV 2 ⭕": {
        "page": "https://www.tv2.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv2.png",
        "keyword": "TV2.tr",
        "marker": "# MIRTI68_TV2_AUTO"
    }
}


# ==================================================
# YARDIMCI FONKSIYONLAR
# ==================================================

def temizle(text):
    return re.sub(r'\s+', ' ', text or '').strip()


def grup_ulusal_mi(group_title):
    temiz = re.sub(
        r'[^A-Za-z0-9]',
        '',
        group_title or ''
    ).upper()

    return "ULUSAL" in temiz


def grup_bul(record):
    for line in record:
        if line.startswith("#EXTINF:"):
            match = re.search(
                r'group-title="([^"]*)"',
                line
            )

            if match:
                return match.group(1)

    return ""


def marker_bul(record):
    for line in record:
        if line.strip().startswith("# MIRTI68_"):
            return line.strip()

    return None


def kayit_sayisi(records):
    return sum(
        1 for record in records
        if any(line.startswith("#EXTINF:") for line in record)
    )


# ==================================================
# DOSYA OKUMA
# MARKER VE EXTINF AYNI KAYITTA TUTULUR
# ==================================================

def dosyayi_oku():

    if not os.path.exists(OUTPUT_FILE):
        raise FileNotFoundError(
            f"{OUTPUT_FILE} bulunamadı!"
        )

    with open(OUTPUT_FILE, "rb") as f:
        raw = f.read()

    bom = raw.startswith(codecs.BOM_UTF8)

    metin = raw.decode("utf-8-sig")

    newline = "\r\n" if "\r\n" in metin else "\n"

    satirlar = metin.splitlines()

    ilk_kayit = next(
        (
            i for i, line in enumerate(satirlar)
            if line.startswith("#EXTINF:")
            or line.strip().startswith("# MIRTI68_")
        ),
        len(satirlar)
    )

    baslik = satirlar[:ilk_kayit]
    govde = satirlar[ilk_kayit:]

    records = []
    current = []

    for line in govde:

        is_marker = line.strip().startswith("# MIRTI68_")
        is_extinf = line.startswith("#EXTINF:")

        if is_marker:

            # Önceki kayıtta EXTINF ve yayın adresi varsa
            # yeni marker yeni kaydın başlangıcıdır.
            onceki_yayin_var = any(
                x.startswith(("http://", "https://"))
                for x in current
            )

            onceki_extinf_var = any(
                x.startswith("#EXTINF:")
                for x in current
            )

            if current and onceki_extinf_var and onceki_yayin_var:
                records.append(current)
                current = []

            current.append(line)
            continue

        if is_extinf:

            # Önceki kayıtta EXTINF varsa yeni kayıt başlar.
            onceki_extinf_var = any(
                x.startswith("#EXTINF:")
                for x in current
            )

            if current and onceki_extinf_var:
                records.append(current)
                current = []

            current.append(line)
            continue

        current.append(line)

    if current:
        records.append(current)

    # Başlık kontrolü
    if not any(x.startswith("#EXTM3U") for x in baslik):
        raise ValueError("M3U başlığı bulunamadı!")

    return (
        baslik,
        records,
        "utf-8-sig" if bom else "utf-8",
        newline
    )


# ==================================================
# ESKI OTOMATIK KANALLARI BUL
# ==================================================

def eski_kayit_bul(records, marker):

    for record in records:

        if marker_bul(record) == marker:
            return record

    return None


def eski_url_bul(records, marker):

    record = eski_kayit_bul(records, marker)

    if not record:
        return None

    for line in reversed(record):

        if line.startswith(("http://", "https://")):
            return line.strip()

    return None


# ==================================================
# PLAYWRIGHT YAYIN BULMA
# ==================================================

def get_link(page_url, keyword):

    found = []

    keyword_lower = keyword.lower()

    def on_dialog(dialog):

        urls = re.findall(
            r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*',
            dialog.message
        )

        found.extend(urls)

        try:
            dialog.accept()
        except Exception:
            pass

    def on_response(response):

        url = response.url

        if ".m3u8" not in url.lower():
            return

        if (
            keyword_lower in url.lower()
            or "daioncdn.net" in url.lower()
            or "ercdn.net" in url.lower()
        ):

            if url not in found:
                print(f"  [NETWORK] {url[:120]}...")
                found.append(url)

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
            )
        )

        page.on("dialog", on_dialog)
        page.on("response", on_response)

        print(f"[*] {keyword} -> {page_url}")

        try:

            page.goto(
                page_url,
                timeout=45000,
                wait_until="domcontentloaded"
            )

            page.wait_for_timeout(7000)

            try:

                content = page.content()

                urls = re.findall(
                    r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*',
                    content
                )

                for url in urls:

                    if (
                        keyword_lower in url.lower()
                        or "daioncdn.net" in url.lower()
                        or "ercdn.net" in url.lower()
                    ):

                        if url not in found:
                            found.append(url)

            except Exception:
                pass

            for selector in [
                "button",
                ".play-button",
                ".vjs-big-play-button",
                "[class*=play]",
                ".atv-player",
                ".ciner-player"
            ]:

                try:
                    page.click(selector, timeout=1200)
                    page.wait_for_timeout(1500)

                except Exception:
                    pass

            page.wait_for_timeout(8000)

        except Exception as e:
            print(f"  [!] Hata: {e}")

        finally:
            browser.close()

    for url in found:

        if (
            keyword_lower in url.lower()
            and "daioncdn.net" in url.lower()
        ):
            return url

    for url in found:

        if (
            "daioncdn.net" in url.lower()
            or "ercdn.net" in url.lower()
        ):
            return url

    return found[0] if found else None


# ==================================================
# EXTINF GUNCELLE
# ==================================================

def extinf_hazirla(name, info, eski_extinf):

    logo = info["logo"]

    if eski_extinf:

        extinf = eski_extinf

        if 'tvg-logo="' in extinf:

            extinf = re.sub(
                r'tvg-logo="[^"]*"',
                lambda m: f'tvg-logo="{logo}"',
                extinf
            )

        else:

            extinf = extinf.replace(
                "#EXTINF:-1",
                f'#EXTINF:-1 tvg-logo="{logo}"',
                1
            )

        if 'group-title="' in extinf:

            extinf = re.sub(
                r'group-title="[^"]*"',
                lambda m: f'group-title="{GROUP}"',
                extinf
            )

        else:

            extinf = extinf.replace(
                "#EXTINF:-1",
                f'#EXTINF:-1 group-title="{GROUP}"',
                1
            )

        return extinf

    display_name = temizle(name)

    return (
        f'#EXTINF:-1 '
        f'tvg-name="{display_name}" '
        f'tvg-logo="{logo}" '
        f'group-title="{GROUP}",'
        f'{display_name}'
    )


# ==================================================
# OTOMATIK KAYIT OLUSTUR
# ==================================================

def yeni_kayit_olustur(
    name,
    info,
    url,
    eski_record=None
):

    eski_extinf = None
    extra_options = []

    if eski_record:

        for line in eski_record:

            if line.startswith("#EXTINF:"):
                eski_extinf = line

            elif line.startswith(
                ("#EXTVLCOPT:", "#KODIPROP:")
            ):
                extra_options.append(line)

    extinf = extinf_hazirla(
        name,
        info,
        eski_extinf
    )

    record = [
        info["marker"],
        extinf
    ]

    record.extend(extra_options)
    record.append(url)

    return record


# ==================================================
# ANA GUNCELLEME
# ==================================================

def main():

    print("=" * 55)
    print(" MIRTI68 ULUSAL OTOMATIK GUNCELLEYICI")
    print(" ILK SIRAYA EKLEME - GUVENLI SURUM")
    print("=" * 55)

    baslik, records, encoding, newline = dosyayi_oku()

    print(f"[BILGI] Mevcut kayit: {kayit_sayisi(records)}")
    print(f"[BILGI] Hedef grup: {GROUP}")
    print("[BILGI] Ekleme yeri: ULUSAL grubunun ILK SIRASI")

    # ==================================================
    # 1. YAYINLARI BUL
    # ==================================================

    results = {}

    for name, info in CHANNELS.items():

        print("\n" + "-" * 45)
        print(f"KANAL: {name}")

        url = None

        if info.get("direct"):

            url = info["direct"]

            print(f"[SABIT YAYIN] {url}")

        else:

            url = get_link(
                info["page"],
                info["keyword"]
            )

        # Yeni yayın bulunamazsa eski otomatik adresi koru.
        if not url:

            url = eski_url_bul(
                records,
                info["marker"]
            )

            if url:
                print("[ESKI YAYIN KORUNDU]")

            else:
                print("[YAYIN BULUNAMADI] Mevcut kayıt korunacak")
                continue

        else:
            print(f"[YAYIN BULUNDU] {url[:100]}")

        results[name] = url

    if not results:

        print("\nHICBIR YAYIN BULUNAMADI.")
        print("DOSYAYA DOKUNULMADI.")
        return

    # ==================================================
    # 2. YENI OTOMATIK KAYITLARI HAZIRLA
    # ==================================================

    yeni_kayitlar = []

    aktif_markerlar = set()

    for name, info in CHANNELS.items():

        if name not in results:
            continue

        marker = info["marker"]

        aktif_markerlar.add(marker)

        eski_record = eski_kayit_bul(
            records,
            marker
        )

        yeni_record = yeni_kayit_olustur(
            name,
            info,
            results[name],
            eski_record
        )

        yeni_kayitlar.append(yeni_record)

    # ==================================================
    # 3. SADECE KENDI OTOMATIK KAYITLARINI YENILE
    # ==================================================

    korunacak_kayitlar = []

    silinen_otomatik = 0
    silinen_extinf = 0

    for record in records:

        marker = marker_bul(record)

        if marker and marker in aktif_markerlar:

            silinen_otomatik += 1

            if any(line.startswith("#EXTINF:") for line in record):
                silinen_extinf += 1

            print(f"[OTOMATIK KAYIT YENILENECEK] {marker}")

            continue

        korunacak_kayitlar.append(record)

    # ==================================================
    # 4. ILK ULUSAL KAYDIN YERINI BUL
    # ==================================================

    ulusal_index = None

    for i, record in enumerate(korunacak_kayitlar):

        group = grup_bul(record)

        if grup_ulusal_mi(group):

            ulusal_index = i
            break

    # ==================================================
    # 5. OTOMATIK KANALLARI ILK SIRAYA YERLESTIR
    # ==================================================

    if ulusal_index is not None:

        son_records = (
            korunacak_kayitlar[:ulusal_index]
            + yeni_kayitlar
            + korunacak_kayitlar[ulusal_index:]
        )

        print("\n[OK] Otomatik kanallar ULUSAL grubunun ilk sırasına eklendi.")

    else:

        print("\n[UYARI] ULUSAL grubu bulunamadı.")
        print("Mevcut dosya korunacak.")
        return

    # ==================================================
    # 6. GUVENLIK KONTROLLERİ
    # ==================================================

    eski_kayit_sayisi = kayit_sayisi(records)

    beklenen_sayi = (
        eski_kayit_sayisi
        - silinen_extinf
        + len(yeni_kayitlar)
    )

    yeni_kayit_sayisi = kayit_sayisi(son_records)

    print("\n[GUVENLIK KONTROLU]")
    print(f"Eski kanal sayısı       : {eski_kayit_sayisi}")
    print(f"Yenilenen otomatik kayıt: {silinen_extinf}")
    print(f"Yeni otomatik kanal     : {len(yeni_kayitlar)}")
    print(f"Beklenen kanal sayısı   : {beklenen_sayi}")
    print(f"Hazırlanan kanal sayısı : {yeni_kayit_sayisi}")

    if yeni_kayit_sayisi != beklenen_sayi:

        print("\n[GUVENLIK HATASI]")
        print("Kanal sayısı kontrolü başarısız.")
        print("DOSYAYA DOKUNULMADI.")
        return

    if len(korunacak_kayitlar) != len(records) - silinen_otomatik:

        print("\n[GUVENLIK HATASI]")
        print("Korunan kayıt sayısı kontrolü başarısız.")
        print("DOSYAYA DOKUNULMADI.")
        return

    # ==================================================
    # 7. YEDEK AL
    # ==================================================

    backup_file = OUTPUT_FILE + ".bak"

    try:

        shutil.copy2(
            OUTPUT_FILE,
            backup_file
        )

        print(f"\n[YEDEK ALINDI] {backup_file}")

    except Exception as e:

        print(f"\n[YEDEK HATASI] {e}")
        print("DOSYAYA DOKUNULMADI.")
        return

    # ==================================================
    # 8. GECICI DOSYAYA YAZ VE KONTROL ET
    # ==================================================

    temp_file = OUTPUT_FILE + ".tmp"

    try:

        sonuc = list(baslik)

        for record in son_records:
            sonuc.extend(record)

        yeni_metin = newline.join(sonuc) + newline

        with open(
            temp_file,
            "w",
            encoding=encoding,
            newline=""
        ) as f:

            f.write(yeni_metin)

        with open(
            temp_file,
            "r",
            encoding="utf-8-sig"
        ) as f:

            kontrol = f.read()

                print("\n[DEBUG]")
        print("son_records EXTINF:",
              sum(1 for r in son_records for x in r if x.startswith("#EXTINF:")))

        print("baslik EXTINF:",
              sum(1 for x in baslik if x.startswith("#EXTINF:")))

        print("kontrol EXTINF:",
              kontrol.count("#EXTINF:"))

        print("son_records kayıt:",
              len(son_records))

        print("İlk 5 EXTINF:")
        for x in [x for x in kontrol.splitlines() if x.startswith("#EXTINF:")][:5]:
            print(x)

        print("Son 5 EXTINF:")
        for x in [x for x in kontrol.splitlines() if x.startswith("#EXTINF:")][-5:]:
            print(x)

        gercek_sayi = kontrol.count("#EXTINF:")

        if gercek_sayi != beklenen_sayi:

            raise ValueError(
                f"Kanal sayısı uyuşmuyor! "
                f"Beklenen: {beklenen_sayi}, "
                f"Dosyadaki: {gercek_sayi}"
            )

        if not kontrol.startswith("#EXTM3U"):
            raise ValueError("M3U başlığı kontrolü başarısız.")

        # Dosya ancak bütün kontroller geçerse değiştirilir.
        os.replace(
            temp_file,
            OUTPUT_FILE
        )

    except Exception as e:

        if os.path.exists(temp_file):
            os.remove(temp_file)

        print(f"\n[DOSYA YAZMA HATASI] {e}")
        print("Orijinal dosya korunuyor.")
        return

    # ==================================================
    # 9. SONUC
    # ==================================================

    print("\n" + "=" * 55)
    print("          GUNCELLEME TAMAMLANDI")
    print("=" * 55)

    print(f"Bulunan otomatik kanal : {len(yeni_kayitlar)}")
    print(f"Yenilenen eski kayıt   : {silinen_otomatik}")
    print(f"Korunan diğer kayıt    : {len(korunacak_kayitlar)}")
    print(f"Önceki toplam kanal    : {eski_kayit_sayisi}")
    print(f"Yeni toplam kanal      : {gercek_sayi}")

    print("-" * 55)
    print(f"GRUP: {GROUP}")
    print("OTOMATIK KANALLAR ILK SIRADA")
    print("MEVCUT ULUSAL KANALLAR KORUNDU")
    print("INFO KAYDI KORUNDU")
    print("EPG BASLIGI KORUNDU")
    print("DIGER GRUPLARA DOKUNULMADI")
    print("YEDEK DOSYASI OLUSTURULDU")
    print("-" * 55)

    print(f"DOSYA : {OUTPUT_FILE}")
    print(f"YEDEK : {backup_file}")

    print("=" * 55)


if __name__ == "__main__":
    main()
