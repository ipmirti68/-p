# dizinow.py - NOW TV - SAHTE BOLUM TEMIZ + SMIL/ERBVR YAKALA
import re
import json
import urllib.request
from playwright.sync_api import sync_playwright

DIZILER = [
    ("OMUR USTA", "Omur-Usta", "https://www.nowtv.com.tr/Omur-Usta/bolumler"),
    ("YERALTI", "Yeralti", "https://www.nowtv.com.tr/Yeralti/bolum/25"),
]
CIKTI = "dizinow.m3u"
BASE = "https://www.nowtv.com.tr"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": "https://www.nowtv.com.tr/",
}

def istek(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="ignore")

def link_temizle(u):
    if not u:
        return ""
    u = u.replace("\\/", "/").replace("\\u002f", "/").strip()
    if u.startswith("//"):
        u = "https:" + u
    elif u.startswith("/"):
        u = BASE + u
    return u.split("?")[0].split("#")[0]

def bolum_no_al(u):
    low = (u or "").lower()
    if "/ozet" in low or "foto-galeri" in low or "fragman" in low or "tanitim" in low:
        return None
    m = re.search(r"/bolumler?/(\d+)(?:[/?#]|$)", u)
    if m:
        return int(m.group(1))
    m = re.search(r"-(\d+)-bolum(?:[/?#]|$)", low)
    if m:
        return int(m.group(1))
    return None

def bolum_linkleri_topla(html, slug):
    # SADECE gercek href linkleri - sayi regex'i YOK, sahte bolum uretmiyor
    out = {}
    if not html:
        return out
    adaylar = []
    adaylar += re.findall(r'href="([^"]*?/bolum[^"]*?)"', html, re.I)
    adaylar += re.findall(r'["\'\\](/[^"\'\\]*?/bolum[^"\'\\]*?)["\'\\]', html, re.I)
    for ham in adaylar:
        if ".m3u8" in ham.lower() or ".smil" in ham.lower():
            continue
        u = link_temizle(ham)
        if "/bolum" not in u.lower():
            continue
        # slug mutlaka linkte olsun - baska dizinin bolumu karismasin
        if slug.lower() not in u.lower():
            continue
        no = bolum_no_al(u)
        if no is not None and 1 <= no <= 500:
            # ayni no icin /bolum/ olanini tercih et
            if no in out and "/bolumler/" in u and "/bolum/" in out[no]:
                continue
            out[no] = u
    return out

def logo_bul(html):
    if not html:
        return ""
    m = re.search(r'property="og:image"\s+content="([^"]+)"', html)
    if m:
        return link_temizle(m.group(1))
    for pat in [r'https?://[^\s"\'<>\\]*?cover-photo[^\s"\'<>\\]*?\.jpg',
                r'https?://[^\s"\'<>\\]*?large_image[^\s"\'<>\\]*',
                r'https?://[^\s"\'<>\\]*?Programlar/[^"\s<>\\]*?\.jpg']:
        m = re.search(pat, html, re.I)
        if m:
            return link_temizle(m.group(0))
    return ""

def video_sec(bulunan):
    # 1. erbvr hlssubplaylist m3u8
    for u in bulunan:
        if "erbvr" in u.lower() and "hlssubplaylist" in u.lower() and ".m3u8" in u.lower():
            return u
    # 2. erbvr smil -> smil'den m3u8'e cevirme denenir, once smil'i dondurme
    # 3. herhangi bir m3u8
    for u in bulunan:
        if ".m3u8" in u.lower():
            return u
    return None

