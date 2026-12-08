import re, time, urllib.request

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
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

def son_bolum(page, slug):
    html = page.content()
    nums = [int(x) for x in re.findall(rf"/{re.escape(slug)}/bolum/(\d+)", html)]
    nums += [int(x) for x in re.findall(r"Bolum_No[^0-9]{0,20}(\d+)", html)]
    return max(nums) if nums else 0

def logo_al(page):
    html = page.content()
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    return m.group(1) if m else ""

def gecerli_mi(url):
    try:
        req = urllib.request.Request(url, headers=HEADERS, method="GET")
        with urllib.request.urlopen(req, timeout=15) as r:
            ilk = r.read(500).decode("utf-8", "ignore")
            return "#EXTM3U" in ilk or "#EXT-X" in ilk
    except Exception:
        return False

def video_yakala(page, url, slug, n):
    bulunan = []
    diger = []

    def yakala(resp):
        u = resp.url
        # 1. ASIL VIDEO: erbvr smil
        if "erbvr.com" in u and "smil" in u and "playlist.m3u8" in u:
            bulunan.append(u)
            return
        if ".m3u8" in u or ".mp4" in u:
            if ".woff" not in u and "doubleclick" not in u and "2mdn" not in u and "ads" not in u and "merlincdn.net/img" not in u:
                diger.append(u)

    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(5000)
        for sel in ["video", "button[class*='play']", "[class*='player']", ".play-button"]:
            try:
                page.click(sel, timeout=2500)
                page.wait_for_timeout(5000)
                break
            except Exception:
                pass
        page.wait_for_timeout(4000)
        # Sayfa kaynağında erbvr / smil / KOD var mı?
        try:
            html = page.content()
            for m in re.findall(r'https://[^"\s]*erbvr\.com[^"\s]*', html):
                if "smil" in m and "playlist.m3u8" in m:
                    bulunan.append(m)
            # KOD ipucu: PDTANNEYARISI10HDR... gibi
            for m in re.findall(r'PDT[A-Z0-9_]+', html):
                print(f"    KOD ipucu: {m[:60]}", flush=True)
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
                page.goto(f"{BASE}/{slug}", timeout=60000)
                page.wait_for_timeout(3000)
                logo = logo_al(page)
                son = son_bolum(page, slug)
            except Exception as e:
                print(f"  dizi sayfasi alinamadi: {e}", flush=True)
                continue
            print(f"  Logo: {logo or 'YOK'} | Son bolum: {son}", flush=True)
            if son == 0:
                son = 1
            yazilan = 0
            for n in range(1, son + 1):
                v = video_yakala(page, f"{BASE}/{slug}/bolum/{n}", slug, n)
                if not v:
                    print(f"  Bolum {n} video yok - ATLANDI", flush=True)
                    time.sleep(1)
                    continue
                grup = f"NOW TV - {ad}"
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
