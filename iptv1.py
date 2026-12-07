from playwright.sync_api import sync_playwright
import re
import os
import codecs
import shutil
import requests

OUTPUT_FILE = "mirti68.m3u"
GROUP = "🟨◆  ULUSAL⭕"
LOGO_BASE = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"

# ==================================================
# MIRTI68 EKSTRA - v9
# GRUP BURADA KALIYOR - ANA LİSTEYE DOKUNMUYOR
# KENDI KAYITLARIM LISTENIN EN BASINDA
# SADECE KENDI MARKER'IMI GUNCELLE - YERINDE
# AYNI ISIMLI BASKA KANALA DOKUNMA
# TEST 3 + TVG-REC 3 + ÖNCE TEYİT ET
# ==================================================

MC_REFERANS = "https://n2.burst.cdn.jetstre.am/session/450f4c594b612903b7d42d421fb93c21/sz/mceutv/wowza4/live/mc2/chunklist.m3u8"

CHANNELS = {
    # --- v5 ULUSAL ---
    "SHOW  ⭕": {
        "page": "https://www.showtv.com.tr/canli-yayin",
        "logo": LOGO_BASE + "SHOW TV.png",
        "keyword": "show tv",
        "marker": "# MIRTI68_SHOWTV_AUTO"
    },
    "KANAL D ⭕": {
        "page": "https://www.kanald.com.tr/canli-yayin",
        "logo": LOGO_BASE + "kanald.png",
        "keyword": "KANAL D HD.tr",
        "marker": "# MIRTI68_KANALD_AUTO"
    },
    "STAR ⭕": {
        "page": "https://www.startv.com.tr/canli-yayin",
        "logo": LOGO_BASE + "star.png",
        "keyword": "star tv",
        "marker": "# MIRTI68_STARTV_AUTO"
    },
    "NOW ⭕": {
        "page": "https://www.nowtv.com.tr/canli-yayin",
        "logo": LOGO_BASE + "nowtv.png",
        "keyword": "fox.tr",
        "marker": "# MIRTI68_NOWTV_AUTO"
    },
    "KANAL 7 ⭕": {
        "page": "https://www.kanal7.com/canli-izle",
        "logo": LOGO_BASE + "kanal7.png",
        "keyword": "kanal 7.tr",
        "marker": "# MIRTI68_KANAL7_AUTO"
    },
    "TV8 ⭕": {
        "page": "https://www.tv8.com.tr/canli-yayin",
        "logo": LOGO_BASE + "tv8.png",
        "keyword": "tv8",
        "marker": "# MIRTI68_TV8_AUTO"
    },
    "360 ⭕": {
        "page": "https://www.tv360.com.tr/canli-yayin",
        "logo": LOGO_BASE + "360.png",
        "keyword": "360.tr",
        "marker": "# MIRTI68_360_AUTO"
    },
    "TV 4 ⭕": {
        "page": "https://www.tv4.com.tr/canli-yayin",
        "logo": LOGO_BASE + "tv4.png",
        "keyword": "tv4.tr",
        "marker": "# MIRTI68_TV4_AUTO"
    },
    "TV 2 ⭕": {
        "page": "https://www.tv2.com.tr/canli-yayin",
        "logo": LOGO_BASE + "tv2.png",
        "keyword": "tv2.tr",
        "marker": "# MIRTI68_TV2_AUTO"
    },
    # --- EKSTRA ---
    "MC TV ⭕": {
        "page": "https://mctv.live/",
        "logo": LOGO_BASE + "mc.png",
        "keyword": "mceu",
        "marker": "# MIRTI68_MCTV_AUTO",
        "direct_list": [MC_REFERANS],
        "referer": "https://mctv.live/",
    },
    "A2 TV ⭕": {
        "page": "https://www.atv.com.tr/a2tv/canli-yayin",
        "logo": LOGO_BASE + "a2.png",
        "keyword": "a2tv",
        "marker": "# MIRTI68_A2TV_AUTO",
        "direct_list": [
            "https://rnttwmjcin.turknet.ercdn.net/lcpmve",
            "https://trkvz-m.ercdn.net/trkvz-temp/a2tvm.m3u8",
        ],
        "referer": "https://www.atv.com.tr/",
    },
    "BEYAZ TV ⭕": {
        "page": "https://m.beyaztv.com.tr/canli-yayin/",
        "logo": LOGO_BASE + "beyaztv.png",
        "keyword": "beyaztv",
        "marker": "# MIRTI68_BEYAZTV_AUTO",
        "direct_list": [
            "https://beyaztv-live.daioncdn.net/beyaztv/beyaztv.m3u8",
            "https://mn-nl.mncdn.com/blutv_beyaztv2/live_720p2000000kbps/index.m3u8",
        ],
        "referer": "https://www.beyaztv.com.tr/",
    },
    "DMAX ⭕": {
        "page": "https://www.dmax.com.tr/canli-izle",
        "logo": LOGO_BASE + "dmax.png",
        "keyword": "dmax",
        "marker": "# MIRTI68_DMAX_AUTO"
    },
    "TLC ⭕": {
        "page": "https://www.tlctv.com.tr/canli-izle",
        "logo": LOGO_BASE + "tlc.png",
        "keyword": "tlc",
        "marker": "# MIRTI68_TLC_AUTO"
    },
    "BI KANAL ⭕": {
        "page": "https://www.bikanal.com/canli-yayin",
        "logo": LOGO_BASE + "bikanal.png",
        "keyword": "bikanal",
        "marker": "# MIRTI68_BIKANAL_AUTO"
    },
    "TYT TURK ⭕": {
        "page": "https://tytturk.com/",
        "logo": LOGO_BASE + "tytturk.png",
        "keyword": "tyt",
        "marker": "# MIRTI68_TYTTURK_AUTO"
    },
    "SHOWMAX ⭕": {
        "page": "https://www.showmax.com.tr/canliyayin",
        "logo": LOGO_BASE + "showmax.png",
        "keyword": "showmax",
        "marker": "# MIRTI68_SHOWMAX_AUTO",
        "direct_list": ["https://showmax-live.daioncdn.net/showmax/showmax.m3u8"],
        "referer": "https://www.showmax.com.tr/",
    },
    "GZT TV ⭕": {
        "page": "https://gzttv.tr/",
        "logo": LOGO_BASE + "gzt.png",
        "keyword": "gzt",
        "marker": "# MIRTI68_GZT_AUTO"
    },
    "TV8 BUCUK ⭕": {
        "page": "https://img.tv8bucuk.com/tv8-5-canli-yayin",
        "logo": LOGO_BASE + "tv8bucuk.png",
        "keyword": "tv8",
        "marker": "# MIRTI68_TV8BUCUK_AUTO"
    },
}

