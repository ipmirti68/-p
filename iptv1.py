from playwright.sync_api import sync_playwright
import re
import os
import codecs
import requests

# MIRTI68 - v11 - ILK EKLEME + GUNCELLEME
# OUTPUT_FILE = ana liste. Baska dosyaya dokunmaz.
OUTPUT_FILE = "mirti68.m3u"
GROUP = "🟨◆  ULUSAL⭕"
LOGO_BASE = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"

MC_REFERANS = "https://n2.burst.cdn.jetstre.am/session/450f4c594b612903b7d42d421fb93c21/sz/mceutv/wowza4/live/mc2/chunklist.m3u8"

CHANNELS = {
    "SHOWʰᵈ ⭕": {
        "page": "https://www.showtv.com.tr/canli-yayin",
        "logo": LOGO_BASE + "SHOWTV.png",
        "keyword": "show tv",
        "marker": "# MIRTI68_SHOWTV_AUTO"
    },
    "KANAL Dʰᵈ⭕": {
        "page": "https://www.kanald.com.tr/canli-yayin",
        "logo": LOGO_BASE + "kanald.png",
        "keyword": "KANAL D HD.tr",
        "marker": "# MIRTI68_KANALD_AUTO"
    },
    "STARʰᵈ ⭕": {
        "page": "https://www.startv.com.tr/canli-yayin",
        "logo": LOGO_BASE + "star.png",
        "keyword": "star tv",
        "marker": "# MIRTI68_STARTV_AUTO"
    },
    "NOWʰᵈ ⭕": {
        "page": "https://www.nowtv.com.tr/canli-yayin",
        "logo": LOGO_BASE + "nowtv.png",
        "keyword": "fox.tr",
        "marker": "# MIRTI68_NOWTV_AUTO"
    },
    "KANAL 7ʰᵈ ⭕": {
        "page": "https://www.kanal7.com/canli-izle",
        "logo": LOGO_BASE + "kanal7.png",
        "keyword": "kanal 7.tr",
        "marker": "# MIRTI68_KANAL7_AUTO"
    },
    "TV8ʰᵈ ⭕": {
        "page": "https://www.tv8.com.tr/canli-yayin",
        "logo": LOGO_BASE + "tv8.png",
        "keyword": "tv8",
        "marker": "# MIRTI68_TV8_AUTO"
    },
    "360ʰᵈ ⭕": {
        "page": "https://www.tv360.com.tr/canli-yayin",
        "logo": LOGO_BASE + "360.png",
        "keyword": "360.tr",
        "marker": "# MIRTI68_360_AUTO"
    },
    "TV 4ʰᵈ ⭕": {
        "page": "https://www.tv4.com.tr/canli-yayin",
        "logo": LOGO_BASE + "tv4.png",
        "keyword": "tv4.tr",
        "marker": "# MIRTI68_TV4_AUTO"
    },
    "TV 2ʰᵈ ⭕": {
        "page": "https://www.tv2.com.tr/canli-yayin",
        "logo": LOGO_BASE + "tv2.png",
        "keyword": "tv2.tr",
        "marker": "# MIRTI68_TV2_AUTO"
    },
    "MCʰᵈ ⭕": {
        "page": "https://mctv.live/",
        "logo": LOGO_BASE + "mc.png",
        "keyword": "mceu",
        "marker": "# MIRTI68_MCTV_AUTO",
        "direct_list": [MC_REFERANS],
        "referer": "https://mctv.live/",
    },
    "A2ʰᵈ ⭕": {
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
    "BEYAZʰᵈ ⭕": {
        "page": "https://m.beyaztv.com.tr/canli-yayin/",
        "logo": LOGO_BASE + "beyaz.png",
        "keyword": "beyaztv",
        "marker": "# MIRTI68_BEYAZTV_AUTO",
        "direct_list": [
            "https://beyaztv-live.daioncdn.net/beyaztv/beyaztv.m3u8",
            "https://mn-nl.mncdn.com/blutv_beyaztv2/live_720p2000000kbps/index.m3u8",
        ],
        "referer": "https://www.beyaztv.com.tr/",
    },
    "DMAXʰᵈ ⭕": {
        "page": "https://www.dmax.com.tr/canli-izle",
        "logo": LOGO_BASE + "dmax.png",
        "keyword": "dmax",
        "marker": "# MIRTI68_DMAX_AUTO"
    },
    "TLCʰᵈ ⭕": {
        "page": "https://www.tlctv.com.tr/canli-izle",
        "logo": LOGO_BASE + "tlc.png",
        "keyword": "tlc",
        "marker": "# MIRTI68_TLC_AUTO"
    },
    "BI KANALᶠʰᵈ ⭕": {
        "page": "https://www.bikanal.com/canli-yayin",
        "logo": LOGO_BASE + "bikanal.png",
        "keyword": "bikanal",
        "marker": "# MIRTI68_BIKANAL_AUTO"
    },
    "TYT TURKᶠʰᵈ ⭕": {
        "page": "https://tytturk.com/",
        "logo": LOGO_BASE + "tytturk.png",
        "keyword": "tyt",
        "marker": "# MIRTI68_TYTTURK_AUTO"
    },
    "SHOWMAXʰᵈ ⭕": {
        "page": "https://www.showmax.com.tr/canliyayin",
        "logo": LOGO_BASE + "showmax.png",
        "keyword": "showmax",
        "marker": "# MIRTI68_SHOWMAX_AUTO",
        "direct_list": ["https://showmax-live.daioncdn.net/showmax/showmax.m3u8"],
        "referer": "https://www.showmax.com.tr/",
    },
    "GZT TVᶠʰᵈ ⭕": {
        "page": "https://gzttv.tr/",
        "logo": LOGO_BASE + "gzt.png",
        "keyword": "gzt",
        "marker": "# MIRTI68_GZT_AUTO"
    },
    "TV8 BUCUKʰᵈ ⭕": {
        "page": "https://img.tv8bucuk.com/tv8-5-canli-yayin",
        "logo": LOGO_BASE + "tv8bucuk.png",
        "keyword": "tv8",
        "marker": "# MIRTI68_TV8BUCUK_AUTO"
    },
}

def temizle(text):
    return re.sub(r"\s+", " ", text or "").strip()

def normalize_marker(text):
    return re.sub(r"\s+", "", (text or "").strip().upper())

def normalize_grup(text):
    # Sadece harf + rakam karsilastir, emoji / bosluk / sembol yoksay
    t = (text or "").upper()
    t = re.sub(r"[^A-Z0-9]", "", t)
    t = t.replace("ULUSALHD", "ULUSAL")
    return t

def extinf_satiri(line):
    return line.lstrip().startswith("#EXTINF:")

def marker_satiri(line):
    return line.strip().startswith("# MIRTI68_")

def url_satiri(line):
    return line.strip().startswith(("http://", "https://"))

def grup_bul(record):
    for line in record:
        if extinf_satiri(line):
            m = re.search(r'group-title="([^"]*)"', line)
            if m:
                return m.group(1)
    return ""

def marker_bul(record):
    for line in record:
        if marker_satiri(line):
            return line.strip()
    return None

def kayit_sayisi(records):
    return sum(1 for r in records if any(extinf_satiri(x) for x in r))

def teyit_et(url, referer):
    if not url:
        return False
    hh = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
        "Referer": referer or "https://www.atv.com.tr/",
    }
    try:
        r = requests.get(url, headers=hh, timeout=12)
        print(f"  TEYIT: {url[:80]} -> HTTP {r.status_code}", flush=True)
        if r.status_code == 200 and "#EXTM3U" in r.text[:2000]:
            print("  TEYIT OK", flush=True)
            return True
        if r.status_code in (403, 302) and len(r.text) > 100:
            print("  TEYIT OK (403 ama icerik var)", flush=True)
            return True
        print("  TEYIT BASARISIZ", flush=True)
        return False
    except Exception as e:
        print("  TEYIT HATA:", e, flush=True)
        return False

