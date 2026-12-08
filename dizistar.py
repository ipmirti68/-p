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

def get_episodes(dizi_url, slug):
    found = {}
    logo = ""
    for sayfa in [f"{BASE}/dizi/{slug}/bolumler", dizi_url]:
        try:
            r = requests.get(sayfa, headers={"User-Agent": UA}, timeout=15)
            if r.status_code != 200:
                continue
            text = html.unescape(r.text)
            if not logo:
                logo = get_logo(text, slug)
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
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Sayfa hatasi: {e}")
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum: {list(found.keys())}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url):
    print(f"      Kaziniyor: {bolum_url}")
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        print(f"      Sayfa {r.status_code} uzunluk {len(r.text)}")
        if r.status_code != 200:
            return None
        text = html.unescape(r.text)

        # 1. Tum m3u8 / mp4 adaylari
        for pat, ad in [(r'https?://[^\s"\'\\]+\.m3u8', "m3u8"), (r'https?://[^\s"\'\\]+\.mp4', "mp4")]:
            for m in re.finditer(pat, text):
                u = temiz_url(m.group(0))
                if "fragman" not in u.lower():
                    print(f"      Direkt {ad}: {u}")
                    return u

        # 2. Tum script / iframe src'leri yazdir - Star player genelde burada
        print("      --- script / iframe ---")
        for s in re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', text, re.I):
            print(f"      script: {temiz_url(s)}")
        for s in re.findall(r'<iframe[^>]+src=["\']([^"\']+)["\']', text, re.I):
            print(f"      iframe: {temiz_url(s)}")

        # 3. Video ID / Content ID / Episode ID gibi anahtarlar
        print("      --- video anahtarlari ---")
        for key in ["videoId", "video_id", "contentId", "content_id", "episodeId", "episode_id", "mediaId", "media_id", "playerId", "data-id", "id"]:
            for m in re.finditer(rf'["\']?{key}["\']?\s*[:=]\s*["\']?([A-Za-z0-9\-_]+)["\']?', text, re.I):
                v = m.group(1)
                if len(v) > 3 and v.lower() not in ["true", "false", "null"]:
                    print(f"      {key} = {v}")
                    break

        # 4. JSON bloklarinda video / file / source / url
        for key in ["videoUrl", "video_url", "file", "source", "streamUrl", "stream_url", "contentUrl", "video", "url"]:
            for m in re.finditer(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+)["\']', text, re.I):
                u = temiz_url(m.group(1))
                print(f"      JSON {key}: {u[:200]}")
                if any(x in u.lower() for x in [".m3u8", ".mp4", "video", "player", "cdn", "dogus", "startv"]):
                    # iframe / API linki ise icine gir
                    if u.endswith(".m3u8") or u.endswith(".mp4"):
                        return u
                    try:
                        r2 = requests.get(u, headers={"User-Agent": UA, "Referer": bolum_url}, timeout=15)
                        t2 = html.unescape(r2.text)
                        mm = re.search(r'https?://[^\s"\'\\]+\.m3u8', t2)
                        if mm:
                            return temiz_url(mm.group(0))
                        mm2 = re.search(r'https?://[^\s"\'\\]+\.mp4', t2)
                        if mm2:
                            return temiz_url(mm2.group(0))
                    except:
                        pass

        # 5. Tum harici linkler - video / player / api icerenler
        print("      --- api / player linkleri ---")
        for u in sorted(set(re.findall(r'https?://[^\s"\'\\]+', text))):
            u2 = u.lower()
            if any(x in u2 for x in ["api", "player", "video", "embed", "cdn", "dogus"]):
                print(f"      link: {temiz_url(u)[:200]}")
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("STAR TV - VIDEO KAZIMA + VIDEO YOKSA YAZMA")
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
            if video and video != ep_url and ".m3u8" in video or (video and ".mp4" in video):
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video})
                print(f"    Bolum {ep_num} OK -> {video[:100]}")
            else:
                # VIDEO YOKSA SATIR YAZMA - sayfa linkini video diye yazma
                print(f"    Bolum {ep_num} video yok - ATLANDI, sayfa linki yazilmadi")
            time.sleep(BEKLEME)
        if bolum_list:
            diziler_data[slug] = {"isim": isim_u, "logo": logo, "bolumler": bolum_list}
        else:
            print(f"    {isim_u} icin hic video bulunamadi, dosyaya yazilmadi")
    lines = ["#EXTM3U"]
    for slug, dizi in diziler_data.items():
        grup = dizi["isim"]
        logo = dizi.get("logo", "")
        for b in dizi["bolumler"]:
            # Son guvenlik: link m3u8/mp4 degilse yazma
            if ".m3u8" not in b["link"] and ".mp4" not in b["link"]:
                continue
            lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{grup} - {b["ad"]}')
            lines.append(b["link"])
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    toplam = sum(len(v["bolumler"]) for v in diziler_data.values())
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
