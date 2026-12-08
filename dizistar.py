import requests
import re
import time
import html
import json

BASE = "https://www.startv.com.tr"
HEDEF = "dizistar.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Baskalarinin Hayati", "https://www.startv.com.tr/dizi/baskalarinin-hayati"),
    ("Tuzlu Kahve", "https://www.startv.com.tr/dizi/tuzlu-kahve"),
    ("Sevdigim Sensin", "https://www.startv.com.tr/dizi/sevdigim-sensin"),
]

def temiz_url(u):
    u = html.unescape(u).strip().strip("\\\"' ")
    # \ ile biten Star linki: /1-bolum\ -> /1-bolum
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
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")):
                print(f"    Logo: {u}")
                return u
    return ""

def gecerli_bolum_mu(u):
    u2 = u.lower()
    if "fragman" in u2:
        return False
    if "foto-galeri" in u2 or "fotograf" in u2 or "galeri" in u2:
        return False
    if "/bolumler/" not in u2 and "/bolum/" not in u2:
        return False
    return True

def get_episodes(dizi_url, slug):
    found = {}
    try:
        r = requests.get(dizi_url, headers={"User-Agent": UA}, timeout=15)
        text = html.unescape(r.text) if r.status_code == 200 else ""
    except Exception as e:
        print(f"    Dizi hatasi: {e}")
        return [], ""
    logo = get_logo(text, slug)
    # Sadece /bolumler/ sayfasini tara - ana sayfadaki galeri karismasin
    for sayfa in [f"{BASE}/dizi/{slug}/bolumler", dizi_url]:
        try:
            rr = requests.get(sayfa, headers={"User-Agent": UA}, timeout=15)
            if rr.status_code != 200:
                continue
            t = html.unescape(rr.text)
            for h in re.findall(r'href=["\']([^"\']+)["\']', t, re.I):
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
            print(f"    Bolum sayfasi hatasi {sayfa}: {e}")
    if not found:
        print("    Bolum bulunamadi")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum bulundu: {eps[0][0]} ... {eps[-1][0]} -> {list(found.keys())}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        print(f"      Sayfa {r.status_code} uzunluk {len(r.text)}")
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        # 1. Direkt m3u8 / mp4
        for pat in [r'https?://[^\s"\'\\]+\.m3u8', r'https?://[^\s"\'\\]+\.mp4']:
            m = re.search(pat, text)
            if m and "fragman" not in m.group(0).lower():
                print(f"      Direkt bulundu: {m.group(0)[:120]}")
                return temiz_url(m.group(0))
        # 2. JSON icinde video / source / file / url
        for key in ["videoUrl", "video_url", "source", "file", "streamUrl", "stream_url", "contentUrl", "mp4", "m3u8"]:
            for m in re.finditer(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+)["\']', text, re.I):
                u = temiz_url(m.group(1))
                if any(x in u.lower() for x in [".m3u8", ".mp4", "startv", "dogus", "cdn"]):
                    print(f"      JSON {key}: {u[:120]}")
                    return u
        # 3. iframe / embed player - icine gir
        for m in re.finditer(r'<iframe[^>]+src=["\']([^"\']+)["\']', text, re.I):
            iframe = temiz_url(m.group(1))
            if "youtube" in iframe.lower() or "facebook" in iframe.lower():
                continue
            print(f"      iframe deneniyor: {iframe[:120]}")
            try:
                r2 = requests.get(iframe, headers={"User-Agent": UA, "Referer": bolum_url}, timeout=15)
                t2 = html.unescape(r2.text)
                mm = re.search(r'https?://[^\s"\'\\]+\.m3u8', t2)
                if mm:
                    return temiz_url(mm.group(0))
                mm2 = re.search(r'https?://[^\s"\'\\]+\.mp4', t2)
                if mm2:
                    return temiz_url(mm2.group(0))
            except Exception as e:
                print(f"      iframe hatasi: {e}")
        # 4. Debug: sayfada video kelimesi var mi?
        for kw in ["player", "video", "m3u8", "mp4", "dailymotion", "youtube"]:
            if kw in text.lower():
                idx = text.lower().find(kw)
                print(f"      DEBUG {kw}: ...{text[max(0,idx-80):idx+180].replace(chr(10),' ')[:250]}")
                break
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("STAR TV - DEBUG DUZELTMELI")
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