def temizle(text):
    return re.sub(r'\s+', ' ', text or '').strip()

def normalize_marker(text):
    return re.sub(r'\s+', '', (text or '').strip().upper())


def kanal_adi_normalize(text):
    """Kanal adini emoji/noktalama ve bosluklardan arindirilmis hale getirir."""
    return re.sub(r'[^A-Z0-9]', '', (text or '').upper())


# Onceki surumlerde marker bulunmayan kayitlari tanimak icin tam kanal adlari.
# Eslesme yalnizca ULUSAL grubunda aranir; baska gruplardaki ayni isimli kanallar korunur.
ESKI_KANAL_ADLARI = {
    "SHOW  ⭕": {"SHOW", "SHOW TV", "SHOW TV HD"},
    "KANAL D ⭕": {"KANAL D", "KANAL D HD"},
    "STAR ⭕": {"STAR", "STAR TV"},
    "NOW ⭕": {"NOW", "NOW TV", "FOX", "FOX TV"},
    "KANAL 7 ⭕": {"KANAL 7"},
    "TV8 ⭕": {"TV8"},
    "360 ⭕": {"360", "TV360"},
    "TV 4 ⭕": {"TV4", "TV 4"},
    "TV 2 ⭕": {"TV2", "TV 2"},
    "MC TV ⭕": {"MC TV", "MCTV"},
    "A2 TV ⭕": {"A2 TV", "A2TV"},
    "BEYAZ TV ⭕": {"BEYAZ TV", "BEYAZTV"},
    "DMAX ⭕": {"DMAX"},
    "TLC ⭕": {"TLC"},
    "BI KANAL ⭕": {"BI KANAL", "BIKANAL"},
    "TYT TURK ⭕": {"TYT TURK", "TYTTURK"},
    "SHOWMAX ⭕": {"SHOWMAX"},
    "GZT TV ⭕": {"GZT TV", "GZTTV"},
    "TV8 BUCUK ⭕": {"TV8 BUCUK", "TV8,5", "TV85"},
}


