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

def get_episodes(slug):
    found = {}

    # 1. HEPSI ICIN ONCE ILK BOLUM
    ilk_url = f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum"
    try:
        r = requests.get(ilk_url, headers={"User-Agent": UA}, timeout=15)
        if r.status_code == 200 and "bolum" in r.text.lower():
            found[1] = ilk_url
            print(f"    Ilk bolum bulundu: {ilk_url}")
    except Exception as e:
        print(f"    Ilk bolum hatasi: {e}")

    # 2. SONRA NORMAL LISTE
    urls = [
        f"{BASE}/{slug}",
        f"{BASE}/{slug}/bolumler",
        f"{BASE}/{slug}/bolumler?page=2",
        f"{BASE}/{slug}/bolumler?page=3",
        f"{BASE}/{slug}/bolumler?page=4",
        f"{BASE}/{slug}/bolumler?page=5",
    ]
    pat = re.compile(rf'/{re.escape(slug)}/bolumler/{re.escape(slug)}-(?:(\d+)-bolum|(ilk)-bolum)')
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
                        found[n] = f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum"
                    except:
                        pass
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Liste hatasi {url}: {e}")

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
    print("【entity-KANAL D¦canonical_name=KANAL D】 - HEPSI ILK BOLUMDEN BASLAR")
    diziler_data = {}
    for idx, (isim, slug) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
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
            diziler_data[slug] = {"isim": isim_u, "bolumler": bolum_list}
    lines = ["#EXTM3U"]
    for slug, dizi in diziler_data.items():
        grup = dizi["isim"]
        for b in dizi["bolumler"]:
            lines.append(f'#EXTINF:-1 tvg-logo="" group-title="{grup}",{grup} - {b["ad"]}')
            lines.append(b["link"])
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    toplam = sum(len(v["bolumler"]) for v in diziler_data.values())
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
