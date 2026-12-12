import requests
import re
import time
import html

BASE = "https://www.kanald.com.tr"
HEDEF = "dizikanald.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Uzak Sehir", "uzak-sehir"),
    ("Guller ve Gunahlar", "guller-ve-gunahlar"),
    ("Haysiyet", "haysiyet"),
    ("Karakuyu", "karakuyu"),
    ("Susuz Yaz", "susuz-yaz"),
    ("Daha 17", "daha-17"),
]

def temiz_url(u):
    u = html.unescape(u).strip()
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(slug):
    try:
        r = requests.get(f"{BASE}/{slug}", headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return ""
        text = html.unescape(r.text)
    except Exception as e:
        print(f"    Logo hatasi: {e}")
        return ""
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            u = temiz_url(m.group(1))
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")) or "image" in u or "poster" in u:
                print(f"    Logo: {u}")
                return u
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        u = temiz_url(img)
        if slug in u.lower() and u.endswith((".jpg", ".jpeg", ".png", ".webp")):
            if "icon" not in u.lower() and "avatar" not in u.lower():
                print(f"    Logo: {u}")
                return u
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        u = temiz_url(img)
        if u.endswith((".jpg", ".jpeg", ".png", ".webp")) and "logo" not in u.lower():
            print(f"    Logo: {u}")
            return u
    print("    Logo bulunamadi")
    return ""

def get_episodes(slug):
    found = {}

    # 1. ILK BOLUM - her zaman 1 numaradir
    ilk_url = f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum"
    try:
        r = requests.get(ilk_url, headers={"User-Agent": UA}, timeout=15)
        if r.status_code == 200 and "bolum" in r.text.lower():
            found[1] = ilk_url
            print(f"    Ilk bolum bulundu: {ilk_url}")
    except Exception as e:
        print(f"    Ilk bolum hatasi: {e}")

    # 2. LISTE SAYFALARI
    urls = [
        f"{BASE}/{slug}",
        f"{BASE}/{slug}/bolumler",
        f"{BASE}/{slug}/bolumler?page=2",
        f"{BASE}/{slug}/bolumler?page=3",
        f"{BASE}/{slug}/bolumler?page=4",
        f"{BASE}/{slug}/bolumler?page=5",
    ]
    # SADECE /bolumler/slug-N-bolum ve /bolumler/slug-ilk-bolum
    # fragman / sahne / ozet / foto-galeri ASLA alinmaz
    pat = re.compile(rf'/{re.escape(slug)}/bolumler/{re.escape(slug)}-(?:(\d+)-bolum|(ilk)-bolum)(?:["\'?#]|$)')
    for url in urls:
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=15)
            if r.status_code != 200:
                continue
            text = html.unescape(r.text)
            for num, ilk in pat.findall(text):
                if ilk:
                    found[1] = f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum"
                else:
                    try:
                        n = int(num)
                        # 0 ve sacma buyuk sayilari alma
                        if 1 <= n <= 500:
                            found[n] = f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum"
                    except:
                        pass
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Liste hatasi {url}: {e}")

    # 3. DIREKT YOKLAMA - liste gec kalirsa bile bulur
    # Ama fragman sayfasini bolum sanmamak icin sayfada video + "bolum" kontrolu yapilir
    bos = 0
    for n in range(1, 51):
        if n in found:
            bos = 0
            continue
        test_url = f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum"
        try:
            r = requests.get(test_url, headers={"User-Agent": UA}, timeout=15)
            txt = r.text.lower()
            # Fragman sayfasinda "fragman" gecer, bolum videosu olmaz
            # Gercek bolum sayfasinda m3u8 / embedURL olur
            if r.status_code == 200 and "kanaldvod" in txt or "embedurl" in txt:
                found[n] = test_url
                print(f"    Direkt bulundu: {test_url}")
                bos = 0
            else:
                bos += 1
        except Exception:
            bos += 1
        if n > 2 and bos >= 5:
            break
        time.sleep(BEKLEME)

    if found:
        eps = sorted(found.items())
        print(f"    {len(eps)} gercek bolum: {eps[0][0]} ... {eps[-1][0]}")
        return [u for _, u in eps]
    print("    Gercek bolum bulunamadi")
    return []

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        # Fragman videosunu alma
        if "fragman" in bolum_url.lower():
            return None
        m = re.search(r'https?://kanaldvod\.duhnet\.tv/[^\s"\']+\.m3u8', text)
        if m:
            return m.group(0)
        m2 = re.search(r'<link[^>]+itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)["\']', text)
        if m2:
            embed = m2.group(1)
            if embed.startswith("//"):
                embed = "https:" + embed
            r2 = requests.get(embed, headers={"User-Agent": UA, "Referer": BASE}, timeout=15)
            m3 = re.search(r'https?://[^\s"\']+\.m3u8', r2.text)
            if m3:
                return m3.group(0)
        m4 = re.search(r'https?://[^\s"\']+\.m3u8', text)
        if m4 and "fragman" not in m4.group(0).lower():
            return m4.group(0)
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("KANAL D - LOGOLU - HEPSI ILK BOLUMDEN BASLAR")
    diziler_data = {}
    for idx, (isim, slug) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        logo = get_logo(slug)
        ep_urls = get_episodes(slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            m = re.search(r'-(\d+)-bolum', ep_url)
            if m:
                ep_num = m.group(1)
            elif "-ilk-bolum" in ep_url:
                ep_num = "1"
            else:
                ep_num = "?"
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