def eski_kanal_adi_eslesiyor(record, name):
    if not grup_ulusal_mi(grup_bul(record)):
        return False
    extinf = next((line for line in record if extinf_satiri(line)), None)
    if not extinf or ',' not in extinf:
        return False
    gorunen_ad = extinf.rsplit(',', 1)[1].strip()
    hedefler = ESKI_KANAL_ADLARI.get(name, {name})
    return kanal_adi_normalize(gorunen_ad) in {kanal_adi_normalize(x) for x in hedefler}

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

def marker_bul(record):
    for line in record:
        if marker_satiri(line):
            return line.strip()
    return None

def kayit_sayisi(records):
    return sum(1 for record in records if any(extinf_satiri(line) for line in record))

def catchup_ekle(extinf, url):
    extinf = re.sub(r'\s+catchup="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+catchup-days="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+catchup-source="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+timeshift="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+tvg-rec="[^"]*"', '', extinf)
    baz = url.split("?")[0] if url else ""
    catchup_source = f"{baz}?from={{utc}}&to={{lutc}}" if baz else ""
    catchup_attr = f' catchup="flussonic" catchup-days="1" catchup-source="{catchup_source}" tvg-rec="3"'
    if "," in extinf:
        bas, son = extinf.rsplit(",", 1)
        return bas + catchup_attr + "," + son
    return extinf + catchup_attr

def teyit_et(url, referer):
    if not url:
        return False
    hh = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
        "Referer": referer or "https://www.atv.com.tr/",
    }
    try:
        r = requests.get(url, headers=hh, timeout=12)
        print(f"  TEYİT: {url[:80]} -> HTTP {r.status_code}", flush=True)
        if r.status_code == 200 and "#EXTM3U" in r.text[:2000]:
            print("  TEYİT OK", flush=True)
            return True
        if r.status_code in (403, 302) and len(r.text) > 100:
            print("  TEYİT OK (403 ama içerik var)", flush=True)
            return True
        print("  TEYİT BAŞARISIZ", flush=True)
        return False
    except Exception as e:
        print("  TEYİT HATA:", e, flush=True)
        return False

def mc_link_bul():
    print("MC: referans kontrol ediliyor...", flush=True)
    if teyit_et(MC_REFERANS, "https://mctv.live/"):
        print("MC: referans teyit edildi", flush=True)
        return MC_REFERANS
    print("MC: referans olmadı, siteden aynı kalıpta yenisi aranıyor...", flush=True)
    try:
        r = requests.get("https://mctv.live/", headers={"User-Agent": "Mozilla/5.0", "Referer": "https://mctv.live/"}, timeout=15)
        for pat in [
            r"https?://n\d+\.(?:burst\.)?cdn\.jetstre\.am/session/[^\s'\"<>\\]+?/sz/mceutv/wowza4/live/mc2/(?:playlist|chunklist)\.m3u8[^\s'\"<>\\]*",
            r"https?://[^\s'\"<>\\]*jetstre\.am/session/[^\s'\"<>\\]*mc2[^\s'\"<>\\]*\.m3u8[^\s'\"<>\\]*",
        ]:
            for aday in re.findall(pat, r.text):
                aday = aday.replace("\\/", "/")
                if teyit_et(aday, "https://mctv.live/"):
                    return aday
    except Exception as e:
        print("MC site hata:", e)
    return None

