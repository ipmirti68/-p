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

def bolum_linkleri(page, slug):
    html = page.content()
    out, gorulen = [], set()
    # GERÇEK DESEN: /dizi/tum_bolumler/{slug}-sezon-{S}-bolum-{N}-izle/{ID}/
    pat = re.compile(rf"/dizi/tum_bolumler/{re.escape(slug)}-sezon-(\d+)-bolum-(\d+)-izle/(\d+)")
    for sezon, bolum, bid in pat.findall(html):
        url = f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"
        key = (sezon, bolum)
        if key not in gorulen:
            gorulen.add(key)
            out.append((int(sezon), int(bolum), url))
    out = sorted(out)
    print(f"  DEBUG tum_bolumler: {len(out)} -> {[(s, b) for s, b, _ in out][:20]}", flush=True)
    return out

def logo_al(page):
    html = page.content()
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    if m and "social" not in m.group(1).lower():
        return m.group(1)
    m2 = re.search(r'https://mo\.ciner\.com\.tr/showtv/[^"\s]+\.jpg', html)
    return m2.group(0) if m2 else ""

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
    def yakala(resp):
        u = resp.url
        # İKİ FORM DA GEÇERLİ:
        # /vodhls/ht/.../index-f2-v1-a1.m3u8
        # /ht/.../HASH.m3u8?e=...&st=...
        if "vmcdn.ciner.com.tr" in u and ".m3u8" in u:
            bulunan.append(u)
    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(5000)
        for sel in ["video", "button[class*='play']", "[class*='player']"]:
            try:
                page.click(sel, timeout=2500)
                page.wait_for_timeout(6000)
                break
            except Exception:
                pass
        page.wait_for_timeout(4000)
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
    sirali = sorted(dict.fromkeys(bulunan), key=lambda u: ("/vodhls/" in u, len(u)))
    for u in sirali:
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
                logo = logo_al(page)
                bolumler = bolum_linkleri(page, slug)
            except Exception as e:
                print(f"  liste alinamadi: {e}", flush=True)
                continue
            print(f"  Logo: {logo or 'YOK'} | Bolum sayisi: {len(bolumler)}", flush=True)
            if not bolumler:
                print("  Bolum bulunamadi", flush=True)
                continue
            yazilan = 0
            for sezon, bolum, burl in bolumler:
                v = video_yakala(page, burl)
                if not v:
                    print(f"  S{sezon} B{bolum} video yok - ATLANDI", flush=True)
                    time.sleep(1)
                    continue
                grup = f"SHOW TV - {ad}"
                # Kızılcık gibi uzun dizilerde global bölüm no yaz
                out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} {bolum}. BOLUM')
                out.append(v)
                yazilan += 1
                print(f"  S{sezon} B{bolum} OK -> {v[:100]}...", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
