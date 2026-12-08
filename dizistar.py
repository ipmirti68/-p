import re, time, urllib.request

DIZILER = [
    ("BASKALARININ HAYATI", "baskalarinin-hayati"),
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
]
CIKTI = "dizistar.m3u"
BASE = "https://www.startv.com.tr"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

def bolum_listesi(page, slug):
    page.goto(f"{BASE}/dizi/{slug}/bolumler", timeout=60000)
    page.wait_for_timeout(2500)
    html = page.content()
    return sorted(set(int(x) for x in re.findall(rf"/dizi/{re.escape(slug)}/bolumler/(\d+)-bolum", html)))

def logo_al(page):
    html = page.content()
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    if m and "logo" not in m.group(1).lower():
        return m.group(1)
    return ""

def gecerli_mi(url):
    # mncdn linki gerçekten playlist mi? Boş / 403 / reklam mı?
    try:
        req = urllib.request.Request(url, headers=HEADERS, method="GET")
        with urllib.request.urlopen(req, timeout=15) as r:
            ilk = r.read(500).decode("utf-8", "ignore")
            return "#EXTM3U" in ilk or "#EXT-X" in ilk
    except Exception:
        return False

def video_yakala(page, url):
    bulunan = []

    def yakala(resp):
        u = resp.url
        # SADECE mncdn smil - 2mdn / blob / mp4 kabul etme
        if "mncdn" in u and "smil" in u and "playlist.m3u8" in u:
            if "2mdn" not in u:
                bulunan.append(u)

    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(5000)
        # Player istek atmayınca mncdn gelmiyor, play'e basmak şart
        for sel in ["video", "button[class*='play']", "[class*='player']"]:
            try:
                page.click(sel, timeout=2500)
                page.wait_for_timeout(5000)
                break
            except Exception:
                pass
        page.wait_for_timeout(4000)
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
                nums = bolum_listesi(page, slug)
            except Exception as e:
                print(f"  liste alinamadi: {e}", flush=True)
                continue
            if not nums:
                print("  bolum bulunamadi", flush=True)
                continue
            logo = logo_al(page, slug)
            print(f"  Logo: {logo or 'YOK'} | Bolum: {len(nums)}", flush=True)
            yazilan = 0
            for n in sorted(nums):
                url = f"{BASE}/dizi/{slug}/bolumler/{n}-bolum"
                v = video_yakala(page, url)
                if not v:
                    print(f"  Bolum {n} mncdn yok - ATLANDI", flush=True)
                    time.sleep(1.5)
                    continue
                grup = f"STAR TV - {ad}"
                out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} {n}. BOLUM')
                out.append(v)
                yazilan += 1
                print(f"  Bolum {n} OK -> {v[:90]}...", flush=True)
                time.sleep(1)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
