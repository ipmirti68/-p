import requests
import re
import time
import html

BASE = "https://www.trt1.com.tr"
HEDEF = "dizitrt.m3u"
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

def genel_logo_mu(u):
    u2 = u.lower()
    return any(x in u2 for x in ["/icons/logo", "logo/16", "favicon", "placeholder", "default", "/logo."])

def get_logo(text, slug=""):
    adaylar = []
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            adaylar.append(temiz_url(m.group(1)))
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        adaylar.append(temiz_url(img))
    for u in adaylar:
        if not u.endswith((".jpg", ".jpeg", ".png", ".webp")):
            continue
        if genel_logo_mu(u):
            continue
        if slug and slug in u.lower():
            print(f"    Logo (dizi): {u}")
            return u
    for u in adaylar:
        if u.endswith((".jpg", ".jpeg", ".png", ".webp")) and not genel_logo_mu(u):
            if any(x in u.lower() for x in ["poster", "banner", "afis", "cover", "dizi"]):
                print(f"    Logo (afis): {u}")
                return u
    print("    Logo bulunamadi - genel TRT logosu atlandi")
    return ""

def gecerli_bolum_mu(u):
    u2 = u.lower()
    # OZET ASLA BOLUM DEGIL
    if "/ozet/" in u2 or "ozet" in u2:
        return False
    if any(x in u2 for x in ["fragman", "tanitim", "foto", "galeri"]):
        return False
    # SADECE /bolum/ olanlar
    if "/bolum/" not in u2:
        return False
    return True

def get_episodes(dizi_url, slug):
    found = {}
    logo = ""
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
                m = re.search(r'/(\d+)-bolum', u, re.I)
                if m:
                    n = int(m.group(1))
                    if 1 <= n <= 500:
                        found[n] = u
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Sayfa hatasi {sayfa}: {e}")
    if 1 not in found:
        for aday in [f"{BASE}/diziler/{slug}/bolum/1-bolum", f"{BASE}/diziler/{slug}/bolum/{slug}-ilk-bolum"]:
            try:
                rr = requests.get(aday, headers={"User-Agent": UA}, timeout=10)
                if rr.status_code == 200:
                    found[1] = aday
                    print(f"    Ilk bolum bulundu: {aday}")
                    break
            except:
                pass
    if not found:
        print("    Bolum bulunamadi - sadece ozet sayfasi var gibi")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} GERCEK bolum: {list(found.keys())}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        print(f"      Sayfa {r.status_code} uzunluk {len(r.text)}")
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
        for key in ["videoUrl", "video_url", "file", "source", "streamUrl", "contentUrl", "videoId", "mediaUrl"]:
            for m in re.finditer(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+)["\']', text, re.I):
                print(f"      JSON {key}: {temiz_url(m.group(1))[:150]}")
        for kw in ["player", "trt", "video"]:
            if kw in text.lower():
                idx = text.lower().find(kw)
                print(f"      DEBUG {kw}: ...{text[max(0,idx-80):idx+200].replace(chr(10),' ')[:250]}")
                break
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("TRT1 - OZET HARIC - LOGOLU")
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
                m = re.search(r'/(\d+)-bolum', ep_url, re.I)
                ep_num = m.group(1) if m else "?"
            print(f"    Bolum {ep_num} -> {ep_url}")
            video = get_real_m3u8(ep_url)
            if video:
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video})
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok")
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
