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

def gecerli_mi(url, referer=""):
    try:
        h = dict(HEADERS)
        if referer:
            h["Referer"] = referer
        req = urllib.request.Request(url, headers=h, method="GET")
        with urllib.request.urlopen(req, timeout=15) as r:
            ilk = r.read(500).decode("utf-8", "ignore")
            return "#EXTM3U" in ilk or "#EXT-X" in ilk
    except Exception:
        return False

def gercek_st_mi(s):
    # Gerçek token: harf içerir, 15+ karakter, saf sayı değil
    # Yanlış: 1796735744548 (13 haneli zaman damgası)
    # Doğru: 02vGXmZtSiK_hFUk0yACDQ
    if not s or len(s) < 15:
        return False
    if s.isdigit():
        return False
    if not re.search(r"[A-Za-z]", s):
        return False
    return True

def gercek_e_mi(s):
    # Gerçek e: 10 haneli, 179... ile başlayan bitiş zamanı
    # Yanlış: e=1
    return bool(s and re.fullmatch(r"179\d{7}", s))

def video_yakala(page, url, slug, n):
    bulunan = []
    st_list, e_list = [], []

    def yakala(resp):
        u = resp.url
        if ".m3u8" in u:
            bulunan.append(u)
            print(f"    NET m3u8: {u[:160]}", flush=True)
        # st: sadece harfli token
        m = re.search(r"st=([A-Za-z0-9_\-]{15,})", u)
        if m and gercek_st_mi(m.group(1)) and m.group(1) not in st_list:
            st_list.append(m.group(1))
            print(f"    NET st GERCEK: {m.group(1)}", flush=True)
        m2 = re.search(r"[?&]e=(179\d{7})", u)
        if m2 and m2.group(1) not in e_list:
            e_list.append(m2.group(1))
            print(f"    NET e GERCEK: {m2.group(1)}", flush=True)
        # API cevabının gövdesinde m3u8 / st var mı?
        try:
            ct = resp.headers.get("content-type", "")
            if "json" in ct or "text" in ct:
                txt = resp.text()
                if "erbvr" in txt and ".m3u8" in txt:
                    for mm in re.findall(r'https://[^"\s]*erbvr\.com[^"\s]*\.m3u8[^"\s]*', txt):
                        bulunan.append(mm.replace("\\u0026", "&"))
                for mm in re.findall(r"st=([A-Za-z0-9_\-]{15,})", txt):
                    if gercek_st_mi(mm) and mm not in st_list:
                        st_list.append(mm)
        except Exception:
            pass

    page.on("response", yakala)
    kod_bu = ""
    try:
        page.goto(url, timeout=60000)
        page.wait_for_timeout(5000)
        for _ in range(2):
            for sel in ["video", "button[class*='play']", "[class*='player']", ".play-button", "text=İzle", "text=Oynat"]:
                try:
                    page.click(sel, timeout=2000)
                    page.wait_for_timeout(5000)
                    break
                except Exception:
                    pass
            if bulunan:
                break
        page.wait_for_timeout(3000)
        html = page.content()
        for m in re.findall(r'https://[^"\s]*erbvr\.com[^"\s]*\.smil[^"\s]*playlist\.m3u8[^"\s]*', html):
            bulunan.append(m)
        skod = slug_kod(slug)
        pat = re.compile(rf"PDT{skod}{n}(?![0-9])[A-Z0-9_]+")
        adaylar = pat.findall(html)
        if adaylar:
            kod_bu = max(adaylar, key=len)
            print(f"    KOD: {kod_bu}", flush=True)
        for m in re.findall(r"st=([A-Za-z0-9_\-]{15,})", html):
            if gercek_st_mi(m) and m not in st_list:
                st_list.append(m)
        for m in re.findall(r"[?&]e=(179\d{7})", html):
            if m not in e_list:
                e_list.append(m)
    except Exception:
        pass
    finally:
        try:
            page.remove_listener("response", yakala)
        except Exception:
            pass

    for u in dict.fromkeys(bulunan):
        if "erbvr" in u and gecerli_mi(u, referer=url):
            return u
    if kod_bu and st_list and e_list:
        kurulu = f"https://{ERBVR_DOMAIN}/{slug}/bolumler/{n}/{kod_bu}.smil/playlist.m3u8?st={st_list[0]}&e={e_list[0]}"
        print(f"    Kurulu: {kurulu}", flush=True)
        if gecerli_mi(kurulu, referer=url):
            return kurulu
    elif kod_bu:
        print(f"    Token yok: st={len(st_list)} e={len(e_list)} - KOD var ama imza yok", flush=True)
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
