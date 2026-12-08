import requests
import re
import time
import html

BASE = "https://www.nowtv.com.tr"
HEDEF = "dizinow.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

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
    u = html.unescape(u).strip().strip("\\\"' ")
    u = u.rstrip("\\")
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(text, slug=""):
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            u = temiz_url(m.group(1))
            print(f"    Logo: {u}")
            return u
    return ""

def gecerli_bolum_mu(u):
    u2 = u.lower()
    # Haber / galeri / fragman asla bolum degil
    if any(x in u2 for x in ["/haber", "haber/", "fragman", "foto", "galeri", "tanitim", "ozet"]):
        return False
    if "bolum" not in u2 and "/izle" not in u2:
        return False
    return True

def get_episodes(dizi_url, slug):
    found = {}
    logo = ""
    try:
        r = requests.get(dizi_url, headers={"User-Agent": UA}, timeout=15)
        print(f"    Izle sayfasi {r.status_code} uzunluk {len(r.text)}")
        text = html.unescape(r.text) if r.status_code == 200 else ""
    except Exception as e:
        print(f"    Dizi hatasi: {e}")
        return [], ""
    logo = get_logo(text, slug)

    # DEBUG - sayfada ne var?
    print("    --- DEBUG href ornekleri ---")
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', text, re.I)
    for h in hrefs[:40]:
        print(f"      href: {temiz_url(h)}")
    print("    --- DEBUG bolum / episode / api gecen satirlar ---")
    for kw in ["bolum", "episode", "Bolum", "api/", "nowtv", "videoId", "contentId"]:
        for m in re.finditer(kw, text):
            s = text[max(0, m.start()-100):m.start()+200].replace("\n", " ").replace("\r", " ")
            print(f"      [{kw}] ...{s[:280]}")
            break
    print("    --- DEBUG son ---")

    # 1. href bolum linkleri - haber haric
    for h in hrefs:
        u = temiz_url(h)
        if not gecerli_bolum_mu(u):
            continue
        # Sadece kendi dizisinin linki
        if slug.lower() not in u.lower():
            continue
        if "ilk-bolum" in u.lower():
            found[1] = u
            continue
        m = re.search(r'(\d+)[\.\-_ ]*bolum', u, re.I)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 500:
                found[n] = u
    # 2. Ham metindeki /Slug/...bolum... linkleri
    for u in re.findall(r'https?://www\.nowtv\.com\.tr[^\s"\'\\]+', text, re.I):
        u = temiz_url(u)
        if not gecerli_bolum_mu(u):
            continue
        if slug.lower() not in u.lower():
            continue
        if "ilk-bolum" in u.lower():
            found[1] = u
            continue
        m = re.search(r'(\d+)[\.\-_ ]*bolum', u, re.I)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 500:
                found[n] = u
    # 3. API linki sayfada varsa dene
    for api in re.findall(r'https?://[^\s"\'\\]*api[^\s"\'\\]*', text, re.I):
        print(f"    API adayi: {temiz_url(api)[:150]}")
        break

    if not found:
        print("    Bolum bulunamadi")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum: {list(found.keys())}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        print(f"      Bolum sayfasi {r.status_code} uzunluk {len(r.text)}")
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        tum = []
        for m in re.finditer(r'https?://[^\s"\'\\]+\.m3u8', text):
            u = temiz_url(m.group(0))
            if u not in tum and "fragman" not in u.lower():
                tum.append(u)
        for i, u in enumerate(tum):
            print(f"      m3u8 [{i}]: {u}")
        if tum:
            return tum[0]
        for key in ["videoUrl", "video_url", "file", "source", "streamUrl", "contentUrl", "videoId"]:
            for m in re.finditer(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+)["\']', text, re.I):
                print(f"      JSON {key}: {temiz_url(m.group(1))[:150]}")
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("NOW TV - DEBUG DUZELTMELI")
    diziler_data = {}
    for idx, (isim, dizi_url) in enumerate(ELLE, 1):
        isim_u = html.unescape(isim).strip().upper()
        slug = dizi_url.rstrip("/").split("/")[-2]
        print(f"\n[{idx}/{len(ELLE)}] {isim_u} - {slug}")
        ep_urls, logo = get_episodes(dizi_url, slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            if "ilk-bolum" in ep_url.lower():
                ep_num = "1"
            else:
                m = re.search(r'(\d+)[\.\-_ ]*bolum', ep_url, re.I)
                ep_num = m.group(1) if m else "?"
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
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(ELLE)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
