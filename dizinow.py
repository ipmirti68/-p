# dizinow.py - NOW TV - SADECE KENDI DIZI + BOSLUK DOLDUR + VIDEO DEBUG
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

def kendi_link_mi(u, slug):
    # SADECE kendi dizi: .../Omur-Usta/bolum/11 - baska dizi asla
    if not u:
        return False
    low = u.lower()
    return ("/" + slug.lower() + "/bolum") in low

def bolum_linkleri_dom(page, html, slug):
    out = {}
    try:
        hrefs = page.evaluate("""() => {
            const o = [];
            document.querySelectorAll('a').forEach(a => {
                const h = a.getAttribute('href') || '';
                if (h) o.push(h);
            });
            return o;
        }""")
        for h in (hrefs or []):
            if "/bolum" not in h.lower():
                continue
            u = link_temizle(h)
            if not kendi_link_mi(u, slug):
                continue
            no = bolum_no_al(u)
            if no is not None and 1 <= no <= 500:
                out[no] = u
    except Exception as e:
        print(f"    [!] DOM: {e}", flush=True)
    if html:
        # HTML icinde de sadece kendi slug'li linkler
        for m in re.finditer(r'https?://[^"\s<>\\]*?/' + re.escape(slug) + r'/bolum/\d+[^"\s<>\\]*', html, re.I):
            u = link_temizle(m.group(0))
            no = bolum_no_al(u)
            if no is not None:
                out[no] = u
        for m in re.finditer(r'["\'\\](/[^"\'\\]*?/' + re.escape(slug) + r'/bolum/\d+[^"\'\\]*?)["\'\\]', html, re.I):
            u = link_temizle(m.group(1))
            no = bolum_no_al(u)
            if no is not None:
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
    for u in bulunan:
        if "erbvr" in u.lower() and "hlssubplaylist" in u.lower() and ".m3u8" in u.lower():
            return u
    for u in bulunan:
        if ".m3u8" in u.lower():
            return u
    return None

def bolum_var_mi(page, url):
    try:
        resp = page.goto(url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        if resp and resp.status >= 400:
            return False
        if page.url.rstrip("/").lower() == BASE.lower():
            return False
        title = ""
        try:
            title = page.title() or ""
        except Exception:
            pass
        txt = page.content().lower()
        if "bolum" in title.lower() or "bölüm" in title.lower():
            return True
        if "erbvr" in txt or ".m3u8" in txt or ".smil" in txt or "video" in txt:
            return True
        return False
    except Exception:
        return False

def video_bul_sayfada(page, bolum_url, bolum_no, slug):
    bulunan = []
    tum = []
    def on_response(resp):
        try:
            u = resp.url
        except Exception:
            return
        tum.append(u)
        low = u.lower()
        if any(x in low for x in [".m3u8", ".smil", "erbvr", "hlssubplaylist"]):
            if u not in bulunan:
                print(f"    [NET] {u[:220]}", flush=True)
                bulunan.append(u)
        if "/api" in low or "video" in low or "player" in low:
            try:
                txt = resp.text()
                if ".m3u8" in txt or "erbvr" in txt or ".smil" in txt:
                    for m in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|smil)[^\s"\'<>\\]*', txt):
                        m = m.replace("\\/", "/")
                        if m not in bulunan:
                            print(f"    [API-JSON] {m[:220]}", flush=True)
                            bulunan.append(m)
            except Exception:
                pass
    page.on("response", on_response)
    try:
        page.goto(bolum_url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        for _ in range(3):
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            except Exception:
                break
        # iframe var mi? player genelde iframe'de
        try:
            frames = page.evaluate("""() => {
                const o = [];
                document.querySelectorAll('iframe').forEach(f => o.push(f.src || ''));
                return o;
            }""")
            for f in (frames or []):
                if f:
                    print(f"    [IFRAME] {f[:220]}", flush=True)
        except Exception:
            pass
        try:
            html = page.content()
            for k in ["erbvr", ".smil", "PDT", "videoId", "hlssubplaylist", ".m3u8", "iframe"]:
                print(f"    DEBUG html '{k}': {html.count(k)}", flush=True)
            try:
                with open(f"debug_video_{slug}_{bolum_no}.html", "w", encoding="utf-8") as f:
                    f.write(html)
            except Exception:
                pass
            for u in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|smil)[^\s"\'<>\\]*', html):
                u = u.replace("\\/", "/")
                if u not in bulunan:
                    bulunan.append(u)
        except Exception:
            pass
        for sel in [".play-button", ".vjs-big-play-button", "[class*=play]",
                    "button[aria-label*=Oynat]", "button[aria-label*=Play]",
                    ".player", ".video-player", "video"]:
            try:
                page.click(sel, timeout=1200)
                page.wait_for_timeout(2500)
                break
            except Exception:
                pass
        page.wait_for_timeout(6000)
        print(f"    DEBUG toplam istek: {len(tum)}", flush=True)
        for u in tum[:30]:
            print(f"    [REQ] {u[:180]}", flush=True)
        return video_sec(bulunan)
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
                    yeni = bolum_linkleri_dom(page, page.content(), slug)
                    bolumler.update(yeni)
                    print(f"    Toplam: {len(bolumler)} bolum -> {sorted(bolumler.keys())}", flush=True)
                except Exception as e:
                    print(f"    [!] {e}", flush=True)
            # BOSLUK DOLDUR: 1..max arasi eksik numaralari tek tek dene
            if bolumler:
                mx = max(bolumler.keys())
                eksikler = [n for n in range(1, mx + 1) if n not in bolumler]
                if eksikler:
                    print(f"  Bosluk doldur: {eksikler}", flush=True)
                    for no in eksikler:
                        url = f"{BASE}/{slug}/bolum/{no}"
                        if bolum_var_mi(page, url):
                            print(f"    Bulundu: {no}", flush=True)
                            bolumler[no] = url
                        else:
                            print(f"    Yok: {no}", flush=True)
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
