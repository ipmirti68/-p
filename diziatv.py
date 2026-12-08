import requests
import re
import time
import html

HEDEF = "diziatv.m3u"
BEKLEME = 0.1
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BASE = "https://www.atv.com.tr"

def temiz_url(u):
    u = html.unescape(u).strip()
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    # ATV logo: ?u= icinde gercek link varsa onu al, yoksa ? sonrasini at
    if "?u=" in u:
        u = u.split("?u=", 1)[1]
        u = html.unescape(u)
    if "?" in u:
        u = u.split("?", 1)[0]
    return u

def get_series_logo(slug, liste_logosu=""):
    # 1. Liste logosu saglamsa once onu kullan
    if liste_logosu:
        u = temiz_url(liste_logosu)
        if u.endswith((".jpg", ".jpeg", ".png", ".webp")) and "placeholder" not in u.lower() and "blank" not in u.lower():
            return u
    # 2. Dizi sayfasindan og:image / afis
    try:
        r = requests.get(f"{BASE}/{slug}", headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return liste_logosu
        text = html.unescape(r.text)
        for pat in [
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        ]:
            m = re.search(pat, text, re.I)
            if m:
                u = temiz_url(m.group(1))
                if u.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    print(f"    Logo (og:image): {u}")
                    return u
        # 3. Slug iceren afis img
        for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
            u = temiz_url(img)
            if slug in u.lower() and u.endswith((".jpg", ".jpeg", ".png", ".webp")):
                if "icon" not in u.lower() and "avatar" not in u.lower():
                    print(f"    Logo (afis): {u}")
                    return u
    except Exception as e:
        print(f"    Logo hatasi: {e}")
    return temiz_url(liste_logosu) if liste_logosu else ""

def get_all_series():
    series_dict = {}
    url = f"{BASE}/diziler"
    try:
        print("GUNCEL DIZILER taraniyor...")
        r = requests.get(url, headers={"User-Agent": UA}, timeout=10)
        pattern = r'<a href="/([^"]+)"[^>]*?class="[^"]*blankpage[^"]*"[^>]*?>.*?<img[^>]*?src="([^"]+)"[^>]*?alt="([^"]+)"'
        matches = re.findall(pattern, r.text, re.DOTALL)
        for slug, logo, name in matches:
            if any(x in slug.lower() for x in ["canli-yayin", "fragman", "programlar", "haber"]):
                continue
            clean_logo = temiz_url(logo)
            if slug not in series_dict:
                series_dict[slug] = {
                    "name": name.strip(),
                    "slug": slug,
                    "url": f"{BASE}/{slug}",
                    "logo": clean_logo,
                    "limit": 0,
                }
        print(f"  {len(series_dict)} guncel dizi bulundu")
    except Exception as e:
        print(f"  Hata: {e}")
    return list(series_dict.values())

def get_episodes(series_slug, limit=0):
    episodes = []
    try:
        bolumler_url = f"{BASE}/{series_slug}/bolumler"
        r = requests.get(bolumler_url, headers={"User-Agent": UA}, timeout=10)
        dropdown_pattern = r'<option[^>]*value="/([^/]+)/(\d+)-bolum/izle"[^>]*>'
        dropdown_matches = re.findall(dropdown_pattern, r.text)
        for slug, ep_num_str in dropdown_matches:
            if slug == series_slug:
                episodes.append((f"{BASE}/{slug}/{ep_num_str}-bolum/izle", int(ep_num_str)))
        if not episodes:
            print("    Dropdown yok, tek tek kontrol ediliyor...")
            for i in range(1, 101):
                test_url = f"{BASE}/{series_slug}/{i}-bolum/izle"
                try:
                    test_r = requests.head(test_url, headers={"User-Agent": UA}, timeout=3, allow_redirects=True)
                    if test_r.status_code < 400:
                        episodes.append((test_url, i))
                except:
                    pass
                if i % 50 == 0:
                    time.sleep(0.1)
        if episodes:
            episodes.sort(key=lambda x: x[1])
            if limit:
                episodes = episodes[-limit:]
            return [ep[0] for ep in episodes]
    except Exception as e:
        print(f"    Hata: {e}")
    return []

def fix_fake_url(video_url):
    if not video_url:
        return video_url
    if "i.tmgrup.com.trvideo/" in video_url or "i.tmgrup.com.tr/" in video_url:
        try:
            filename = video_url.split("/")[-1]
            m = re.match(r"([a-zA-Z0-9-]+)_(\d+)_", filename)
            if m:
                dizi = m.group(1)
                no = int(m.group(2))
                return f"https://atv-vod.ercdn.net/{dizi}/{no:03d}/{dizi}_{no:03d}.smil/playlist.m3u8"
        except:
            pass
    patterns = [
        (r"i\.tmgrup\.com\.trvideo/([^/]+)_(\d+)_", lambda m: f"https://atv-vod.ercdn.net/{m.group(1)}/{int(m.group(2)):03d}/{m.group(1)}_{int(m.group(2)):03d}.smil/playlist.m3u8"),
        (r"//i\.tmgrup\.com\.tr/([^/]+)/(\d+)/", lambda m: f"https://atv-vod.ercdn.net/{m.group(1)}/{int(m.group(2)):03d}/{m.group(1)}_{int(m.group(2)):03d}.smil/playlist.m3u8"),
    ]
    for pattern, fn in patterns:
        m = re.search(pattern, video_url)
        if m:
            try:
                return fn(m)
            except:
                pass
    return video_url

def extract_video_url(episode_url):
    try:
        headers = {"User-Agent": UA, "Referer": "https://www.atv.com.tr/"}
        r = requests.get(episode_url, headers=headers, timeout=15)
        matches = re.findall(r'"contentUrl"\s*:\s*"([^"]+)"', r.text)
        for url in matches:
            url = fix_fake_url(url)
            if any(x in url.lower() for x in [".mp4", ".m3u8", "//"]):
                return url
        for pattern in [r"(https?://[^\s\"']+\.mp4[^\s\"']*)", r"(https?://[^\s\"']+\.m3u8[^\s\"']*)", r'src="(https?://[^"]+\.(?:mp4|m3u8)[^"]*)"', r'video-src="([^"]+)"']:
            for url in re.findall(pattern, r.text, re.IGNORECASE):
                if "fragman" not in url.lower():
                    return fix_fake_url(url)
        if "atv-vod.ercdn.net" in r.text:
            m = re.findall(r"(https?://atv-vod\.ercdn\.net/[^\s\"']+\.(?:mp4|m3u8|smil)[^\s\"']*)", r.text)
            if m:
                return m[0]
    except Exception as e:
        print(f"      Video URL hatasi: {e}")
    return None

def slugify(text):
    text = text.lower()
    text = text.replace("ı", "i").replace("ğ", "g").replace("ü", "u").replace("ş", "s").replace("ö", "o").replace("ç", "c")
    text = re.sub(r"[^a-z0-9]", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")

def main():
    print("ATV GUNCEL DIZILER - LOGOLU")
    all_series = get_all_series()
    print(f"\nTOPLAM {len(all_series)} GUNCEL DIZI")
    diziler_data = {}
    ok = 0
    for idx, series in enumerate(all_series, 1):
        print(f"\n[{idx}/{len(all_series)}] {series['name']}")
        logo = get_series_logo(series["slug"], series.get("logo", ""))
        episodes = get_episodes(series["slug"], limit=0)
        if not episodes:
            print("  Bolum bulunamadi")
            continue
        print(f"  {len(episodes)} bolum bulundu")
        ok += 1
        bolum_list = []
        for ep_url in episodes:
            m = re.search(r"/(\d+)-bolum", ep_url)
            ep_num = m.group(1) if m else "?"
            video_url = extract_video_url(ep_url)
            if video_url:
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video_url})
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok")
            time.sleep(BEKLEME)
        if bolum_list:
            dizi_id = slugify(series["name"])
            diziler_data[dizi_id] = {
                "isim": series["name"].strip().upper(),
                "resim": logo,
                "bolumler": bolum_list,
            }
    lines = ["#EXTM3U"]
    for dizi_id, dizi in diziler_data.items():
        grup = dizi.get("isim", dizi_id.replace("-", " ").upper())
        poster = dizi.get("resim", "")
        for bolum in dizi.get("bolumler", []):
            if not bolum.get("link"):
                continue
            lines.append(f'#EXTINF:-1 tvg-logo="{poster}" group-title="{grup}",{grup} - {bolum.get("ad", "")}')
            lines.append(bolum["link"])
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    toplam = sum(len(v["bolumler"]) for v in diziler_data.values())
    print(f"\n✅ {HEDEF} olusturuldu! {ok}/{len(all_series)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
