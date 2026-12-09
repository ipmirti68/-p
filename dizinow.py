# dizinow.py - NOW TV - TAM DUZELTILMIS HALI
import re
import time
import json
import urllib.request
from playwright.sync_api import sync_playwright

DIZILER = [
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
    m = re.search(r"/bolum/(\d+)(?:[/?#]|$)", u)
    if m:
        return int(m.group(1))
    m = re.search(r"-(\d+)-bolum(?:[/?#]|$)", low)
    if m:
        return int(m.group(1))
    return None

def bolum_linkleri_topla(html, slug):
    out = {}
    if not html:
        return out
    # 1) Normal href
    adaylar = re.findall(r'href="([^"]*?/bolum/[^"]*?)"', html, re.I)
    # 2) Next.js RSC / JSON icinde: "/Yeralti/bolum/24" , "\/Yeralti\/bolum\/24"
    adaylar += re.findall(r'["\'\\](/[^"\'\\]*?/bolum/[^"\'\\]*?)["\'\\]', html, re.I)
    adaylar += re.findall(r'(?:/Yeralti|/%s)/bolum/[^\s"\'<>\\]+' % re.escape(slug), html, re.I)
    for ham in adaylar:
        u = link_temizle(ham)
        if slug.lower() not in u.lower() and "/bolum/" not in u.lower():
            continue
        no = bolum_no_al(u)
        if no is not None and 1 <= no <= 500:
            out[no] = u
    return out

def logo_bul(html):
    if not html:
        return ""
    # og:image once - en guvenilir
    m = re.search(r'property="og:image"\s+content="([^"]+)"', html)
    if m:
        return link_temizle(m.group(1))
    # cover / large_image - kucuk thumb degil
    for pat in [r'https?://[^\s"\'<>\\]*?cover-photo[^\s"\'<>\\]*?\.jpg',
                r'https?://[^\s"\'<>\\]*?large_image[^\s"\'<>\\]*',
                r'https?://[^\s"\'<>\\]*?Programlar/[^"\s<>\\]*?\.jpg']:
        m = re.search(pat, html, re.I)
        if m:
            return link_temizle(m.group(0))
    return ""

def video_adaylari_html(html):
    aday = []
    if not html:
        return aday
    for u in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mp4)[^\s"\'<>\\]*', html):
        u = link_temizle(u)
        if u not in aday and ".m3u8" in u.lower() or (u not in aday and ".mp4" in u.lower() and "merlin" in u.lower()):
            aday.append(u)
    for m in re.finditer(r'"(?:videoUrl|video_url|source|file|url|streamUrl|video)"\s*:\s*"([^"]+\.m3u8[^"]*)"', html):
        u = link_temizle(m.group(1))
        if u not in aday:
            aday.append(u)
    for u in re.findall(r'https?://[^\s"\'<>\\]*merlincdn[^\s"\'<>\\]*\.m3u8[^\s"\'<>\\]*', html):
        u = link_temizle(u)
        if u not in aday:
            aday.append(u)
    return aday

def video_bul_sayfada(page, bolum_url, bolum_no):
    bulunan = []

    def on_response(resp):
        try:
            u = resp.url
        except Exception:
            return
        low = u.lower()
        if ".m3u8" in low or (".mp4" in low and "merlin" in low):
            if u not in bulunan:
                print(f"    [NETWORK] {u[:130]}", flush=True)
                bulunan.append(u)

    page.on("response", on_response)
    try:
        page.goto(bolum_url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)

        try:
            html = page.content()
            for u in video_adaylari_html(html):
                if u not in bulunan:
                    bulunan.append(u)
        except Exception:
            pass

        for sel in [".play-button", ".vjs-big-play-button", "[class*=play]",
                    "button[aria-label*=Oynat]", "button[aria-label*=Play]",
                    ".player", ".video-player", "video"]:
            try:
                page.click(sel, timeout=1200)
                page.wait_for_timeout(2000)
                break
            except Exception:
                pass

        page.wait_for_timeout(5000)

        try:
            js_urls = page.evaluate("""() => {
                const out = [];
                document.querySelectorAll('video source, video').forEach(el => {
                    const s = el.src || el.getAttribute('src') || el.getAttribute('data-src') || '';
                    if (s) out.push(s);
                });
                const txt = document.documentElement.innerHTML || '';
                const re = /https?:\\/\\/[^\\s"'<>\\\\]+\\.m3u8[^\\s"'<>\\\\]*/g;
                const m = txt.match(re) || [];
                return out.concat(m);
            }""")
            for u in (js_urls or []):
                u = link_temizle(str(u))
                if u and u not in bulunan:
                    bulunan.append(u)
        except Exception:
            pass

        for u in bulunan:
            if ".m3u8" in u.lower():
                return u
        if bulunan:
            return bulunan[0]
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
    print("[NOW DIZI] 1 dizi (sadece tohum)")
    print(json.dumps([{"ad": a, "slug": s, "url": f"{BASE}/{s}", "tohum": t} for a, s, t in DIZILER], ensure_ascii=False, indent=2))

    tum_satirlar = ["#EXTM3U"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=HEADERS["User-Agent"], locale="tr-TR")
        page = context.new_page()

        for ad, slug, tohum in DIZILER:
            print(f"\n[{ad}]", flush=True)
            bolumler = {}
            tohum_no = bolum_no_al(tohum) or 25
            if tohum_no:
                bolumler[tohum_no] = tohum

            # Tohumdan geriye + ileriye zincirleme tara
            # NOW bolum sayfasi icinde onceki/sonraki bolum linki var
            kuyruk = [tohum]
            gorulen = set([tohum])
            for _ in range(60):
                if not kuyruk:
                    break
                url = kuyruk.pop(0)
                print(f"  Taraniyor: {url}", flush=True)
                try:
                    page.goto(url, timeout=45000, wait_until="domcontentloaded")
                    page.wait_for_timeout(3000)
                    for _ in range(2):
                        try:
                            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                            page.wait_for_timeout(1200)
                        except Exception:
                            break
                    html = page.content()
                    yeni = bolum_linkleri_topla(html, slug)
                    for no, u in yeni.items():
                        if no not in bolumler:
                            bolumler[no] = u
                        if u not in gorulen:
                            gorulen.add(u)
                            kuyruk.append(u)
                    print(f"    Toplam: {len(bolumler)} bolum", flush=True)
                except Exception as e:
                    print(f"    [!] Tarama hata: {e}", flush=True)

            # Zincir yetersizse ana sayfa + bolumler sayfasini da tara
            if len(bolumler) < 3:
                for url in [f"{BASE}/{slug}", f"{BASE}/{slug}/bolumler"]:
                    try:
                        page.goto(url, timeout=45000, wait_until="domcontentloaded")
                        page.wait_for_timeout(3500)
                        bolumler.update(bolum_linkleri_topla(page.content(), slug))
                    except Exception:
                        pass

            if not bolumler:
                print(f"  [!] {ad}: bolum bulunamadi, atlaniyor", flush=True)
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
                print(f"  Video araniyor: {ad} {no}. BOLUM", flush=True)
                video = video_bul_sayfada(page, bolum_url, no)
                if not video:
                    print("    Video bulunamadi, bolum atlandi (sayfa linki yazilmadi)", flush=True)
                    continue
                print(f"    Video OK: {video[:100]}", flush=True)
                tum_satirlar.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="NOW TV - {ad}",{ad} S01E{no:02d}')
                tum_satirlar.append(video)

        browser.close()

    with open(CIKTI, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(tum_satirlar) + "\n")
    print(f"\n[BITTI] {CIKTI} - {len([x for x in tum_satirlar if x.startswith('#EXTINF')])} bolum yazildi")
    print("Sayfa linki yazilmadi, sadece gercek video yazildi.")

if __name__ == "__main__":
    main()
