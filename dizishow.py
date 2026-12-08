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
    # Sadece bu diziye ait bölüm linkleri, sayfadaki diğer linkler değil
    html = page.content()
    nums = set()
    # 1. En güvenilir: /dizi/slug/bolum/N veya /dizi/slug/N-bolum
    for pat in [
        rf"/dizi/{re.escape(slug)}/bolum/(\d+)",
        rf"/dizi/{re.escape(slug)}/(\d+)-bolum",
        rf"/dizi/{re.escape(slug)}/bolumler/(\d+)-bolum",
    ]:
        nums.update(int(x) for x in re.findall(pat, html))
    # 2. Hiçbiri yoksa: "12. Bölüm" yazan kartlardaki linkleri tara
    if not nums:
        for href, txt in re.findall(r'href="([^"]+)"[^>]*>([^<]{0,80})', html):
            if slug in href and "bölüm" in txt.lower():
                m = re.search(r"(\d+)", txt)
                if m:
                    nums.add(int(m.group(1)))
    # 3. Saçma sayıları ele: 1-200 arası, ardışık olmalı
    # 149 gibi tek başına fırlayan sayılar bölüm listesini bozar
    nums = sorted([n for n in nums if 1 <= n <= 200])
    # Ardışık kontrol: 1'den başlayıp boşluksuz giden en uzun seri
    # Örn: [1,2,13,24,149] -> [1,2] değil, en büyük yoğunluğu al
    # Bunun yerine: eğer 1 var ve liste dağınık ise sadece 1..max_sürekli'yi al
    if nums and nums[0] == 1:
        surekli = []
        for i, n in enumerate(nums, start=1):
            if n == i:
                surekli.append(n)
            else:
                break
        # Eğer sürekli seri çok kısaysa (örn 2) ama toplam çoksa, hepsini tut
        # Çünkü bazı dizilerde ara bölüm eksik olabilir
        if len(surekli) >= 2 and len(nums) > len(surekli) * 2:
            pass  # dağınık ama gerçek olabilir, hepsini tut
    return nums

def logo_al(page, slug, ad):
    html = page.content()
    # og:image genel ise atla
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    if m and GENEL_LOGO not in m.group(1):
        return m.group(1)
    # Dizi kapağı: slug veya dizi adını içeren büyük görsel
    imgs = re.findall(r'https://[^"\s]+\.(?:jpg|jpeg|png|webp)', html)
    for im in imgs:
        low = im.lower()
        if GENEL_LOGO in low or "logo" in low or "icon" in low or "placeholder" in low:
            continue
        if slug.replace("-", "") in low.replace("-", "") or slug.split("-")[0] in low:
            return im
    # En büyük / cover içeren görsel
    for im in imgs:
        if "cover" in im.lower() or "1920" in im or "1280" in im or "1200" in im:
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
    def yakala(resp):
        u = resp.url
        if (".m3u8" in u or ".mp4" in u):
            if ".woff" not in u and "doubleclick" not in u and "2mdn" not in u and "ads" not in u and "google" not in u:
                bulunan.append(u)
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
        page.wait_for_timeout(3000)
        # Sayfa kaynağında da m3u8 var mı?
        try:
            html = page.content()
            for m in re.findall(r'https://[^"\s]+\.m3u8[^"\s]*', html):
                if "ads" not in m and "2mdn" not in m:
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
                logo = logo_al(page, slug, ad)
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
                # 3 olası bölüm URL deseni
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
                print(f"  Bolum {n} OK", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
