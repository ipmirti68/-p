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

def temizle(t):
    return re.sub(r"\s+", " ", t or "").strip()

def istek(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="ignore")

def bolum_linkleri_topla(html, slug):
    # /Yeralti/bolum/25 , /Yeralti/bolum/yeralti-1-bolum gibi
    out = {}
    for m in re.finditer(r'href="([^"]*?/bolum/[^"]*?)"', html, re.I):
        u = m.group(1)
        if not u.startswith("http"):
            u = BASE + u
        u = u.split("?")[0].split("#")[0]
        # ozet / foto-galeri / fragman ele
        low = u.lower()
        if "/ozet" in low or "foto-galeri" in low or "fragman" in low:
            continue
        # bolum numarasi cikar
        mm = re.search(r"/bolum/(\d+)(?:[/?#]|$)", u)
        if mm:
            no = int(mm.group(1))
        else:
            mm2 = re.search(r"-(\d+)-bolum", low)
            if not mm2:
                continue
            no = int(mm2.group(1))
        if no >= 1 and no <= 500:
            out[no] = u
    return out

def logo_bul(html):
    m = re.search(r'https?://[^\s"\'<>]*?(?:cover-photo|large_image|Programlar/[^"\s]*?\.jpg)[^\s"\'<>]*', html)
    if m:
        return m.group(0).replace("\\/", "/")
    m2 = re.search(r'property="og:image"\s+content="([^"]+)"', html)
    if m2:
        return m2.group(1)
    return ""

def video_adaylari_html(html):
    aday = []
    # direkt m3u8 / mp4
    for u in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mp4)[^\s"\'<>\\]*', html):
        u = u.replace("\\/", "/")
        if u not in aday:
            aday.append(u)
    # JSON icinde video / source / file / url
    for m in re.finditer(r'"(?:videoUrl|video_url|source|file|url|streamUrl)"\s*:\s*"([^"]+\.m3u8[^"]*)"', html):
        u = m.group(1).replace("\\/", "/")
        if u not in aday:
            aday.append(u)
    # Next.js data
    for m in re.finditer(r'https?://[^\s"\'<>\\]*merlincdn[^\s"\'<>\\]*\.m3u8[^\s"\'<>\\]*', html):
        u = m.group(0).replace("\\/", "/")
        if u not in aday:
            aday.append(u)
    return aday

def video_bul_sayfada(page, bolum_url, bolum_no):
    """Ayni page objesi ile: network dinle + play bas + html tara. Sayfa linki asla dondurme."""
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

        # HTML'de gomulu video var mi?
        try:
            html = page.content()
            for u in video_adaylari_html(html):
                if u not in bulunan:
                    bulunan.append(u)
        except Exception:
            pass

        # Player'a bas - NOW'da video genelde tiklamadan acilmiyor
        for sel in [
            ".play-button", ".vjs-big-play-button", "[class*=play]",
            "button[aria-label*=Oynat]", "button[aria-label*=Play]",
            ".player", ".video-player", "video",
        ]:
            try:
                page.click(sel, timeout=1200)
                page.wait_for_timeout(2000)
                break
            except Exception:
                pass

        page.wait_for_timeout(6000)

        # JS icinden video tag / player objesi tara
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
                u = str(u).replace("\\/", "/")
                if u and u not in bulunan:
                    bulunan.append(u)
        except Exception:
            pass

        # En iyi adayi sec: m3u8 > mp4, merlin / now / cdn oncelikli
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

            # 1. Tohum + ana sayfa + bolumler sayfasini tara, 3 tur
            taranacak = [tohum, f"{BASE}/{slug}", f"{BASE}/{slug}/bolumler"]
            for url in taranacak:
                print(f"  Taraniyor: {url}", flush=True)
                for tur in range(1, 4):
                    try:
                        page.goto(url, timeout=45000, wait_until="domcontentloaded")
                        page.wait_for_timeout(3500)
                        # Daha fazla / sonsuz scroll varsa asagi kaydir
                        for _ in range(3):
                            try:
                                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                                page.wait_for_timeout(1500)
                            except Exception:
                                break
                        html = page.content()
                        yeni = bolum_linkleri_topla(html, slug)
                        once = len(bolumler)
                        bolumler.update(yeni)
                        print(f"    Tarama {tur}: {once} -> {len(bolumler)} bolum", flush=True)
                        if len(bolumler) == once and tur >= 2:
                            break
                    except Exception as e:
                        print(f"    [!] Tarama hata: {e}", flush=True)
                        break

            if not bolumler:
                print(f"  [!] {ad}: bolum bulunamadi, atlaniyor", flush=True)
                continue

            # Logo: ana sayfadan
            logo = ""
            try:
                html_ana = istek(f"{BASE}/{slug}")
                logo = logo_bul(html_ana)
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
            print(f"  {ad}: {len(bolumler)} bolum", flush=True)

            # 2. Her bolum icin gercek video bul
            for no in sorted(bolumler.keys()):
                bolum_url = bolumler[no]
                print(f"  Video araniyor: {ad} {no}. BOLUM", flush=True)
                video = video_bul_sayfada(page, bolum_url, no)
                if not video:
                    print(f"    Video bulunamadi, bolum atlandi (sayfa linki yazilmadi)", flush=True)
                    continue
                print(f"    Video OK: {video[:100]}", flush=True)
                extinf = f'#EXTINF:-1 tvg-logo="{logo}" group-title="NOW TV - {ad}",{ad} S01E{no:02d}'
                tum_satirlar.append(extinf)
                tum_satirlar.append(video)

        browser.close()

    with open(CIKTI, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(tum_satirlar) + "\n")
    print(f"\n[BITTI] {CIKTI} - {len([x for x in tum_satirlar if x.startswith('#EXTINF')])} bolum yazildi")
    print("Sayfa linki yazilmadi, sadece gercek video yazildi.")

if __name__ == "__main__":
    main()
