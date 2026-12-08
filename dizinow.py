import requests
import re
import time
import html

BASE = "https://www.nowtv.com.tr"
HEDEF = "dizinow.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

# Elle garanti listesi - otomatik kesif bunlara eklenir
ELLE = [
    ("Yeralti", "https://www.nowtv.com.tr/Yeralti/izle"),
    ("Omur Usta", "https://www.nowtv.com.tr/Omur-Usta/izle"),
    ("Anne Yarisi", "https://www.nowtv.com.tr/Anne-Yarisi/izle"),
    ("Halef Koklerin Cagrisi", "https://www.nowtv.com.tr/Halef-Koklerin-Cagrisi/izle"),
    ("Sevdam Karadeniz", "https://www.nowtv.com.tr/Sevdam-Karadeniz/izle"),
    ("Sapkaci Kadinlar", "https://www.nowtv.com.tr/Sapkaci-Kadinlar/izle"),
    ("Adana Ayazi", "https://www.nowtv.com.tr/Adana-Ayazi/izle"),
]

def temiz_url(u):
    u = html.unescape(u).strip()
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(text, slug=""):
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            u = temiz_url(m.group(1))
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")) or "image" in u or "poster" in u:
                print(f"    Logo: {u}")
                return u
    if slug:
        for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
            u = temiz_url(img)
            if slug.lower() in u.lower() and u.endswith((".jpg", ".jpeg", ".png", ".webp")):
                if "icon" not in u.lower() and "avatar" not in u.lower():
                    print(f"    Logo: {u}")
                    return u
    print("    Logo bulunamadi")
    return ""

def kesfet_yeni_diziler():
    # NOW ana dizi sayfalarini tara - yeni dizi eklenince kendi gelsin
    aday_sayfalar = [
        f"{BASE}/diziler",
        f"{BASE}/dizi",
        f"{BASE}/",
    ]
    bulunan = {}
    for sayfa in aday_sayfalar:
        try:
            r = requests.get(sayfa, headers={"User-Agent": UA}, timeout=15)
            if r.status_code != 200:
                continue
            text = html.unescape(r.text)
            for m in re.findall(r'href=["\'](/[^"\']+/izle)["\']', text, re.I):
                u = temiz_url(m)
                slug = u.rstrip("/").split("/")[-2] if u.rstrip("/").endswith("/izle") else ""
                if not slug or slug.lower() in ["dizi", "diziler", "canli", "canli-yayin"]:
                    continue
                # Adı slug'dan üret: Yeralti -> YERALTI, Halef-Koklerin-Cagrisi -> HALEF...
                ad = slug.replace("-", " ").strip()
                if slug not in bulunan:
                    bulunan[slug] = (ad, u)
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Kesif hatasi {sayfa}: {e}")
    print(f"    Kesif: {len(bulunan)} dizi bulundu")
    return list(bulunan.values())

