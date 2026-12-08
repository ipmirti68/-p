import requests
import re
import time
import html

BASE = "https://www.trt1.com.tr"
HEDEF = "dizitrt1.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Teskilat", "https://www.trt1.com.tr/diziler/teskilat"),
    ("Mehmed Fetihler Sultani", "https://www.trt1.com.tr/diziler/mehmed-fetihler-sultani"),
    ("Evlilik Guzeldir", "https://www.trt1.com.tr/diziler/evlilik-guzeldir"),
    ("Tasacak Bu Deniz", "https://www.trt1.com.tr/diziler/tasacak-bu-deniz"),
    ("Gonul Dagi", "https://www.trt1.com.tr/diziler/gonul-dagi"),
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
            if slug in u.lower() and u.endswith((".jpg", ".jpeg", ".png", ".webp")):
                if "icon" not in u.lower() and "avatar" not in u.lower():
                    print(f"    Logo: {u}")
                    return u
    print("    Logo bulunamadi")
    return ""

def gecerli_bolum_mu(u):
    u2 = u.lower()
    if "fragman" in u2 or "tanitim" in u2 or "foto" in u2 or "galeri" in u2:
        return False
    if "bolum" not in u2 and "bolumler" not in u2:
        return False
    return True

def get_episodes(dizi_url, slug):
    found = {}
    logo = ""
    # Dizi + bolumler sayfasini tara
    for sayfa in [dizi_url, f"{BASE}/diziler/{slug}/bolumler", f"{BASE}/diziler/{slug}"]:
        try:
            r = requests.get(sayfa, headers={"User-Agent": UA}, timeout=15)
            if r.status_code != 200:
                continue
            text = html.unescape(r.text)
            if not logo:
                logo = get_logo(text, slug)
            for h in re.findall(r'href=["\']([^"\']+)["\']', text, re.I):
                u = temiz_url(h)
                if not gecerli_bolum_mu(u):
                    continue
                if "ilk-bolum" in u.lower():
                    found[1] = u
                    continue
                m = re.search(r'/(\d+)[\.\-_ ]*bolum', u, re.I)
                if m:
                    n = int(m.group(1))
                    if 1 <= n <= 500:
                        found[n] = u
                else:
                    # TRT1 bazen /bolum/ID seklinde verir, sayi yoksa atla
                    pass
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Sayfa hatasi {sayfa}: {e}")
    # ILK BOLUM garantisi - hepsi icin dene
    if 1 not in found:
        for aday in [f"{BASE}/diziler/{slug}/ilk-bolum", f"{BASE}/diziler/{slug}/bolumler/{slug}-ilk-bolum"]:
            try:
                rr = requests.get(aday, headers={"User-Agent": UA}, timeout=10)
                if rr.status_code == 200 and "bolum" in rr.text.lower():
                    found[1] = aday
                    print(f"    Ilk bolum bulundu: {aday}")
                    break
            except:
                pass
    if not found:
        print("    Bolum bulunamadi")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum bulundu: {eps[0][0]} ... {eps[-1][0]} -> {list(found.keys())[:10]}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        for pat in [r'https?://[^\s"\'\\]+\.m3u8', r'https?://[^\s"\'\\]+\.mp4']:
            m = re.search(pat, text)
            if m and "fragman" not in m.group(0).lower():
                return temiz_url(m.group(0))
        for key in ["videoUrl", "video_url", "source", "file", "streamUrl", "contentUrl"]:
            for m in re.finditer(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+)["\']', text, re.I):
                u = temiz_url(m.group(1))
                if any(x in u.lower() for x in [".m3u8", ".mp4", "trt", "cdn"]):
                    return u
        for m in re.finditer(r'<iframe[^>]+src=["\']([^"\']+)["\']', text, re.I):
            iframe = temiz_url(m.group(1))
            if "youtube" in iframe.lower():
                continue
            try:
                r2 = requests.get(iframe, headers={"User-Agent": UA, "Referer": bolum_url}, timeout=15)
                mm = re.search(r'https?://[^\s"\'\\]+\.m3u8', html.unescape(r2.text))
                if mm:
                    return temiz_url(mm.group(0))
            except:
                pass
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("TRT1 - LOGOLU - ILK BOLUMDEN BASLAR")
    diziler_data = {}
    for idx, (isim, dizi_url) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        slug = dizi_url.rstrip("/").split("/")[-1]
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        ep_urls, logo = get_episodes(dizi_url, slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            if "ilk-bolum" in ep_url.lower():
                ep_num = "1"
            else:
                m = re.search(r'/(\d+)[\.\-_ ]*bolum', ep_url, re.I)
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
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
