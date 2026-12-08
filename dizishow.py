import re, time, urllib.request

DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates"),
    ("KIZILCIK SERBETI", "kizilcik-serbeti"),
    ("MUHTEMEL ASK", "muhtemel-ask"),
    ("CEVHER", "cevher"),
]
CIKTI = "dizishowtv.m3u"
BASE = "https://www.showtv.com.tr"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
GENEL_LOGO = "showtv_social_media.jpg"

def bolum_listesi(page, slug):
    html = page.content()
    nums = set()
    # 1. Dizi sayfasındaki bölüm linkleri - sadece bu sluga ait
    for pat in [
        rf"/dizi/{re.escape(slug)}/bolum/(\d+)",
        rf"/dizi/{re.escape(slug)}/(\d+)-bolum",
        rf"/dizi/{re.escape(slug)}/bolumler/(\d+)-bolum",
        rf"/{re.escape(slug)}/bolum/(\d+)",
    ]:
        nums.update(int(x) for x in re.findall(pat, html))
    # 2. JSON içindeki bölüm numaraları: episodeNumber / bolumNo / Bolum
    for pat in [r'"episodeNumber"\s*:\s*(\d+)', r'"bolumNo"\s*:\s*(\d+)', r'"Bolum"\s*:\s*(\d+)', r'(\d+)\.\s*Bölüm']:
        nums.update(int(x) for x in re.findall(pat, html))
    # 3. Temizle: 1-300 arası, saçma sayıları ele
    nums = sorted([n for n in nums if 1 <= n <= 300])
    return nums

def logo_al(page):
    html = page.content()
    # og:image genel ise atla
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    if m and GENEL_LOGO not in m.group(1):
        return m.group(1)
    # Ciner CDN'deki dizi kapağı
    imgs = re.findall(r'https://[^"\s]+\.(?:jpg|jpeg|png|webp)', html)
    for im in imgs:
        low = im.lower()
        if GENEL_LOGO in low or "logo" in low or "icon" in low or "placeholder" in low or "social" in low:
            continue
        if "ciner" in low or "showtv" in low:
            return im
    # En büyük cover
    for im in imgs:
        if "cover" in im.lower() or "1920" in im or "1280" in im:
            if GENEL_LOGO not in im:
                return im
    return ""

def gecerli_mi(url):
    try:
        req = urllib.request.Request(url, headers=HEADERS, method="GET")
        with urllib.request.urlopen(req, timeout=15) as r:
            ilk = r.read(500).decode("utf-8", "ignore")
            return "#EXTM3U" in ilk or "#EXT-X" in ilk
    except Exception:
        return False

def video_yakala(page, url):
    bulunan = []
    diger = []

    def yakala(resp):
        u = resp.url
        # 1. ASIL VIDEO: vmcdn.ciner
        if "vmcdn.ciner.com.tr" in u and ".m3u8" in u:
            bulunan.append(u)
            return
        if ".m3u8" in u or ".mp4" in u:
            if ".woff" not in u and "doubleclick" not in u and "2mdn" not in u and "ads" not in u:
                diger.append(u)

    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(5000)
        for sel in ["video", "button[class*='play']", "[class*='player']"]:
            try:
                page.click(sel, timeout=2500)
                page.wait_for_timeout(5000)
                break
            except Exception:
                pass
        page.wait_for_timeout(4000)
        # Sayfa kaynağında vmcdn var mı?
        try:
            html = page.content()
            for m in re.findall(r'https://[^"\s]*vmcdn\.ciner\.com\.tr[^"\s]*\.m3u8[^"\s]*', html):
                bulunan.append(m)
        except Exception:
            pass
    except Exception:
        pass
    finally:
        try:
            page.remove_listener("response", yakala)
        except Exception:
            pass

    for u in dict.fromkeys(bulunan):
        if gecerli_mi(u):
            return u
    for u in dict.fromkeys(diger):
        if gecerli_mi(u):
            return u
    return ""

def main():
    from playwright.sync_api import sync_playwright
    out = ["#EXTM3U"]
    toplam = 0
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = br.new_context(user_agent=HEADERS["User-Agent"])
        page = ctx.new_page()
        for ad, slug in DIZILER:
            print(f"[{ad}]", flush=True)
            try:
                page.goto(f"{BASE}/dizi/{slug}", timeout=60000)
                page.wait_for_timeout(3000)
                nums = bolum_listesi(page, slug)
                logo = logo_al(page)
            except Exception as e:
                print(f"  liste alinamadi: {e}", flush=True)
                continue
            print(f"  Logo: {logo or 'YOK'} | Bolum: {nums}", flush=True)
            if not nums:
                print("  Bolum bulunamadi", flush=True)
                continue
            yazilan = 0
            for n in sorted(nums):
                v = ""
                for bu in [f"{BASE}/dizi/{slug}/bolum/{n}", f"{BASE}/dizi/{slug}/{n}-bolum", f"{BASE}/dizi/{slug}/bolumler/{n}-bolum"]:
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
                print(f"  Bolum {n} OK -> {v[:100]}...", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