def video_bul_sayfada(page, bolum_url, bolum_no, slug):
    bulunan = []
    tum_istekler = []

    def on_response(resp):
        try:
            u = resp.url
        except Exception:
            return
        low = u.lower()
        # GENIS DINLEME: m3u8 + smil + erbvr + video api
        if any(x in low for x in [".m3u8", ".smil", "erbvr", "hlssubplaylist", "/video", "video-url", "stream", "player"]):
            tum_istekler.append(u)
            if u not in bulunan:
                print(f"    [NET] {u[:200]}", flush=True)
                bulunan.append(u)
        # API cevabinin icinde m3u8 olabilir - JSON oku
        if "/api" in low or "video" in low:
            try:
                txt = resp.text()
                if ".m3u8" in txt or "erbvr" in txt:
                    for m in re.findall(r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*', txt):
                        m = m.replace("\\/", "/")
                        if m not in bulunan:
                            print(f"    [API-JSON] {m[:200]}", flush=True)
                            bulunan.append(m)
            except Exception:
                pass

    page.on("response", on_response)
    try:
        page.goto(bolum_url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        # sayfayi kaydir - player lazy yukleniyor olabilir
        for _ in range(3):
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            except Exception:
                break
        try:
            html = page.content()
            # DEBUG: sayfada video izi var mi?
            for anahtar in ["erbvr", ".smil", "PDT", "videoId", "video_id", "hlssubplaylist", ".m3u8"]:
                print(f"    DEBUG html '{anahtar}' sayisi: {html.count(anahtar)}", flush=True)
            try:
                with open(f"debug_video_{slug}_{bolum_no}.html", "w", encoding="utf-8") as f:
                    f.write(html)
            except Exception:
                pass
            for u in re.findall(r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*', html):
                u = u.replace("\\/", "/")
                if u not in bulunan:
                    bulunan.append(u)
            # PDT...smil kalibi sayfada gomulu olabilir
            for m in re.findall(r'https?://[^\s"\'<>\\]*?\.smil[^\s"\'<>\\]*', html):
                m = m.replace("\\/", "/")
                print(f"    [SMIL-HTML] {m[:200]}", flush=True)
                if m not in bulunan:
                    bulunan.append(m)
        except Exception as e:
            print(f"    [!] html okuma: {e}", flush=True)

        for sel in [".play-button", ".vjs-big-play-button", "[class*=play]",
                    "button[aria-label*=Oynat]", "button[aria-label*=Play]",
                    ".player", ".video-player", "video", "[data-testid*=play]"]:
            try:
                page.click(sel, timeout=1200)
                page.wait_for_timeout(2500)
                break
            except Exception:
                pass
        page.wait_for_timeout(6000)

        try:
            js_urls = page.evaluate("""() => {
                const out = [];
                document.querySelectorAll('video source, video').forEach(el => {
                    const s = el.src || el.getAttribute('src') || el.getAttribute('data-src') || '';
                    if (s) out.push(s);
                });
                // __NEXT_DATA__ / tum scriptler
                document.querySelectorAll('script').forEach(s => {
                    const t = s.textContent || '';
                    const re = /https?:\\/\\/[^\\s"'<>\\\\]+\\.(?:m3u8|smil)[^\\s"'<>\\\\]*/g;
                    const m = t.match(re) || [];
                    out.push(...m);
                    // PDT kodu tek basina da olabilir
                    const re2 = /[A-Z]{3,}[A-Z0-9]{5,}\\.smil/g;
                    const m2 = t.match(re2) || [];
                    out.push(...m2);
                });
                const txt = document.documentElement.innerHTML || '';
                const re = /https?:\\/\\/[^\\s"'<>\\\\]+\\.m3u8[^\\s"'<>\\\\]*/g;
                const m = txt.match(re) || [];
                return out.concat(m);
            }""")
            for u in (js_urls or []):
                u = str(u).replace("\\/", "/")
                if u and u not in bulunan:
                    print(f"    [JS] {u[:200]}", flush=True)
                    bulunan.append(u)
        except Exception as e:
            print(f"    [!] JS tarama: {e}", flush=True)

        print(f"    DEBUG toplam istek: {len(tum_istekler)} bulunan: {len(bulunan)}", flush=True)
        v = video_sec(bulunan)
        if v:
            return v
        # smil bulundu ama m3u8 yoksa smil'i cevirmeyi dene
        for u in bulunan:
            if ".smil" in u.lower():
                # smil/hlssubplaylist-xxx.m3u8 zaten m3u8 formunda olabilir
                if ".m3u8" in u.lower():
                    return u
        return None
    except Exception as e:
        print(f"    [!] Video hata B{bolum_no}: {e}", flush=True)
        return None
    finally:
        try:
            page.remove_listener("response", on_response)
        except Exception:
            pass

def main():
    print("[NOW DIZI]")
    tum_satirlar = ["#EXTM3U"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=HEADERS["User-Agent"], locale="tr-TR")
        page = context.new_page()
        for ad, slug, tohum in DIZILER:
            print(f"\n[{ad}]", flush=True)
            bolumler = {}
            for url in [f"{BASE}/{slug}/bolumler", tohum, f"{BASE}/{slug}"]:
                print(f"  Taraniyor: {url}", flush=True)
                try:
                    page.goto(url, timeout=45000, wait_until="domcontentloaded")
                    page.wait_for_timeout(3500)
                    for _ in range(3):
                        try:
                            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                            page.wait_for_timeout(1200)
                        except Exception:
                            break
                    yeni = bolum_linkleri_topla(page.content(), slug)
                    bolumler.update(yeni)
                    print(f"    Toplam: {len(bolumler)} bolum -> {sorted(bolumler.keys())}", flush=True)
                except Exception as e:
                    print(f"    [!] {e}", flush=True)
            if not bolumler:
                continue
            logo = ""
            try:
                logo = logo_bul(istek(f"{BASE}/{slug}"))
            except Exception:
                pass
            if not logo:
                try:
                    page.goto(f"{BASE}/{slug}", timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(3000)
                    logo = logo_bul(page.content())
                except Exception:
                    pass
            print(f"  Logo: {logo}", flush=True)
            print(f"  {ad}: {len(bolumler)} bolum -> {sorted(bolumler.keys())}", flush=True)
            for no in sorted(bolumler.keys()):
                bolum_url = bolumler[no]
                print(f"  Video araniyor: {ad} {no}. BOLUM - {bolum_url}", flush=True)
                video = video_bul_sayfada(page, bolum_url, no, slug)
                if not video:
                    print("    Video bulunamadi, atlandi", flush=True)
                    continue
                print(f"    Video OK: {video[:140]}", flush=True)
                tum_satirlar.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="NOW TV - {ad}",{ad} S01E{no:02d}')
                tum_satirlar.append(video)
        browser.close()
    with open(CIKTI, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(tum_satirlar) + "\n")
    print(f"\n[BITTI] {CIKTI} - {len([x for x in tum_satirlar if x.startswith('#EXTINF')])} bolum yazildi")

if __name__ == "__main__":
    main()
