import re, time, urllib.request, json

DIZILER = [
    ("YERALTI", "yeralti"),
]
CIKTI = "dizinow.m3u"
BASE = "https://www.nowtv.com.tr"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

def logo_al(page, slug):
    try:
        html = page.content()
    except Exception:
        return ""
    m = re.search(r'https://[^"\s]*merlincdn[^"\s]*\.jpg', html)
    return m.group(0) if m else ""

def bolumleri_bul(page, slug):
    # NOW: /dizi/{slug}/bolumler sayfasi + JSON
    tum, gorulen = [], set()
    urls = [
        f"{BASE}/dizi/{slug}",
        f"{BASE}/{slug}/bolumler",
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/programlar/{slug}",
    ]
    for u in urls:
        try:
            page.goto(u, timeout=60000)
            page.wait_for_timeout(3000)
            html = page.content()
            # 1. Linklerden: /Yeralti/bolumler/26/PDTYERALTI...
            for bolum, kod in re.findall(rf"/{slug}/bolumler/(\d+)/([A-Z0-9]+)", html, re.I):
                b = int(bolum)
                if b not in gorulen:
                    gorulen.add(b)
                    tum.append((b, kod, f"{BASE}/{slug}/bolumler/{bolum}/{kod}"))
            # 2. JSON icinden
            for bolum, kod in re.findall(r'"episode[^"]*?(\d+)[^"]*?([A-Z0-9]{10,})', html):
                b = int(bolum)
                if b not in gorulen:
                    gorulen.add(b)
                    tum.append((b, kod, f"{BASE}/{slug}/bolumler/{bolum}/{kod}"))
            # 3. Daha fazla / scroll
            for _ in range(5):
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                except Exception:
                    pass
                page.wait_for_timeout(1500)
                html = page.content()
                for bolum, kod in re.findall(rf"/{slug}/bolumler/(\d+)/([A-Z0-9]+)", html, re.I):
                    b = int(bolum)
                    if b not in gorulen:
                        gorulen.add(b)
                        tum.append((b, kod, f"{BASE}/{slug}/bolumler/{bolum}/{kod}"))
        except Exception as e:
            print(f"    liste hata {u}: {e}", flush=True)
    tum = sorted(set(tum))
    print(f"  DEBUG bolumler: {len(tum)} -> {[b for b,_,_ in tum][:40]}", flush=True)
    return tum

def gecerli_mi(url):
    try:
        req = urllib.request.Request(url, headers=HEADERS, method="GET")
        with urllib.request.urlopen(req, timeout=15) as r:
            ilk = r.read(1000).decode("utf-8", "ignore")
            return "#EXTM3U" in ilk or "#EXT-X" in ilk
    except Exception:
        return False

def video_yakala(page, burl, kod):
    bulunan = []
    tokenlu = []

    def yakala(resp):
        u = resp.url
        # NOW CDN: merlin / nowtv / fox + m3u8 + st= + e=
        if ".m3u8" in u and ("merlin" in u or "nowtv" in u or "fox" in u or "cdn" in u):
            bulunan.append(u)
            if "st=" in u and "e=" in u:
                tokenlu.append(u)
        # Token API'si de olabilir
        if "token" in u.lower() and "st=" in u:
            bulunan.append(u)

    page.on("response", yakala)
    try:
        page.goto(burl, timeout=60000)
        page.wait_for_timeout(5000)

        # 1. Player'i calistir - imza ancak o zaman uretiliyor
        for tur in range(3):
            for sel in ["video", "button[class*='play']", "[class*='player']", ".play-icon", "[class*='Play']", "button"]:
                try:
                    page.click(sel, timeout=2000)
                    page.wait_for_timeout(4000)
                    break
                except Exception:
                    pass
            if tokenlu:
                break
            # Sayfa ici token ureten JS fonksiyonunu dene
            try:
                page.evaluate(f"() => {{ try {{ if(window.getToken) window.getToken('{kod}'); }} catch(e){{}} }}")
            except Exception:
                pass
            page.wait_for_timeout(3000)

        # 2. HTML icinde imzali link var mi?
        try:
            html = page.content()
            for m in re.findall(r'https://[^"\s]*\.m3u8[^"\s]*', html):
                m = m.replace("\\/", "/").replace("&amp;", "&")
                bulunan.append(m)
                if "st=" in m and "e=" in m:
                    tokenlu.append(m)
        except Exception:
            pass

        # 3. localStorage / JS degiskenlerinde token var mi?
        try:
            js = page.evaluate("""() => {
                let out = [];
                try { out.push(JSON.stringify(localStorage)); } catch(e){}
                try { out.push(JSON.stringify(sessionStorage)); } catch(e){}
                try { out.push(document.documentElement.outerHTML.slice(0,20000)); } catch(e){}
                return out.join('\\n');
            }""")
            for m in re.findall(r'https://[^"\s]*\.m3u8[^"\s]*', js):
                m = m.replace("\\/", "/").replace("&amp;", "&")
                bulunan.append(m)
                if "st=" in m and "e=" in m:
                    tokenlu.append(m)
            # st= e= ayri ayri saklaniyorsa birlestir
            m_st = re.search(r'st=([^&"\s]+)', js)
            m_e = re.search(r'\be=([^&"\s]+)', js)
            if m_st and m_e:
                print(f"    JS token bulundu: st={m_st.group(1)[:10]}... e={m_e.group(1)[:10]}...", flush=True)
        except Exception:
            pass

    except Exception as e:
        print(f"    video yakala hata: {e}", flush=True)
    finally:
        try:
            page.remove_listener("response", yakala)
        except Exception:
            pass

    # ONCE tokenlu olanlari dene - tokensuz hic deneme, zaten acilmiyor
    sirali = sorted(dict.fromkeys(tokenlu), key=lambda u: len(u))
    print(f"    KOD: {kod}", flush=True)
    if not sirali:
        print(f"    Token yok: st=0 e=0 - KOD var ama imza yok - ATLANDI (player token uretmedi)", flush=True)
        return ""
    print(f"    Tokenlu link: {sirali[0][:120]}...", flush=True)
    for u in sirali:
        if gecerli_mi(u):
            return u
    # Tokenlu var ama gecerli degilse tokensuzlari da dene
    for u in sorted(dict.fromkeys(bulunan), key=lambda x: len(x)):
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
                bolumler = bolumleri_bul(page, slug)
                page.goto(f"{BASE}/dizi/{slug}", timeout=60000)
                page.wait_for_timeout(2000)
                logo = logo_al(page, slug)
            except Exception as e:
                print(f"  liste alinamadi: {e}", flush=True)
                continue
            son = max([b for b, _, _ in bolumler], default=0)
            print(f"  Logo: {logo or 'YOK'} | Son bolum: {son}", flush=True)
            if not bolumler:
                print("  Bolum bulunamadi", flush=True)
                continue
            yazilan = 0
            for bolum, kod, burl in bolumler:
                v = video_yakala(page, burl, kod)
                if not v:
                    print(f"  Bolum {bolum} video yok - ATLANDI", flush=True)
                    time.sleep(1)
                    continue
                grup = f"NOW TV - {ad}"
                out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} {bolum}. BOLUM')
                out.append(v)
                yazilan += 1
                print(f"  Bolum {bolum} OK", flush=True)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
