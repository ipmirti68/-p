import requests
import re
import time
import html

BASE = "https://www.showtv.com.tr"
HEDEF = "dizishowtv.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

# ad, tanitim linki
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

def get_episodes(tanitim_url, slug):
    found = {}
    # 1. Tanitim sayfasi
    try:
        r = requests.get(tanitim_url, headers={"User-Agent": UA}, timeout=15)
        text = html.unescape(r.text) if r.status_code == 200 else ""
    except Exception as e:
        print(f"    Tanitim hatasi: {e}")
        return []

    # ShowTV bolum link desenleri - hepsini topla
    # /dizi/bolum/..., /dizi/tanitim/.../bolum, ...-bolum, ...-ilk-bolum
    hrefs = re.findall(r'href=["\']([^"\']*bolum[^"\']*)["\']', text, re.I)
    for h in hrefs:
        u = temiz_url(h)
        if "fragman" in u.lower():
            continue
        # ilk bolum -> 1
        if "ilk-bolum" in u.lower() or "ilk_bolum" in u.lower():
            found[1] = u
            continue
        m = re.search(r'(\d+)[\.\-_ ]*bolum', u, re.I)
        if m:
            try:
                n = int(m.group(1))
                # 3087 gibi tanitim ID'si bolum numarasi olmasin
                if n > 500:
                    continue
                found[n] = u
            except:
                pass

    # 2. Sayfadaki ham bolum linkleri (href disi JSON icinde de olabilir)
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

    # 3. CEVHER / YENI DIZI: henuz bolum yoksa tanitim sayfasinda ilk bolum dene
    if not found:
        print(f"    Henuz bolum yok, sadece tanitim var: {tanitim_url}")
        return []

    eps = sorted(found.items())
    print(f"    {len(eps)} bolum bulundu: {eps[0][0]} ... {eps[-1][0]}")
    return [u for _, u in eps]

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        # ShowTV m3u8 varyasyonlari
        for pat in [
            r'https?://[^\s"\']+\.m3u8',
            r'https?://[^\s"\']*showtv[^\s"\']*\.mp4',
        ]:
            m = re.search(pat, text)
            if m and "fragman" not in m.group(0).lower():
                return m.group(0)
        # embed / player linki varsa icine gir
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
    print("SHOW TV - TANITIMDAN BOLUM TOPLA")
    diziler_data = {}
    for idx, (isim, tanitim_url) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        slug = tanitim_url.rstrip("/").split("/")[-2] if tanitim_url.rstrip("/").split("/")[-1].isdigit() else "dizi"
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u}")
        print(f"    Tanitim: {tanitim_url}")
        ep_urls = get_episodes(tanitim_url, slug)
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
            diziler_data[isim_u] = {"isim": isim_u, "bolumler": bolum_list}
    lines = ["#EXTM3U"]
    for isim_u, dizi in diziler_data.items():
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
