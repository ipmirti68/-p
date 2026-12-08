import requests
import re
import time
import yaml

with open("【entity-atv¦canonical_name=ATV】.yml", "r", encoding="utf-8") as f:
    CFG = yaml.safe_load(f)

AYAR = CFG.get("ayarlar", {})
HEDEF = AYAR.get("hedef_dosya", "atvdizi.m3u")
BEKLEME = float(AYAR.get("bekleme", 0.1))
UA = AYAR.get("user_agent", "Mozilla/5.0")
LIMITLER = {str(x.get("slug")): int(x.get("max", 100)) for x in CFG.get("limitler", [])}

def get_all_series():
    base = "https://www.atv.com.tr"
    series_dict = {}
    for k in CFG.get("kaynaklar", []):
        try:
            print(f"{k['name']} taraniyor...")
            r = requests.get(k["url"], headers={"User-Agent": UA}, timeout=10)
            pattern = r'<a href="/([^"]+)"[^>]*?class="[^"]*blankpage[^"]*"[^>]*?>.*?<img[^>]*?src="([^"]+)"[^>]*?alt="([^"]+)"'
            matches = re.findall(pattern, r.text, re.DOTALL)
            for slug, logo, name in matches:
                if any(x in slug.lower() for x in ["canli-yayin", "fragman", "programlar", "haber"]):
                    continue
                clean_logo = logo.split("?u=")[1] if "?u=" in logo else logo
                if slug not in series_dict:
                    series_dict[slug] = {
                        "name": name.strip(),
                        "slug": slug,
                        "url": f"{base}/{slug}",
                        "logo": clean_logo,
                        "group": k["grup"],
                        "limit": 0,
                    }
            print(f"  {len(series_dict)} benzersiz dizi")
        except Exception as e:
            print(f"  Hata: {e}")
    for o in CFG.get("ozel_diziler", []):
        series_dict[o["slug"]] = {
            "name": o["name"],
            "slug": o["slug"],
            "url": o["url"],
            "logo": o.get("logo", ""),
            "group": o.get("grup", "ATV-Programlar"),
            "limit": int(o.get("limit", 0)),
        }
    return list(series_dict.values())

def get_episodes(series_slug, limit=0):
    episodes = []
    try:
        bolumler_url = f"https://www.atv.com.tr/{series_slug}/bolumler"
        r = requests.get(bolumler_url, headers={"User-Agent": UA}, timeout=10)
        dropdown_pattern = r'<option[^>]*value="/([^/]+)/(\d+)-bolum/izle"[^>]*>'
        dropdown_matches = re.findall(dropdown_pattern, r.text)
        for slug, ep_num_str in dropdown_matches:
            if slug == series_slug:
                episodes.append((f"https://www.atv.com.tr/{slug}/{ep_num_str}-bolum/izle", int(ep_num_str)))
        if not episodes:
            print("    Dropdown yok, tek tek kontrol ediliyor...")
            max_to_check = LIMITLER.get(series_slug, 100)
            for i in range(1, max_to_check + 1):
                test_url = f"https://www.atv.com.tr/{series_slug}/{i}-bolum/izle"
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
    print("ATV TUM DIZILER - YML LI")
    all_series = get_all_series()
    print(f"\nTOPLAM {len(all_series)} DIZI")
    diziler_data = {}
    ok = 0
    for idx, series in enumerate(all_series, 1):
        print(f"\n[{idx}/{len(all_series)}] {series['name']} ({series['group']})")
        episodes = get_episodes(series["slug"], limit=int(series.get("limit", 0)))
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
            diziler_data[dizi_id] = {"resim": poster, "bolumler": bolum_list, "grup": series["group"]}
    lines = ["#EXTM3U"]
    for dizi_id, dizi in diziler_data.items():
        grup = dizi.get("grup", dizi_id.replace("-", " ").upper())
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