def get_episodes(dizi_url, slug):
    found = {}
    try:
        r = requests.get(dizi_url, headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            print(f"    Dizi sayfasi {r.status_code}")
            return [], ""
        text = html.unescape(r.text)
    except Exception as e:
        print(f"    Dizi hatasi: {e}")
        return [], ""
    logo = get_logo(text, slug)

    # 1. ILK BOLUM - hepsi icin once dene
    ilk_adaylar = [
        f"{BASE}/{slug}/izle",
        f"{BASE}/{slug}/ilk-bolum/izle",
        f"{BASE}/{slug}/1-bolum/izle",
    ]
    for ilk_url in ilk_adaylar:
        try:
            rr = requests.get(ilk_url, headers={"User-Agent": UA}, timeout=10)
            if rr.status_code == 200 and "bolum" in rr.text.lower():
                # izle sayfasi ilk bolum degilse bile listede ilk bolum linki aranacak, burada sadece varligi kontrol
                pass
        except:
            pass

    # 2. Sayfadaki bolum linkleri
    for h in re.findall(r'href=["\']([^"\']*bolum[^"\']*)["\']', text, re.I):
        u = temiz_url(h)
        if "fragman" in u.lower():
            continue
        if "ilk-bolum" in u.lower():
            found[1] = u
            continue
        m = re.search(r'(\d+)[\.\-_ ]*bolum', u, re.I)
        if m:
            try:
                n = int(m.group(1))
                if n > 500:
                    continue
                found[n] = u
            except:
                pass
    for u in re.findall(r'https?://www\.nowtv\.com\.tr[^\s"\']*bolum[^\s"\']*', text, re.I):
        u = temiz_url(u)
        if "fragman" in u.lower():
            continue
        if "ilk-bolum" in u.lower():
            found[1] = u
            continue
        m = re.search(r'(\d+)[\.\-_ ]*bolum', u, re.I)
        if m:
            try:
                n = int(m.group(1))
                if n > 500:
                    continue
                found[n] = u
            except:
                pass

    # 3. Bolum listesi sayfasi varsa tara
    for ek in ["/bolumler", "/bolumleri"]:
        try:
            r2 = requests.get(f"{BASE}/{slug}{ek}", headers={"User-Agent": UA}, timeout=10)
            if r2.status_code == 200:
                t2 = html.unescape(r2.text)
                for h in re.findall(r'href=["\']([^"\']*bolum[^"\']*)["\']', t2, re.I):
                    u = temiz_url(h)
                    if "fragman" in u.lower():
                        continue
                    if "ilk-bolum" in u.lower():
                        found[1] = u
                        continue
                    m = re.search(r'(\d+)[\.\-_ ]*bolum', u, re.I)
                    if m:
                        try:
                            n = int(m.group(1))
                            if n > 500:
                                continue
                            found[n] = u
                        except:
                            pass
        except:
            pass

    if not found:
        print("    Bolum bulunamadi - tek izle sayfasi olabilir, video deneniyor")
        return [dizi_url], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum bulundu: {eps[0][0]} ... {eps[-1][0]}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        for pat in [r'https?://[^\s"\']+\.m3u8', r'https?://[^\s"\']+\.mp4']:
            m = re.search(pat, text)
            if m and "fragman" not in m.group(0).lower():
                return m.group(0)
        m2 = re.search(r'<link[^>]+itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)["\']', text)
        if m2:
            embed = temiz_url(m2.group(1))
            r2 = requests.get(embed, headers={"User-Agent": UA, "Referer": BASE}, timeout=15)
            m3 = re.search(r'https?://[^\s"\']+\.m3u8', r2.text)
            if m3:
                return m3.group(0)
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("NOW TV - OTOMATIK KESIF + LOGOLU")
    # Elle + kesif birlestir, slug'a gore tekille
    tum = {}
    for ad, url in ELLE:
        slug = url.rstrip("/").split("/")[-2]
        tum[slug] = (ad, url)
    for ad, url in kesfet_yeni_diziler():
        slug = url.rstrip("/").split("/")[-2]
        if slug not in tum:
            tum[slug] = (ad, url)
            print(f"    YENI DIZI KESFEDILDI: {ad} - {url}")
    DIZILER = list(tum.values())
    print(f"TOPLAM {len(DIZILER)} DIZI")
    diziler_data = {}
    for idx, (isim, dizi_url) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        slug = dizi_url.rstrip("/").split("/")[-2]
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        ep_urls, logo = get_episodes(dizi_url, slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            if "ilk-bolum" in ep_url.lower():
                ep_num = "1"
            else:
                m = re.search(r'(\d+)[\.\-_ ]*bolum', ep_url, re.I)
                ep_num = m.group(1) if m else ("1" if ep_url == dizi_url else "?")
            video = get_real_m3u8(ep_url)
            if video:
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video})
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok -> {ep_url}")
            time.sleep(BEKLEME)
        if bolum_list:
            diziler_data[slug] = {"isim": isim_u, "logo": logo, "bolumler": bolum_list}
    lines = ["#EXTM3U"]
    for slug, dizi in diziler_data.items():
        grup = dizi["isim"]
        logo = dizi.get("logo", "")
        for b in dizi["bolumler"]:
            lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{grup} - {b["ad"]}')
            lines.append(b["link"])
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    toplam = sum(len(v["bolumler"]) for v in diziler_data.values())
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