def mc_link_bul():
    print("MC: referans kontrol ediliyor...", flush=True)
    if teyit_et(MC_REFERANS, "https://mctv.live/"):
        print("MC: referans teyit edildi", flush=True)
        return MC_REFERANS
    print("MC: referans olmadi, siteden ayni kalipta yenisi araniyor...", flush=True)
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

def benim_kayitlarimi_bul(records, marker):
    hedef = normalize_marker(marker)
    return [idx for idx, record in enumerate(records)
            if marker_bul(record) and normalize_marker(marker_bul(record)) == hedef]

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
        print(f"  Direct teyit olmadi, Playwright deneniyor: {name}")
    return get_link(info["page"], info["keyword"])

def yeni_kayit_olustur(name, info, url):
    # Sadece kendi marker + kendi EXTINF. Baska kayda dokunmaz.
    isim = temizle(name)
    extinf = f'#EXTINF:-1 tvg-id="" tvg-name="{isim}" tvg-logo="{info["logo"]}" group-title="{GROUP}",{isim}'
    return [info["marker"], extinf, url]

def main():
    print("=" * 55)
    print(" MIRTI68 v11 - ILK EKLEME + GUNCELLEME")
    print(" SADECE KENDI MARKERIM")
    print("=" * 55)
    baslik, records, encoding, newline = dosyayi_oku()
    eski_toplam = kayit_sayisi(records)
    print(f"[BILGI] Mevcut kayit: {eski_toplam}")
    print(f"[BILGI] Hedef: {OUTPUT_FILE} / {GROUP}")

    # 1. TESPIT: var olanlar + ilk defa eklenecekler
    kendi_indexler = {}
    eksik_isimler = []
    for name, info in CHANNELS.items():
        idxs = benim_kayitlarimi_bul(records, info["marker"])
        if idxs:
            kendi_indexler[name] = idxs
        else:
            eksik_isimler.append(name)
            print(f"[ILK EKLEME] {name} - marker yok, eklenecek")

    # 2. URL TOPLA: hem guncelleme hem ilk ekleme icin
    yeni_urller = {}
    guncellenen = 0
    korunan = 0
    eklenecek_kayitlar = []
    eklenemeyen = 0

    for name in list(kendi_indexler.keys()) + eksik_isimler:
        info = CHANNELS[name]
        print("\n" + "-" * 45)
        print(f"KANAL: {name}")
        url = link_al(name, info)
        if url:
            print(f"[URL] {url[:100]}")
            yeni_urller[name] = url
            if name in eksik_isimler:
                eklenecek_kayitlar.append(yeni_kayit_olustur(name, info, url))
            else:
                guncellenen += 1
        else:
            print("[URL ALINAMADI - ATLANIYOR / MEVCUT KORUNUYOR]")
            yeni_urller[name] = None
            if name in eksik_isimler:
                eklenemeyen += 1
            else:
                korunan += 1

    if not kendi_indexler and not eklenecek_kayitlar:
        print("\nEKLENECEK / GUNCELLENECEK KAYIT YOK. DOSYAYA DOKUNULMADI.")
        return

    # 3. YERINDE GUNCELLE: sadece URL satiri
    yeni_records = [list(r) for r in records]
    for name, idxs in kendi_indexler.items():
        yeni_url = yeni_urller.get(name)
        if not yeni_url:
            continue
        for idx in idxs:
            rec = yeni_records[idx]
            for i, line in enumerate(rec):
                if url_satiri(line):
                    rec[i] = yeni_url
                    break

    # 4. ILK EKLEME: grubun sonuna ekle
    if eklenecek_kayitlar:
        hedef_norm = normalize_grup(GROUP)
        son_grup_idx = -1
        for i, rec in enumerate(yeni_records):
            if normalize_grup(grup_bul(rec)) == hedef_norm:
                son_grup_idx = i
        # Kendi kayitlarim en basta toplanacak, o yuzden once ekle sonra sirala
        if son_grup_idx >= 0:
            pos = son_grup_idx + 1
            for j, yeni_rec in enumerate(eklenecek_kayitlar):
                yeni_records.insert(pos + j, yeni_rec)
        else:
            # Grup hic yoksa en basa
            for j, yeni_rec in enumerate(eklenecek_kayitlar):
                yeni_records.insert(j, yeni_rec)
        # Eklendikten sonra indexler kaydi, guncelleme zaten yapildi, sorun yok

    # 5. SIRALAMA: kendi kayitlarim CHANNELS sirasiyla en basta, digerleri yerinde
    # Not: yeni eklenenler de kendi kaydim sayilir, onlar da basa gelir.
    # Once tum kendi kayitlarini topla (marker ile bul, index kaymasina takilmamak icin)
    kendi_records_sirali = []
    kalan = []
    kullanilan_marker = set()
    for name in CHANNELS.keys():
        marker = CHANNELS[name]["marker"]
        for rec in yeni_records:
            if marker_bul(rec) and normalize_marker(marker_bul(rec)) == normalize_marker(marker):
                if id(rec) not in [id(x) for x in kendi_records_sirali]:
                    kendi_records_sirali.append(rec)
                    kullanilan_marker.add(id(rec))
    for rec in yeni_records:
        if id(rec) not in [id(x) for x in kendi_records_sirali]:
            kalan.append(rec)
    son_records = kendi_records_sirali + kalan

    yeni_toplam = kayit_sayisi(son_records)
    eklenen_sayi = len(eklenecek_kayitlar)
    print("\n[GUVENLIK KONTROLU]")
    print(f"Eski toplam      : {eski_toplam}")
    print(f"Yeni toplam      : {yeni_toplam}")
    print(f"URL guncellenen  : {guncellenen}")
    print(f"URL korunan     : {korunan}")
    print(f"Yeni eklenen    : {eklenen_sayi}")
    print(f"Eklenemeyen     : {eklenemeyen}")
    print(f"Silinen         : 0")

    if yeni_toplam != eski_toplam + eklenen_sayi:
        print("\n[GUVENLIK HATASI] Sayi tutmadi. DOSYAYA DOKUNULMADI.")
        return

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
    print("          GUNCELLEME + ILK EKLEME TAMAMLANDI")
    print("=" * 55)
    print(f"Onceki toplam        : {eski_toplam}")
    print(f"Yeni toplam          : {gercek_sayi}")
    print(f"URL guncellenen      : {guncellenen}")
    print(f"URL korunan          : {korunan}")
    print(f"Yeni eklenen        : {eklenen_sayi}")
    print(f"DOSYA : {OUTPUT_FILE}")
    print("=" * 55)

if __name__ == "__main__":
    main()
