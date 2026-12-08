import requests
import re
import time

HEDEF = "dizikanald.m3u"
BEKLEME = 0.1
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BASE = "https://www.kanald.com.tr"

def get_all_series():
    series_dict = {}
    url = f"{BASE}/diziler"
    try:
        print("KANAL D GUNCEL DIZILER taraniyor...")
        r = requests.get(url, headers={"User-Agent": UA}, timeout=10)
        # Kanal D kart yapisi: /dizi-slug link + img alt
        pattern = r'<a href="/([^"]+)"[^>]*>.*?<img[^>]*?src="([^"]+)"[^>]*?alt="([^"]+)"'
        matches = re.findall(pattern, r.text, re.DOTALL)
        for slug, logo, name in matches:
            slug = slug.strip("/").split("/")[0]
            if any(x in slug.lower() for x in ["canli", "fragman", "program", "haber", "diziler", "bolum", "izle"]):
                continue
            if not name.strip():
                continue
            if slug not in series_dict:
                series_dict[slug] = {
                    "name": name.strip(),
                    "slug": slug,
                    "url": f"{BASE}/{slug}",
                    "logo": logo,
                    "limit": 0,
                }
        print(f"  {len(series_dict)} guncel dizi bulundu")
    except Exception as e:
        print(f"  Hata: {e}")
    return list(series_dict.values())

def get_episodes(series_slug, limit=0):
    episodes = []
    try:
        # Kanal D bolum listesi
        for bolumler_url in [f"{BASE}/{series_slug}/bolumler", f"{BASE}/{series_slug}"]:
            r = requests.get(bolumler_url, headers={"User-Agent": UA}, timeout=10)
            # /slug/12-bolum / /slug/12-bolum-izle / /bolum/12 gibi varyasyonlar
            pats = [
                rf'/({re.escape(series_slug)})/(\d+)-bolum',
                rf'/bolum/(\d+)',
                rf'/{re.escape(series_slug)}/(\d+)-bolum-izle',
            ]
            found = []
            for p in pats:
                for m in re.findall(p, r.text):
                    if isinstance(m, tuple):
                        ep = m[-1]
                        slug2 = m[0] if len(m) > 1 else series_slug
                    else:
                        ep = m
                        slug2 = series_slug
                    if slug2 == series_slug or len(m) == 1:
                        found.append((f"{BASE}/{series_slug}/{ep}-bolum", int(ep)))
            if found:
                episodes = list(set(found))
                break
        if not episodes:
            print("    Liste bulunamadi, tek tek kontrol ediliyor...")
            for i in range(1, 101):
                test_url = f"{BASE}/{series_slug}/{i}-bolum"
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

def extract_video_url(episode_url):
    try:
        headers = {"User-Agent": UA, "Referer": f"{BASE}/"}
        r = requests.get(episode_url, headers=headers, timeout=15)
        matches = re.findall(r'"contentUrl"\s*:\s*"([^"]+)"', r.text)
        for url in matches:
            if any(x in url.lower() for x in [".mp4", ".m3u8", "//"]):
                return url
        for pattern in [r"(https?://[^\s\"']+\.mp4[^\s\"']*)", r"(https?://[^\s\"']+\.m3u8[^\s\"']*)", r'src="(https?://[^"]+\.(?:mp4|m3u8)[^"]*)"', r'video-src="([^"]+)"', r'data-src="([^"]+\.(?:mp4|m3u8)[^"]*)"']:
            for url in re.findall(pattern, r.text, re.IGNORECASE):
                if "fragman" not in url.lower():
                    return url
        m = re.findall(r"(https?://[^\s\"']+\.(?:mp4|m3u8|smil)[^\s\"']*)", r.text)
        for url in m:
            if "fragman" not in url.lower():
                return url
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
    print("KANAL D GUNCEL DIZILER")
    all_series = get_all_series()
    print(f"\nTOPLAM {len(all_series)} GUNCEL DIZI")
    diziler_data = {}
    ok = 0
    for idx, series in enumerate(all_series, 1):
        print(f"\n[{idx}/{len(all_series)}] {series['name']}")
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
            poster = series.get("logo", "").split("?")[0] if series.get("logo") else ""
            diziler_data[dizi_id] = {
                "isim": series["name"].strip().upper(),
                "resim": poster,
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
