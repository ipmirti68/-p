import re, time

DIZILER = [
    ("YERALTI", "Yeralti"),
    ("OMUR USTA", "Omur-Usta"),
    ("ANNE YARISI", "Anne-Yarisi"),
    ("HALEF KOKLERIN CAGRISI", "Halef-Koklerin-Cagrisi"),
    ("SEVDAM KARADENIZ", "Sevdam-Karadeniz"),
    ("SAPKACI KADINLAR", "Sapkaci-Kadinlar"),
    ("ADANA AYAZI", "Adana-Ayazi"),
]
CIKTI = "dizinow.m3u"
BASE = "https://www.nowtv.com.tr"

def son_bolum(page, slug):
    # Dizi ana sayfasındaki Bolum_No / bolum/N en büyüğü
    html = page.content()
    nums = [int(x) for x in re.findall(rf"/{re.escape(slug)}/bolum/(\d+)", html)]
    nums += [int(x) for x in re.findall(r"Bolum_No[^0-9]{0,20}(\d+)", html)]
    nums += [int(x) for x in re.findall(r"bolum[^0-9]{0,30}(\d+)\.?\s*B", html, re.I)]
    return max(nums) if nums else 0

def logo_al(page):
    html = page.content()
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    return m.group(1) if m else ""

def video_yakala(page, url):
    bulunan = []
    def yakala(resp):
        u = resp.url
        if ".m3u8" in u or ".mp4" in u:
            if ".woff" not in u and "doubleclick" not in u and "ads" not in u and "merlincdn.net/img" not in u:
                bulunan.append(u)
    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(6000)
        for sel in ["video", "button[class*='play']", "[class*='player']", ".play-button"]:
            try:
                page.click(sel, timeout=2000)
                page.wait_for_timeout(4000)
                break
            except Exception:
                pass
        page.wait_for_timeout(2000)
    except Exception:
        pass
    page.remove_listener("response", yakala)
    aday = list(dict.fromkeys(bulunan))
    if not aday:
        return ""
    # NOW'da GOSpock / merlincdn video CDN'i öncelikli
    aday.sort(key=lambda u: (".m3u8" in u, "merlincdn" in u, len(u)), reverse=True)
    return aday[0]

def main():
    from playwright.sync_api import sync_playwright
    out = ["#EXTM3U"]
    toplam = 0
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = br.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36")
        page = ctx.new_page()
        for ad, slug in DIZILER:
            print(f"[{ad}]", flush=True)
            try:
                page.goto(f"{BASE}/{slug}", timeout=60000)
                page.wait_for_timeout(3000)
                logo = logo_al(page)
                son = son_bolum(page, slug)
            except Exception as e:
                print(f"  dizi sayfasi alinamadi: {e}", flush=True)
                continue
            print(f"  Logo: {logo or 'YOK'} | Son bolum: {son}", flush=True)
            if son == 0:
                print("  Bolum_No yok - 1. bolum deneniyor", flush=True)
                son = 1
            yazilan = 0
            for n in range(1, son + 1):
                v = video_yakala(page, f"{BASE}/{slug}/bolum/{n}")
                if not v:
                    print(f"  Bolum {n} video yok - ATLANDI", flush=True)
                    time.sleep(1)
                    continue
                grup = f"NOW TV - {ad}"
                out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} {n}. BOLUM')
                out.append(v)
                yazilan += 1
                print(f"  Bolum {n} OK", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
