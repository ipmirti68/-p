from playwright.sync_api import sync_playwright
import re, os, codecs, shutil

OUTPUT_FILE = "mirti68.m3u"
GROUP_ANAHTAR = "ULUSAL"

# SIRALAMA: TRT1 -ATV-SHOW TV-KANAL D -STAR - NOW - KANAL7 -TV8- 360 -TV4 -TV2
CHANNELS = {
    "TRT 1 ": {"page": "", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/trt1.png", "keyword": "TRT 1", "marker": "# MIRTI68_TRT1_AUTO", "direct": "https://tv-trt1.medya.trt.com.tr/master.m3u8"},
    "ATV": {"page": "", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/atv.png", "keyword": "ATV.tr", "marker": "# MIRTI68_ATV_AUTO", "direct": "https://raw.githubusercontent.com/yaskar661-lgtm/stream/refs/heads/main/trkvz/atv.m3u8"},
    "SHOW  ⭕": {"page": "https://www.showtv.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/show.png", "keyword": "Show Tv", "marker": "# MIRTI68_SHOWTV_AUTO"},
    "KANAL D ⭕": {"page": "https://www.kanald.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/kanald.png", "keyword": "kanal d HD.tr", "marker": "# MIRTI68_KANALD_AUTO"},
    "STAR  ⭕": {"page": "https://www.startv.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/star.png", "keyword": "Star TV", "marker": "# MIRTI68_STARTV_AUTO"},
    "NOW ⭕": {"page": "https://www.nowtv.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/nowtv.png", "keyword": "fox.tr", "marker": "# MIRTI68_NOWTV_AUTO"},
    "KANAL 7 ⭕": {"page": "https://www.kanal7.com/canli-izle", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/kanal7.png", "keyword": "KANAL 7.tr", "marker": "# MIRTI68_KANAL7_AUTO"},
    "TV8 ⭕": {"page": "https://www.tv8.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv8.png", "keyword": "TV8", "marker": "# MIRTI68_TV8_AUTO"},
    "360 ⭕": {"page": "https://www.tv360.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/360.png", "keyword": "360.tr", "marker": "# MIRTI68_360_AUTO"},
    "TV 4 ⭕": {"page": "https://www.tv4.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv4.png", "keyword": "TV4.tr", "marker": "# MIRTI68_TV4_AUTO"},
    "TV 2 ⭕": {"page": "https://www.tv2.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv2.png", "keyword": "TV2.tr", "marker": "# MIRTI68_TV2_AUTO"},
}

def get_link(page_url, keyword):
    found = []

    def on_dialog(d):
        urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', d.message)
        if urls:
            found.extend(urls)
        try:
            d.accept()
        except Exception:
            pass

    def on_response(resp):
        url = resp.url
        if ".m3u8" in url and (keyword in url.lower() or "daioncdn.net" in url or "ercdn.net" in url):
            if url not in found:
                print(f"  [NETWORK] {url[:120]}...")
                found.append(url)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36")
        page.on("dialog", on_dialog)
        page.on("response", on_response)
        print(f"[*] {keyword} -> {page_url}")
        try:
            page.goto(page_url, timeout=45000, wait_until="domcontentloaded")
            page.wait_for_timeout(7000)
            try:
                content = page.content()
                m = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', content)
                for u in m:
                    if keyword in u.lower() or "daioncdn.net" in u or "ercdn.net" in u:
                        if u not in found:
                            print(f"  [SOURCE] {u[:120]}...")
                            found.append(u)
            except Exception:
                pass
            for sel in ["button", ".play-button", ".vjs-big-play-button", "[class*=play]", ".atv-player", ".ciner-player"]:
                try:
                    page.click(sel, timeout=1200)
                    page.wait_for_timeout(1500)
                except Exception:
                    pass
            page.wait_for_timeout(8000)
        except Exception as e:
            print(f"  [!] hata: {e}")
        browser.close()

    for u in found:
        if keyword in u.lower() and "daioncdn.net" in u:
            return u
    for u in found:
        if "daioncdn.net" in u or "ercdn.net" in u:
            return u
    return found[0] if found else None

# ============ DOSYA ISLEMLERI - SILMEDEN GUNCELLE ============

def grup_bul(record_lines):
    for line in record_lines:
        if line.startswith("#EXTINF:"):
            m = re.search(r'group-title="([^"]*)"', line)
            return m.group(1) if m else ""
    return ""

def grup_ulusal_mi(group_title):
    # Sembol / bosluk farkini yok say, sadece ULUSAL iceriyor mu bak
    temiz = re.sub(r'[^A-Za-z0-9]', '', group_title).upper()
    return "ULUSAL" in temiz

def dosyayi_oku():
    if not os.path.exists(OUTPUT_FILE):
        return ["#EXTM3U"], [], "utf-8", "\n", False
    raw = open(OUTPUT_FILE, "rb").read()
    bom = raw.startswith(codecs.BOM_UTF8)
    metin = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()
    ilk_extinf = next((i for i, s in enumerate(satirlar) if s.startswith("#EXTINF:") or s.startswith("# MIRTI68_")), len(satirlar))
    baslik = satirlar[:ilk_extinf]
    govde = satirlar[ilk_extinf:]

    # DUZELTME BURADA: kayit marker ile basliyorsa marker kaydın parçasıdır.
    # Eski kod EXTINF gorunce kesiyordu, marker bir onceki kayda yapışıyordu.
    records = []
    current = []
    for line in govde:
        is_marker = line.startswith("# MIRTI68_")
        is_extinf = line.startswith("#EXTINF:")
        if current and (is_marker or (is_extinf and any(x.startswith("#EXTINF:") for x in current))):
            records.append(current)
            current = []
        current.append(line)
    if current:
        records.append(current)
    return baslik, records, ("utf-8-sig" if bom else "utf-8"), newline, bom

def eski_url_bul(records, marker):
    for r in records:
        if any(marker in l for l in r):
            for l in r:
                if l.startswith("http"):
                    return l.strip()
    return None

def eski_extinf_bul(records, marker):
    for r in records:
        if any(marker in l for l in r):
            for l in r:
                if l.startswith("#EXTINF:"):
                    return l
    return None

def main():
    print("MIRTI68 ULUSAL - DIGER GRUPLARA DOKUNMADAN GUNCELLE")

    baslik, records, encoding, newline, bom = dosyayi_oku()
    print(f"[BILGI] Dosyada {len(records)} kayit var, baslik korundu: {baslik[:2]}")

    # Mevcut ULUSAL grup adini koru, sabit isimle ezme
    mevcut_ulusal_grup = None
    for r in records:
        g = grup_bul(r)
        if g and grup_ulusal_mi(g):
            mevcut_ulusal_grup = g
            break
    GROUP = mevcut_ulusal_grup if mevcut_ulusal_grup else "🟨◆ ULUSALᴴ◕⭕"
    print(f"[BILGI] ULUSAL grup adi: {GROUP}")

    # 1. Linkleri topla
    results = {}
    for name, info in CHANNELS.items():
        if info.get("direct"):
            url = info["direct"]
            print(f"[+] {name} SABIT: {url}")
        else:
            url = get_link(info["page"], info["keyword"])
            if not url:
                url = eski_url_bul(records, info["marker"])
                if url:
                    print(f"[!] {name} ALINAMADI - eski link korundu")
                else:
                    print(f"[!] {name} ALINAMADI - atlaniyor")
                    continue
            else:
                print(f"[+] {name} OK: {url[:100]}...")
        results[name] = url

    # 2. Yeni ULUSAL kayitlarini SIRALI hazirla
    # Eski EXTINF varsa tvg-id / tvg-name gibi degerleri koru, sadece logo + grup + link guncelle
    yeni_ulusal = []
    for name, info in CHANNELS.items():
        if name not in results:
            continue
        eski_extinf = eski_extinf_bul(records, info["marker"])
        if eski_extinf:
            extinf = eski_extinf
            # logo guncelle
            if 'tvg-logo="' in extinf:
                extinf = re.sub(r'tvg-logo="[^"]*"', f'tvg-logo="{info["logo"]}"', extinf)
            else:
                extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-logo="{info["logo"]}"', 1)
            # grup guncelle
            if 'group-title="' in extinf:
                extinf = re.sub(r'group-title="[^"]*"', f'group-title="{GROUP}"', extinf)
            else:
                extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{GROUP}"', 1)
        else:
            extinf = f'#EXTINF:-1 tvg-name="{name}" tvg-logo="{info["logo"]}" group-title="{GROUP}",{name}'
        yeni_ulusal.append([
            info["marker"],
            extinf,
            results[name]
        ])

    # 3. Eski ULUSAL grubunu cikar, diger gruplar aynen kalsin
    digerleri = [r for r in records if not grup_ulusal_mi(grup_bul(r))]
    ulusal_index = None
    for i, r in enumerate(records):
        if grup_ulusal_mi(grup_bul(r)):
            ulusal_index = i
            break

    if ulusal_index is None:
        # ULUSAL yoksa: sarı kutu / ULUSAL yok, en basa ekle ama digerlerini silme
        son_records = yeni_ulusal + digerleri
        print("[BILGI] ULUSAL grubu yoktu, en basa eklendi")
    else:
        onceki_diger_sayisi = sum(1 for r in records[:ulusal_index] if not grup_ulusal_mi(grup_bul(r)))
        son_records = digerleri[:onceki_diger_sayisi] + yeni_ulusal + digerleri[onceki_diger_sayisi:]
        print(f"[BILGI] ULUSAL grubu eski yerine ({onceki_diger_sayisi}. kayit sonrasi) yazildi")

    # 4. Yedek al + yaz
    if os.path.exists(OUTPUT_FILE):
        shutil.copy2(OUTPUT_FILE, OUTPUT_FILE + ".bak")
    sonuc = list(baslik)
    for record in son_records:
        sonuc.extend(record)
    yeni_metin = newline.join(sonuc) + newline
    with open(OUTPUT_FILE, "w", encoding=encoding, newline="") as f:
        f.write(yeni_metin)

    print(f"[TAMAMLANDI] ULUSAL: {len(yeni_ulusal)} / Diger gruplar: {len(digerleri)} kayit korundu - EPG silinmedi")

if __name__ == "__main__":
    main()