def dosyayi_oku():
    # Ekstra dosyası yoksa oluştur, ana listeyi bekleme
    if not os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "w", encoding="utf-8", newline="\n") as f:
            f.write('#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"\n')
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

def benim_kayitlarimi_bul(records, marker, name=None):
    """Markerli kayitlari ve eski marker'siz ULUSAL kaydini bulur."""
    hedef = normalize_marker(marker)
    indexler = []
    for idx, record in enumerate(records):
        m = marker_bul(record)
        marker_eslesme = bool(m and normalize_marker(m) == hedef)
        eski_eslesme = bool(name and eski_kanal_adi_eslesiyor(record, name))
        if marker_eslesme or eski_eslesme:
            indexler.append(idx)
    return indexler


def eski_kayit_bul(records, marker, name=None):
    indexler = benim_kayitlarimi_bul(records, marker, name)
    if not indexler:
        return None
    # Kayitlardan en sonuncusunu kullan; tum tekrarlar yazim sirasinda kaldirilir.
    return records[indexler[-1]]


def eski_url_bul(records, marker, name=None):
    record = eski_kayit_bul(records, marker, name)
    if not record:
        return None
    for line in reversed(record):
        if url_satiri(line):
            return line.strip()
    return None

def get_link(page_url, keyword):
    found = []
    keyword_lower = keyword.lower()
    def on_dialog(dialog):
        urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', dialog.message)
        found.extend(urls)
        try:
            dialog.accept()
        except Exception:
            pass
    def on_response(response):
        url = response.url
        if ".m3u8" not in url.lower():
            return
        if keyword_lower in url.lower() or "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
            if url not in found:
                print(f"  [NETWORK] {url[:120]}...")
                found.append(url)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
        )
        page.on("dialog", on_dialog)
        page.on("response", on_response)
        print(f"[*] {keyword} -> {page_url}")
        try:
            page.goto(page_url, timeout=45000, wait_until="domcontentloaded")
            page.wait_for_timeout(7000)
            try:
                content = page.content()
                urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', content)
                for url in urls:
                    if keyword_lower in url.lower() or "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
                        if url not in found:
                            found.append(url)
            except Exception:
                pass
            for selector in ["button", ".play-button", ".vjs-big-play-button", "[class*=play]", ".atv-player", ".ciner-player"]:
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
        if keyword_lower in url.lower() and "daioncdn.net" in url.lower():
            return url
    for url in found:
        if "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
            return url
    return found[0] if found else None

def link_al(name, info):
    if "MC TV" in name:
        u = mc_link_bul()
        if u:
            return u
    if info.get("direct_list"):
        for u in info["direct_list"]:
            if teyit_et(u, info.get("referer")):
                return u
        print(f"  Direct teyit olmadı, Playwright deneniyor: {name}")
    return get_link(info["page"], info["keyword"])

def extinf_hazirla(name, info, eski_extinf, url):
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
        return catchup_ekle(extinf, url)
    display_name = temizle(name)
    extinf = f'#EXTINF:-1 tvg-name="{display_name}" tvg-logo="{logo}" group-title="{GROUP}",{display_name}'
    return catchup_ekle(extinf, url)

def yeni_kayit_olustur(name, info, url, eski_record=None):
    eski_extinf = None
    extra_options = []
    if eski_record:
        for line in eski_record:
            if extinf_satiri(line):
                eski_extinf = line
            elif line.startswith(("#EXTVLCOPT:", "#KODIPROP:")):
                extra_options.append(line)
    extinf = extinf_hazirla(name, info, eski_extinf, url)
    record = [info["marker"], extinf]
    record.extend(extra_options)
    record.append(url)
    return record

