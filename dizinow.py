import requests
import re
import time
import html

BASE = "https://www.nowtv.com.tr"
HEDEF = "dizinow.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.15

ELLE = [
    ("Yeralti", "Yeralti"),
    ("Omur Usta", "Omur-Usta"),
    ("Anne Yarisi", "Anne-Yarisi"),
    ("Halef Koklerin Cagrisi", "Halef-Koklerin-Cagrisi"),
    ("Sevdam Karadeniz", "Sevdam-Karadeniz"),
    ("Sapkaci Kadinlar", "Sapkaci-Kadinlar"),
    ("Adana Ayazi", "Adana-Ayazi"),
]

def temiz_url(u):
    u = html.unescape(u).strip().strip("\\\"' ")
    u = u.rstrip("\\")
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(text):
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', text, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', text, re.I)
    if m:
        u = temiz_url(m.group(1))
        print(f"    Logo: {u}")
        return u
    return ""

def son_bolum_no(text):
    # 1. Bolum_No en guvenilir - son bolum
    m = re.search(r"setTargeting\(['\"]Bolum_No['\"],\s*\[\"(\d+)\"\]", text)
    if m:
        return int(m.group(1))
    # 2. JSON-LD numberOfEpisodes
    m = re.search(r'numberOfEpisodes["\']?\s*[:]\s*["\']?(\d+)', text, re.I)
    if m:
        return int(m.group(1))
    return 0

def get_video(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None, f"sayfa {r.status_code}"
        text = html.unescape(r.text)
        # Sayfa gercek bolum mu? Bolum_No / Now_Kategori var mi, 404 / bulunamadi var mi?
        if "bulunamadi" in text.lower() and "Bolum_No" not in text:
            return None, "bos sayfa"
        # 1. Direkt m3u8 / mp4
        for pat in [r'https?://[^\s"\'\\]+\.m3u8', r'https?://[^\s"\'\\]+\.mp4']:
            mm = re.search(pat, text)
            if mm:
                u = temiz_url(mm.group(0))
                if "fragman" not in u.lower():
                    return u, "direkt"
        # 2. YouTube
        mm = re.search(r'https?://www\.youtube\.com/watch\?v=([A-Za-z0-9\-_]{11})', text)
        if mm:
            return f"https://mirti68.alwaysdata.net/youtube/youtube.php?ID={mm.group(1)}", "youtube"
        mm = re.search(r'youtube\.com/embed/([A-Za-z0-9\-_]{11})', text)
        if mm:
            return f"https://mirti68.alwaysdata.net/youtube/youtube.php?ID={mm.group(1)}", "youtube"
        # 3. JSON video / source / file
        for key in ["videoUrl", "video_url", "file", "source", "streamUrl", "contentUrl", "video"]:
            for mm in re.finditer(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+)["\']', text, re.I):
                u = temiz_url(mm.group(1))
                if any(x in u.lower() for x in [".m3u8", ".mp4", "youtube", "merlin", "gospock", "cdn"]):
                    return u, f"json {key}"
        # 4. DEBUG - ilk bolumde ne var goster
        return None, "video bulunamadi"
    except Exception as e:
        return None, str(e)

def main():
    print("NOW TV - BOLUM_NO ILE 1'den SONA KADAR")
    diziler_data = {}
    for idx, (isim, slug) in enumerate(ELLE, 1):
        isim_u = html.unescape(isim).strip().upper()
        izle_url = f"{BASE}/{slug}/izle"
        print(f"\n[{idx}/{len(ELLE)}] {isim_u} - {slug}")
        try:
            r = requests.get(izle_url, headers={"User-Agent": UA}, timeout=15)
            text = html.unescape(r.text) if r.status_code == 200 else ""
        except Exception as e:
            print(f"    Izle hatasi: {e}")
            continue
        logo = get_logo(text)
        son = son_bolum_no(text)
        print(f"    Son bolum: {son}")
        if son == 0:
            # Sapkaci / Adana gibi yeni dizilerde Bolum_No yok - 1'i dene
            print("    Bolum_No yok - 1. bolum deneniyor")
            son = 1
        bolum_list = []
        for n in range(1, son + 1):
            bolum_url = f"{BASE}/{slug}/bolum/{n}"
            video, neden = get_video(bolum_url)
            if video:
                bolum_list.append({"ad": f"{n}. Bolum", "link": video})
                print(f"    Bolum {n} OK ({neden})")
            else:
                print(f"    Bolum {n} yok ({neden}) -> {bolum_url}")
                # Ilk 3 bolumde video yoksa debug icin 1. bolum sayfasini yazdir
                if n == 1:
                    try:
                        rr = requests.get(bolum_url, headers={"User-Agent": UA}, timeout=15)
                        t2 = html.unescape(rr.text) if rr.status_code == 200 else ""
                        print(f"      DEBUG 1.bolum uzunluk {len(t2)}")
                        for kw in ["m3u8", "mp4", "youtube", "video", "player", "merlin", "gospock"]:
                            for mm in re.finditer(kw, t2, re.I):
                                s = t2[max(0, mm.start()-120):mm.start()+200].replace("\n", " ")
                                print(f"      [{kw}] ...{s[:300]}")
                                break
                    except Exception as e:
                        print(f"      DEBUG hatasi: {e}")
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
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(ELLE)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
