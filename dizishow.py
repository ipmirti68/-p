import requests
import re
import time
import html

BASE = "https://www.showtv.com.tr"
HEDEF = "dizishowtv.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Sevdan Bir Ates", "https://www.showtv.com.tr/dizi/tanitim/sevdan-bir-ates/3087"),
    ("Kizilcik Serbeti", "https://www.showtv.com.tr/dizi/tanitim/kizilcik-serbeti/2875"),
    ("Muhtemel Ask", "https://www.showtv.com.tr/dizi/tanitim/muhtemel-ask/3072"),
    ("Cevher", "https://www.showtv.com.tr/dizi/tanitim/cevher/3113"),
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
    return any(x in u2 for x in [
        "show-dijital", "api-static", "/common/", "logo", "favicon",
        "showtv-logo", "placeholder", "default",
    ])

def get_logo(text, slug=""):
    # og:image genel ise atla, dizi afisini ara
    adaylar = []
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            adaylar.append(temiz_url(m.group(1)))
    # Sayfadaki tum img'ler - slug iceren + afis boyutlu olan
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        adaylar.append(temiz_url(img))
    for u in adaylar:
        if not u.endswith((".jpg", ".jpeg", ".png", ".webp")):
            continue
        if genel_logo_mu(u):
            continue
        # Dizi afisi: slug icerir veya 1600x / 1920x / poster / banner icerir
        if slug and slug in u.lower():
            print(f"    Logo (dizi): {u}")
            return u
    for u in adaylar:
        if u.endswith((".jpg", ".jpeg", ".png", ".webp")) and not genel_logo_mu(u):
            if any(x in u.lower() for x in ["poster", "banner", "afis", "1600", "1920", "1280"]):
                print(f"    Logo (afis): {u}")
                return u
    print("    Logo bulunamadi - genel logo atlandi")
    return ""

def gecerli_bolum_mu(u):
    u2 = u.lower()
    if "fragman" in u2 or "foto-galeri" in u2 or "fotograf" in u2 or "galeri" in u2:
        return False
    if "/bolumler/" not in u2:
        return False
    return True

def get_episodes(tanitim_url, slug):
    found = {}
    logo = ""
    # SADECE bolumler sayfasi - tanitim sayfasindaki onerilenler karismasin
    for sayfa in [f"{BASE}/dizi/{slug}/bolumler", tanitim_url]:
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
            print(f"    Sayfa hatasi: {e}")
    if not found:
        print("    Bolum bulunamadi")
        return [], logo
    eps = sorted(found.items())
    print(f"    {len(eps)} bolum: {list(found.keys())}")
    return [u for _, u in eps], logo

def get_real_m3u8(bolum_url, ep_num=""):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            print(f"      Sayfa {r.status_code}")
            return None
        text = html.unescape(r.text)
        # Tum m3u8'leri topla - ilkini alma, hepsini goster
        tum = []
        for m in re.finditer(r'https?://[^\s"\'\\]+\.m3u8', text):
            u = temiz_url(m.group(0))
            if u not in tum and "fragman" not in u.lower():
                tum.append(u)
        print(f"      {len(tum)} aday m3u8 bulundu")
        for i, u in enumerate(tum):
            print(f"        [{i}] {u}")
        if not tum:
            return None
        if len(tum) == 1:
            return tum[0]
        # Birden fazla varsa: player / videoPlayer / episode bolgesine en yakin olani sec
        # Player divini bul, icindeki m3u8'i al
        for blok_pat in [r'videoPlayer.{0,3000}', r'player.{0,3000}', r'episode.{0,3000}']:
            mb = re.search(blok_pat, text, re.I | re.S)
            if mb:
                mm = re.search(r'https?://[^\s"\'\\]+\.m3u8', mb.group(0))
                if mm:
                    u = temiz_url(mm.group(0))
                    print(f"      Player icinden secildi: {u}")
                    return u
        # JSON icinde videoUrl / file varsa onu al
        for key in ["videoUrl", "video_url", "file", "source", "streamUrl", "contentUrl"]:
            m = re.search(rf'["\']{key}["\']\s*[:=]\s*["\']([^"\']+\.m3u8)["\']', text, re.I)
            if m:
                u = temiz_url(m.group(1))
                print(f"      JSON {key}: {u}")
                return u
        print("      UYARI: birden fazla aday var, ilki alinmadi - logdaki listeye bak")
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("SHOW TV - PARCA PARCA DUZELTMELI + LOGOLU")
    diziler_data = {}
    for idx, (isim, tanitim_url) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        parts = tanitim_url.rstrip("/").split("/")
        slug = parts[-2] if parts[-1].isdigit() else parts[-1]
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        ep_urls, logo = get_episodes(tanitim_url, slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            if "ilk-bolum" in ep_url.lower():
                ep_num = "1"
            else:
                m = re.search(r'/(\d+)-bolum', ep_url, re.I)
                ep_num = m.group(1) if m else "?"
            print(f"    Bolum {ep_num} deneniyor -> {ep_url}")
            video = get_real_m3u8(ep_url, ep_num)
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
