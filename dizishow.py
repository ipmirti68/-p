import requests
import re
import time
import html

BASE = "https://www.showtv.com.tr"
HEDEF = "dizishowtv.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Sevdan Bir Ates", "https://www.showtv.com.tr/dizi/tanitim/sevdan-bir-ates/3087"),
    ("Kizilcik Serbeti", "https://www.showtv.com.tr/dizi/tanitim/kizilcik-serbeti/2875"),
    ("Muhtemel Ask", "https://www.showtv.com.tr/dizi/tanitim/muhtemel-ask/3072"),
    ("Cevher", "https://www.showtv.com.tr/dizi/tanitim/cevher/3113"),
]

def temiz_url(u):
    u = html.unescape(u).strip()
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(text, slug=""):
    # 1. og:image / twitter:image - en guvenilir afis
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            u = temiz_url(m.group(1))
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")) or "image" in u or "poster" in u or "afis" in u:
                return u
    # 2. Sayfadaki dizi afisi - slug iceren img
    if slug:
        for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
            u = temiz_url(img)
            if slug in u.lower() and ("logo" in u.lower() or "poster" in u.lower() or "afis" in u.lower() or u.endswith((".jpg", ".jpeg", ".png", ".webp"))):
                if "icon" not in u.lower() and "avatar" not in u.lower():
                    return u
    # 3. Ilk buyuk poster img
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        u = temiz_url(img)
        if u.endswith((".jpg", ".jpeg", ".png", ".webp")) and "logo" not in u.lower():
            return u
    return ""

def get_episodes(tanitim_url, slug):
    found = {}
    try:
        r = requests.get(tanitim_url, headers={"User-Agent": UA}, timeout=15)
        text = html.unescape(r.text) if r.status_code == 200 else ""
    except Exception as e:
        print(f"    Tanitim hatasi: {e}")
        return [], ""
    logo = get_logo(text, slug)
    print(f"    Logo: {logo if logo else 'bulunamadi'}")
    hrefs = re.findall(r'href=["\']([^"\']*bolum[^"\']*)["\']', text, re.I)
    for h in hrefs:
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
    for u in re.findall(r'https?://www\.showtv\.com\.tr[^\s"\']*bolum[^\s"\']*', text, re.I):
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
    if not found:
        print(f"    Henuz bolum yok, sadece tanitim var: {tanitim_url}")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum bulundu: {eps[0][0]} ... {eps[-1][0]}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        for pat in [r'https?://[^\s"\']+\.m3u8', r'https?://[^\s"\']*showtv[^\s"\']*\.mp4']:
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
    print("SHOW TV - LOGOLU")
    diziler_data = {}
    for idx, (isim, tanitim_url) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        parts = tanitim_url.rstrip("/").split("/")
        slug = parts[-2] if parts[-1].isdigit() else "dizi"
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u}")
        ep_urls, logo = get_episodes(tanitim_url, slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            m = re.search(r'(\d+)[\.\-_ ]*bolum', ep_url, re.I)
            if "ilk-bolum" in ep_url.lower():
                ep_num = "1"
            elif m:
                ep_num = m.group(1)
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
            diziler_data[isim_u] = {"isim": isim_u, "logo": logo, "bolumler": bolum_list}
    lines = ["#EXTM3U"]
    for isim_u, dizi in diziler_data.items():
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