def main():
    print("=" * 55)
    print(" MIRTI68 EKSTRA v9 - TEKRARSIZ GUNCELLEME")
    print(" ANA LİSTEYE DOKUNMUYOR")
    print(" TEST 3 + TVG-REC 3")
    print("=" * 55)
    baslik, records, encoding, newline = dosyayi_oku()
    eski_toplam = kayit_sayisi(records)
    print(f"[BILGI] Ekstra mevcut kayit: {eski_toplam}")
    print(f"[BILGI] Hedef: {OUTPUT_FILE} / {GROUP}")

    results = {}
    for name, info in CHANNELS.items():
        print("\n" + "-" * 45)
        print(f"KANAL: {name}")
        url = link_al(name, info)
        if not url:
            url = eski_url_bul(records, info["marker"], name)
            if url:
                print("[ESKI YAYIN KORUNDU - SADECE KENDI KAYDIM]")
            else:
                print("[YAYIN BULUNAMADI] Eklenmeyecek")
                continue
        else:
            print(f"[YAYIN BULUNDU] {url[:100]}")
        results[name] = url

    if not results:
        print("\nHICBIR YAYIN BULUNAMADI. DOSYAYA DOKUNULMADI.")
        return

    # 1. KENDI KAYITLARIMI GUNCELLE
    # Önce kendi marker'li eski kayitlari listeden ayir,
    # guncellenmis halleriyle en basa koyacagiz.
    # Ayni isimli baska kayitlara dokunulmaz, onlar yerinde kalir.
    guncel_kendi_kayitlar = []
    silinen = 0
    degisen = 0
    eklenecek_yeni = []
    kalacak_diger_kayitlar = list(records)

    for name, info in CHANNELS.items():
        if name not in results:
            continue
        url = results[name]

        eski_indexler = benim_kayitlarimi_bul(kalacak_diger_kayitlar, info["marker"], name)
        eski_record = kalacak_diger_kayitlar[eski_indexler[0]] if eski_indexler else None
        yeni_record = yeni_kayit_olustur(name, info, url, eski_record)

        if eski_indexler:
            # Kendi eski kayitlarimi diger listesinden cikar
            for idx in reversed(eski_indexler):
                del kalacak_diger_kayitlar[idx]
                silinen += 1
            guncel_kendi_kayitlar.append(yeni_record)
            degisen += 1
            print(f"[EN BASTA GUNCELLENECEK] {name}")
        else:
            guncel_kendi_kayitlar.append(yeni_record)
            eklenecek_yeni.append(yeni_record)
            print(f"[EN BASA YENI EKLENECEK] {name}")

    # 2. SIRALAMA: EN BASTA KENDI KAYITLARIM, SONRA DIGERLERI
    # CHANNELS sirasina gore en basta dururlar.
    # Diger kayitlarin sirasi hic bozulmaz.
    son_records = guncel_kendi_kayitlar + kalacak_diger_kayitlar

    yeni_toplam = kayit_sayisi(son_records)
    beklenen = eski_toplam - silinen + len(guncel_kendi_kayitlar)
    # degisenler zaten guncel listede, yeni eklenenler de ayni listede
    # silinen = eski kendi tekrarlarim, onlar en basa tasindi
    print("\n[GUVENLIK KONTROLU - TEKRAR YOK]")
    print(f"Eski toplam          : {eski_toplam}")
    print(f"Tasinan / silinen eski kendi kaydi : {silinen}")
    print(f"En basta guncellenen: {degisen}")
    print(f"En basa yeni eklenen: {len(eklenecek_yeni)}")
    print(f"Beklenen toplam      : {beklenen}")
    print(f"Hazirlanan toplam    : {yeni_toplam}")

    if yeni_toplam != beklenen:
        print("\n[GUVENLIK HATASI] Sayi tutmadi. DOSYAYA DOKUNULMADI.")
        return

    print("\n[YEDEK] Olusturulmayacak (istek uzerine devre disi).")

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
    print("          EKSTRA GUNCELLEME TAMAMLANDI")
    print("=" * 55)
    print(f"Onceki toplam        : {eski_toplam}")
    print(f"Yeni toplam          : {gercek_sayi}")
    print(f"En basta guncellenen : {degisen}")
    print(f"En basa yeni eklenen : {len(eklenecek_yeni)}")
    print(f"DOSYA : {OUTPUT_FILE}")
    print("ANA LISTE : mirti68.m3u - DOKUNULMADI")
    print("=" * 55)

if __name__ == "__main__":
    main()