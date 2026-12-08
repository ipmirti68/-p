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

def bolumleri_topla(text):
    found = {}
    for h in re.findall(r'href=["\']([^"\']+)["\']', text, re.I):
        u = temiz_url(h)
        u2 = u.lower()
        if "fragman" in u2 or "foto" in u2 or "galeri" in u2:
            continue
        if "/bolumler/" not in u2:
            continue
        if "ilk-bolum" in u2:
            found[1] = u
            continue
        m = re.search(r'/(\d+)-bolum', u, re.I)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 500:
                found[n] = u
    # RSC icindeki bolum linkleri de
    for u in re.findall(r'https?://www\.startv\.com\.tr/dizi/[^\s"\'\\]+?/bolumler/\d+-bolum', text, re.I):
        u = temiz_url(u)
        m = re.search(r'/(\d+)-bolum', u, re.I)
        if m:
            found[int(m.group(1))] = u
    return found

def get_episodes(dizi_url, slug):
    found = {}
    logo = ""
    for sayfa in [f"{BASE}/dizi/{slug}/bolumler", dizi_url, f"{BASE}/dizi/{slug}"]:
        try:
            r = requests.get(sayfa, headers={"User-Agent": UA}, timeout=15)
            print(f"    Sayfa {sayfa} -> {r.status_code}")
            if r.status_code != 200:
                continue
            text = html.unescape(r.text)
            if not logo:
                logo = get_logo(text, slug)
            f2 = bolumleri_topla(text)
            found.update(f2)
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Sayfa hatasi: {e}")
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum: {list(found.keys())}")
    return [u for _, u in eps], logo

def rsc_coz(text):
    # self.__next_f.push([1,"..."]) bloklarini birlestir
    parcalar = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', text, re.S)
    if not parcalar:
        return text
    birlesik = ""
    for p in parcalar:
        try:
            birlesik += json.loads('"' + p + '"')
        except:
            birlesik += p
    return birlesik

def get_real_m3u8(bolum_url):
    print(f"      Kaziniyor: {bolum_url}")
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        print(f"      Sayfa {r.status_code} uzunluk {len(r.text)}")
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)
        rsc = rsc_coz(text)
        print(f"      RSC uzunluk {len(rsc)}")

        # 1. RSC + HTML icinde direkt m3u8 / mp4
        for pat in [r'https?://[^\s"\'\\]+\.m3u8', r'https?://[^\s"\'\\]+\.mp4']:
            for m in re.finditer(pat, rsc + "\n" + text):
                u = temiz_url(m.group(0))
                if "fragman" not in u.lower():
                    print(f"      Direkt video: {u}")
                    return u

        # 2. RSC icinde dyg / video / stream / content anahtarlari - cevresiyle yazdir
        print("      --- RSC video ipuclari ---")
        for kw in ["dyg", "video", "stream", "m3u8", "contentId", "content_id", "episode", "media", "player", "api", "cdn", "token"]:
            for m in re.finditer(re.escape(kw), rsc, re.I):
                s = rsc[max(0, m.start()-250):m.start()+350].replace("\n", " ")
                print(f"      [{kw}] ...{s[:550]}")
                break

        # 3. RSC icindeki tum URL'ler - api / player / video icerenler
        print("      --- RSC URL'ler ---")
        for u in sorted(set(re.findall(r'https?://[^\s"\'\\]+', rsc))):
            u2 = u.lower()
            if any(x in u2 for x in ["api", "player", "video", "dyg", "cdn", "stream", "embed"]):
                print(f"      RSC url: {temiz_url(u)[:250]}")

        # 4. RSC'de bulunan ID'lerle DYG API denemesi
        ids = sorted(set(re.findall(r'["\'](?:contentId|content_id|videoId|video_id|episodeId|episode_id|mediaId|media_id|id)["\']?\s*[:=]\s*["\']?([A-Za-z0-9\-_]{6,})', rsc)))
        print(f"      RSC ID adaylari: {ids[:10]}")
        for vid in ids[:5]:
            for api in [
                f"https://player-assets.dygdigital.com/prod/api/{vid}",
                f"https://api.dygdigital.com/video/{vid}",
                f"https://www.startv.com.tr/api/video/{vid}",
            ]:
                try:
                    r2 = requests.get(api, headers={"User-Agent": UA, "Referer": bolum_url}, timeout=10)
                    if r2.status_code == 200:
                        t2 = html.unescape(r2.text)
                        mm = re.search(r'https?://[^\s"\'\\]+\.m3u8', t2)
                        if mm:
                            return temiz_url(mm.group(0))
                        if "m3u8" in t2.lower() or "mp4" in t2.lower():
                            print(f"      API {api} -> {t2[:300]}")
                except:
                    pass
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("STAR TV - RSC COZUMU + VIDEO YOKSA YAZMA")
    diziler_data = {}
    for idx, (isim, dizi_url) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        slug = dizi_url.rstrip("/").split("/")[-1]
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        ep_urls, logo = get_episodes(dizi_url, slug)
        if not ep_urls:
            print("    Bolum yok - atlandi")
            continue
        bolum_list = []
        for ep_url in ep_urls:
            if "ilk-bolum" in ep_url.lower():
                ep_num = "1"
            else:
                m = re.search(r'/(\d+)-bolum', ep_url, re.I)
                ep_num = m.group(1) if m else "?"
            video = get_real_m3u8(ep_url)
            if video and (".m3u8" in video or ".mp4" in video):
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video})
                print(f"    Bolum {ep_num} OK -> {video[:100]}")
            else:
                print(f"    Bolum {ep_num} video yok - ATLANDI")
            time.sleep(BEKLEME)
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
