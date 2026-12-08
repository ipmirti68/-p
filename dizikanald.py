import requests
import re
import time
import html

HEDEF = "dizikanald.m3u"
BEKLEME = 0.1
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BASE = "https://www.kanald.com.tr"

# ISTEDIGIN DIZIYI BURAYA EKLE - slug = kanald linkindeki hali
DIZILER = [
    ("Uzak Sehir", "uzak-sehir"),
    ("Guller ve Gunahlar", "guller-ve-gunahlar"),
    ("Haysiyet", "haysiyet"),
    ("Karakuyu", "karakuyu"),
    ("Susuz Yaz", "susuz-yaz"),
    ("Arka Sokaklar", "arka-sokaklar"),
    ("Esref Ruya", "esref-ruya"),
    ("Inci Taneleri", "inci-taneleri"),
    ("Hayat Sarkisi", "hayat-sarkisi"),
    ("Kucuk Aga", "kucuk-aga"),
    ("Yaprak Dokumu", "yaprak-dokumu"),
    ("Poyraz Karayel", "poyraz-karayel"),
    ("Gunesin Kizlari", "gunesin-kizlari"),
    ("Fatmagulun Sucu Ne", "fatmagulun-sucu-ne"),
    ("Siyah Beyaz Ask", "siyah-beyaz-ask"),
    ("Zalim Istanbul", "zalim-istanbul"),
    ("Afili Ask", "afili-ask"),
    ("Hekimoglu", "hekimoglu"),
    ("Vatanim Sensin", "vatanim-sensin"),
    ("Gelinim Mutfakta", "gelinim-mutfakta"),
]

def get_episodes(slug):
    # SADECE bolumler sayfasindaki GERCEK linkleri al, HEAD ile uydurma
    urls = [f"{BASE}/{slug}/bolumler", f"{BASE}/{slug}"]
    for bolumler_url in urls:
        try:
            r = requests.get(bolumler_url, headers={"User-Agent": UA}, timeout=15)
            text = html.unescape(r.text)
            # Kanal D gercek bolum linkleri: /uzak-sehir/bolum/123 / /uzak-sehir/45-bolum gibi
            pats = [
                rf'/{re.escape(slug)}/bolum/(\d+)',
                rf'/{re.escape(slug)}/(\d+)-bolum',
                rf'/{re.escape(slug)}/(\d+)-bolum-izle',
            ]
            found = set()
            for p in pats:
                for ep in re.findall(p, text):
                    try:
                        found.add(int(ep))
                    except:
                        pass
            if found:
                eps = sorted(found)
                print(f"    {len(eps)} gercek bolum bulundu: {eps[:3]} ... {eps[-3:]}")
                return [f"{BASE}/{slug}/bolum/{e}" for e in eps]
        except Exception as e:
            print(f"    Hata: {e}")
    print("    Gercek bolum bulunamadi, atlaniyor")
    return []

def extract_video_url(episode_url):
    try:
        headers = {"User-Agent": UA, "Referer": f"{BASE}/"}
        r = requests.get(episode_url, headers=headers, timeout=15)
        text = html.unescape(r.text)
        # Kanal D video alanlari
        for key in ["contentUrl", "videoUrl", "video-url", "mp4", "m3u8", "source"]:
            m = re.findall(rf'"{key}"\s*:\s*"([^"]+)"', text)
            for url in m:
                if any(x in url.lower() for x in [".mp4", ".m3u8"]) and "fragman" not in url.lower():
                    return url
        for pattern in [r"(https?://[^\s\"']+\.mp4[^\s\"']*)", r"(https?://[^\s\"']+\.m3u8[^\s\"']*)"]:
            for url in re.findall(pattern, text, re.IGNORECASE):
                if "fragman" not in url.lower():
                    return url
    except Exception as e:
        print(f"      Video hatasi: {e}")
    return None

def slugify(text):
    text = text.lower()
    text = text.replace("ı", "i").replace("ğ", "g").replace("ü", "u").replace("ş", "s").replace("ö", "o").replace("ç", "c")
    text = re.sub(r"[^a-z0-9]", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")

def main():
    print("KANAL D - ELLE LISTE")
    diziler_data = {}
    ok = 0
    for idx, (isim, slug) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - slug: {slug}")
        ep_urls = get_episodes(slug)
        if not ep_urls:
            continue
        ok += 1
        bolum_list = []
        for ep_url in ep_urls:
            m = re.search(r"/bolum/(\d+)|/(\d+)-bolum", ep_url)
            ep_num = m.group(1) or m.group(2) if m else "?"
            video_url = extract_video_url(ep_url)
            if video_url:
                bolum_list.append({"ad": f"{ep_num}. Bolum", "link": video_url})
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok")
            time.sleep(BEKLEME)
        if bolum_list:
            diziler_data[slug] = {"isim": isim_u, "resim": "", "bolumler": bolum_list}
    lines = ["#EXTM3U"]
    for slug, dizi in diziler_data.items():
        grup = dizi["isim"]
        for bolum in dizi["bolumler"]:
            lines.append(f'#EXTINF:-1 tvg-logo="{dizi["resim"]}" group-title="{grup}",{grup} - {bolum["ad"]}')
            lines.append(bolum["link"])
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    toplam = sum(len(v["bolumler"]) for v in diziler_data.values())
    print(f"\n✅ {HEDEF} olusturuldu! {ok}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
