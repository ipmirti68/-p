import requests
import re
import time
import html

BASE = "https://www.trt1.com.tr"
HEDEF = "dizitrt1.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2
WORKER = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="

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
            if any(x in u.lower() for x in ["poster", "banner", "afis", "cover", "dizi", "headline"]):
                print(f"    Logo (afis): {u}")
                return u
    print("    Logo bulunamadi - genel TRT logosu atlandi")
    return ""

def gecerli_bolum_mu(u):
    u2 = u.lower()
    if "/ozet/" in u2 or "ozet" in u2:
        return False
    if any(x in u2 for x in ["fragman", "tanitim", "foto", "galeri"]):
        return False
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
        aday = f"{BASE}/diziler/{slug}/bolum/1-bolum"
        try:
            rr = requests.get(aday, headers={"User-Agent": UA}, timeout=10)
            if rr.status_code == 200:
                found[1] = aday
                print(f"    Ilk bolum bulundu: {aday}")
        except:
            pass
    if not found:
        print("    Bolum bulunamadi")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} GERCEK bolum: {list(found.keys())}")
    return [u for _, u in eps], logo

def get_video(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            print(f"      Sayfa {r.status_code}")
            return None
        text = html.unescape(r.text)
        # 1. Dogrudan m3u8 varsa onu al
        m = re.search(r'https?://[^\s"\'\\]+\.m3u8', text)
        if m:
            u = temiz_url(m.group(0))
            print(f"      Direkt m3u8: {u}")
            return u
        # 2. TRT = YouTube ID - contentUrl / embed / watch
        for pat in [
            r'contentUrl["\']?\s*[:=]\s*["\']https?://www\.youtube\.com/watch\?v=([A-Za-z0-9\-_]{11})',
            r'https?://www\.youtube\.com/watch\?v=([A-Za-z0-9\-_]{11})',
            r'https?://youtu\.be/([A-Za-z0-9\-_]{11})',
            r'youtube\.com/embed/([A-Za-z0-9\-_]{11})',
        ]:
            mm = re.search(pat, text, re.I)
            if mm:
                ytid = mm.group(1)
                video = f"{WORKER}{ytid}"
                print(f"      YouTube ID: {ytid} -> {video}")
                return video
        print("      Video / YouTube ID yok")
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("TRT1 - YOUTUBE ID -> WORKER - LOGOLU")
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
            video = get_video(ep_url)
            if video:
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video})
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok - ATLANDI")
            time.sleep(BEKLEME)
        # Kucukten buyuge sirala - 1, 188...196
        bolum_list = sorted(bolum_list, key=lambda b: int(re.search(r'(\d+)', b["ad"]).group(1)))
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
