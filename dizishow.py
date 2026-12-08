import re, time

# Show TV: ID'ler sabit, slug'lar sayfadan doğrulanıyor
DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates", "3087"),
    ("KIZILCIK SERBETI", "kizilcik-serbeti", "2875"),
    ("MUHTEMEL ASK", "muhtemel-ask", "3072"),
    ("CEVHER", "cevher", "3113"),
]
CIKTI = "dizishowtv.m3u"
BASE = "https://www.showtv.com.tr"

def aday_url(ad, slug, sid):
    # Show'un kullandığı 3 olası desen, sırayla deneniyor
    return [
        f"{BASE}/dizi/{slug}",
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi-detay/{sid}/{slug}",
        f"{BASE}/dizi/{sid}/{slug}",
    ]

def bolum_linkleri(page):
    html = page.content()
    nums = set()
    # /bolum/12 , /12-bolum , bolumler/12-bolum gibi hepsini yakala
    for pat in [r"/bolum/(\d+)", r"/(\d+)-bolum", r"bolumler/(\d+)-bolum", r"bolum-(\d+)"]:
        nums.update(int(x) for x in re.findall(pat, html))
    return sorted(nums)

def logo_al(page):
    html = page.content()
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    if m:
        return m.group(1)
    m = re.search(r'"image"\s*:\s*"([^"]+)"', html)
    if m:
        return m.group(1)
    imgs = re.findall(r'https://[^"\s]+\.(?:jpg|jpeg|png|webp)', html)
    for im in imgs:
        low = im.lower()
        if any(x in low for x in ["logo", "icon", "banner", "placeholder", "showtv-logo"]):
            continue
        if "showtv" in low or "cdn" in low:
            return im
    return imgs[0] if imgs else ""

def video_yakala(page, url):
    bulunan = []
    def yakala(resp):
        u = resp.url
        if ".m3u8" in u or ".mp4" in u:
            if ".woff" not in u and "doubleclick" not in u and "ads" not in u:
                bulunan.append(u)
    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(6000)
        for sel in ["video", "button[class*='play']", "[class*='player']"]:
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
    aday.sort(key=lambda u: (".m3u8" in u, len(u)), reverse=True)
    return aday[0]

def main():
    from playwright.sync_api import sync_playwright
    out = ["#EXTM3U"]
    toplam = 0
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = br.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36")
        page = ctx.new_page()
        for ad, slug, sid in DIZILER:
            print(f"[{ad}]", flush=True)
            nums, logo, dizi_url = [], "", ""
            for u in aday_url(ad, slug, sid):
                try:
                    page.goto(u, timeout=60000)
                    page.wait_for_timeout(3000)
                    n = bolum_linkleri(page)
                    if n:
                        nums, dizi_url = n, u
                        logo = logo_al(page)
                        break
                except Exception:
                    continue
            if not nums:
                print("  Bolum bulunamadi", flush=True)
                continue
            print(f"  Logo: {logo or 'YOK'} | Bolum: {len(nums)} | {dizi_url}", flush=True)
            yazilan = 0
            for n in sorted(nums):
                # bölüm sayfasını dizi sayfasındaki gerçek linkten bul, yoksa desen dene
                v = ""
                for bu in [f"{dizi_url}/bolum/{n}", f"{BASE}/dizi/{slug}/bolum/{n}", f"{BASE}/dizi/{slug}/bolumler/{n}-bolum"]:
                    v = video_yakala(page, bu)
                    if v:
                        break
                    time.sleep(1)
                if not v:
                    print(f"  Bolum {n} video yok - ATLANDI", flush=True)
                    continue
                grup = f"SHOW TV - {ad}"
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
