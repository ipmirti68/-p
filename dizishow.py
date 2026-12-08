import re, time, urllib.request, json

DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates"),
    ("KIZILCIK SERBETI", "kizilcik-serbeti"),
    ("MUHTEMEL ASK", "muhtemel-ask"),
    ("CEVHER", "cevher"),
]
CIKTI = "dizishowtv.m3u"
BASE = "https://www.showtv.com.tr"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

PAT = re.compile(r"/dizi/tum_bolumler/([a-z0-9-]+)-sezon-(\d+)-bolum-(\d+)-izle/(\d+)")
PAT2 = re.compile(r"([a-z0-9-]+)-sezon-(\d+)-bolum-(\d+)-izle/(\d+)")

def topla_html(html, slug, tum, gorulen):
    # 1. Normal linkler
    for s, b, bid in PAT.findall(html):
        if s != slug:
            continue
        key = (int(s), int(b)) if False else (int(b), int(b))  # placeholder, altta duzelt
    for m_slug, sezon, bolum, bid in PAT2.findall(html):
        if m_slug != slug:
            continue
        key = (int(sezon), int(bolum))
        if key not in gorulen:
            gorulen.add(key)
            tum.append((int(sezon), int(bolum), f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"))
    # 2. __NEXT_DATA__ / JSON icindeki kacmis linkler
    for sezon, bolum, bid in re.findall(rf"{re.escape(slug)}-sezon-(\d+)-bolum-(\d+)-izle[\\\/\"']*/?(\d+)", html):
        key = (int(sezon), int(bolum))
        if key not in gorulen:
            gorulen.add(key)
            tum.append((int(sezon), int(bolum), f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"))
    # 3. JSON icinde url alani
    for u in re.findall(r'https?://[^"\s\\]*tum_bolumler[^"\s\\]*', html):
        m = PAT.search(u.replace("\\/", "/"))
        if m and m.group(1) == slug:
            key = (int(m.group(2)), int(m.group(3)))
            if key not in gorulen:
                gorulen.add(key)
                tum.append((key[0], key[1], f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{key[0]}-bolum-{key[1]}-izle/{m.group(4)}"))

def bolum_linkleri(page, slug):
    tum, gorulen = [], set()

    def sayfayi_tara():
        try:
            html = page.content()
            topla_html(html, slug, tum, gorulen)
        except Exception:
            pass
        try:
            # JS ile render edilen DOM'u da al
            html2 = page.evaluate("() => document.documentElement.outerHTML")
            topla_html(html2, slug, tum, gorulen)
        except Exception:
            pass

    # A. Ana + tum_bolumler + sayfali varyasyonlar
    urls = [f"{BASE}/dizi/{slug}", f"{BASE}/dizi/tum_bolumler/{slug}"]
    for pg in range(2, 21):
        urls += [
            f"{BASE}/dizi/tum_bolumler/{slug}?page={pg}",
            f"{BASE}/dizi/tum_bolumler/{slug}?sayfa={pg}",
            f"{BASE}/dizi/tum_bolumler/{slug}?p={pg}",
        ]
    # B. Sezon sayfalari - 【entity-SHOW TV¦canonical_name=Show TV】 sezonu ayri sayfada tutuyor
    for sezon in range(1, 11):
        urls.append(f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}")
        urls.append(f"{BASE}/dizi/{slug}/sezon-{sezon}")

    for ls in urls:
        try:
            page.goto(ls, timeout=60000)
            page.wait_for_timeout(1500)
            sayfayi_tara()
            # Daha Fazla dene ama ona bagimli kalma
            for i in range(10):
                once = len(tum)
                tiklandi = False
                for sel in ["text=Daha Fazla", "text=Tüm Bölümleri Gör", "text=Daha Fazla Göster", "[class*='load-more']", "[class*='show-more']", "button:has-text('Daha')", "[class*='LoadMore']", "[class*='more']"]:
                    try:
                        page.click(sel, timeout=1500)
                        tiklandi = True
                        break
                    except Exception:
                        pass
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                except Exception:
                    pass
                page.wait_for_timeout(1200)
                sayfayi_tara()
                print(f"    {ls.split('/')[-1][:30]} Daha Fazla {i+1}: {once} -> {len(tum)}", flush=True)
                if not tiklandi and len(tum) == once:
                    break
                if len(tum) == once and i > 2:
                    break
            # Ilk sayfada bile 20+ bulduysak diger sezon sayfalarina gerek yok, ama sayfali taramaya devam
            # Cok hizli cikma, tum URL'leri tara ki CEVHER gibi bos gelenler atlanmasin
        except Exception as e:
            print(f"    liste sayfasi hata {ls}: {e}", flush=True)
            continue

    tum = sorted(set(tum))
    print(f"  DEBUG tum_bolumler: {len(tum)} -> {[(s, b) for s, b, _ in tum][:50]}", flush=True)
    return tum

def logo_al(page, slug):
    try:
        html = page.content()
    except Exception:
        return ""
    m = re.search(rf'https://[^"\s]*{re.escape(slug)}[^"\s]*\.jpg', html)
    if m:
        return m.group(0)
    # Fallback: bilinen 【entity-SHOW TV¦canonical_name=Show TV】 pattern
    return f"https://mo.ciner.com.tr/showtv/iu/393x220/{slug}.jpg"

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
        if "vmcdn.ciner.com.tr" in u and ".m3u8" in u:
            bulunan.append(u)
    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(6000)
        for _ in range(3):
            for sel in ["video", "button[class*='play']", "[class*='player']", ".play-icon", "button"]:
                try:
                    page.click(sel, timeout=2000)
                    page.wait_for_timeout(4000)
                    break
                except Exception:
                    pass
            if bulunan:
                break
        page.wait_for_timeout(2000)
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
                bolumler = bolum_linkleri(page, slug)
                page.goto(f"{BASE}/dizi/{slug}", timeout=60000)
                page.wait_for_timeout(2000)
                logo = logo_al(page, slug)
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
                grup = f"【entity-SHOW TV¦canonical_name=Show TV】 - {ad}"
                out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} {bolum}. BOLUM')
                out.append(v)
                yazilan += 1
                print(f"  S{sezon} B{bolum} OK", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
