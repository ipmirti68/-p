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
ERBVR_DOMAIN = "tdywsbbzdx.erbvr.com"

def slug_kod(slug):
    # Omur-Usta -> OMURUSTA, Anne-Yarisi -> ANNEYARISI
    return re.sub(r"[^A-Z0-9]", "", slug.upper().replace("İ", "I").replace("Ğ", "G").replace("Ü", "U").replace("Ş", "S").replace("Ö", "O").replace("Ç", "C"))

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
    kod_bu = ""
    st_bu = ""
    e_bu = ""

    def yakala(resp):
        u = resp.url
        if "erbvr.com" in u and "smil" in u and "playlist.m3u8" in u:
            bulunan.append(u)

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
        page.wait_for_timeout(3000)
        html = page.content()
        # 1. Sayfada erbvr linki hazırsa al
        for m in re.findall(r'https://[^"\s]*erbvr\.com[^"\s]*\.smil[^"\s]*playlist\.m3u8[^"\s]*', html):
            bulunan.append(m)
        # 2. SADECE BU BÖLÜMÜN KOD'u: PDT + SLUG + N
        # Örn: PDTOMURUSTA3HDR..., PDTANNEYARISI10HDR...
        skod = slug_kod(slug)
        pat = re.compile(rf"PDT{skod}{n}[A-Z0-9_]+")
        adaylar = pat.findall(html)
        if adaylar:
            # En uzun olanı al, kısa yanlış eşleşmeyi ele
            kod_bu = max(adaylar, key=len)
            print(f"    KOD: {kod_bu}", flush=True)
            # 3. Bu KOD'a yakın st= ve e= var mı?
            idx = html.find(kod_bu)
            pencere = html[max(0, idx - 2000):idx + 2000]
            m_st = re.search(r"st=([A-Za-z0-9_\-]+)", pencere)
            m_e = re.search(r"e=(\d+)", pencere)
            if m_st:
                st_bu = m_st.group(1)
            if m_e:
                e_bu = m_e.group(1)
            # Sayfanın genelinde st/e varsa yedek olarak al
            if not st_bu:
                m_st2 = re.search(r"st=([A-Za-z0-9_\-]+)", html)
                if m_st2:
                    st_bu = m_st2.group(1)
            if not e_bu:
                m_e2 = re.search(r"[?&]e=(\d{9,10})", html)
                if m_e2:
                    e_bu = m_e2.group(1)
    except Exception:
        pass
    finally:
        try:
            page.remove_listener("response", yakala)
        except Exception:
            pass

    # Önce network'ten gelen erbvr
    for u in dict.fromkeys(bulunan):
        if gecerli_mi(u):
            return u
    # Sonra KOD + st + e ile kurulan URL
    if kod_bu:
        kurulu = f"https://{ERBVR_DOMAIN}/{slug}/bolumler/{n}/{kod_bu}.smil/playlist.m3u8"
        if st_bu and e_bu:
            kurulu += f"?st={st_bu}&e={e_bu}"
        print(f"    Kurulu: {kurulu[:110]}...", flush=True)
        if gecerli_mi(kurulu):
            return kurulu
        # Tokensuz da dene
        if st_bu and gecerli_mi(kurulu.split("?")[0]):
            return kurulu.split("?")[0]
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
                print(f"  Bolum {n} OK", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
