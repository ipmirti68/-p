# dizinow.py - NOW TV - GATEWAY CEVABINI YAKALA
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

def istek(url, headers=None):
    h = dict(HEADERS)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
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

def bolum_var_mi(page, url, slug, no):
    try:
        resp = page.goto(url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        if resp and resp.status >= 400:
            return False
        cur = page.url.lower()
        if cur.rstrip("/").endswith("/bolumler") or cur.rstrip("/") == BASE.lower():
            return False
        if slug.lower() not in cur:
            return False
        title = ""
        try:
            title = (page.title() or "").lower()
        except Exception:
            pass
        txt = page.content().lower()
        if "bolum" in title or "bölüm" in title:
            return True
        if "erbvr" in txt or ".m3u8" in txt or ".smil" in txt or "video" in txt or "player" in txt:
            return True
        if len(txt) > 10000 and slug.lower() in cur:
            return True
        return False
    except Exception:
        return False

def video_bul_sayfada(page, bolum_url, bolum_no, slug, ad):
    bulunan = []
    gateway_dosya = f"debug_gateway_{slug}_{bolum_no}.txt"
    def on_response(resp):
        try:
            u = resp.url
        except Exception:
            return
        low = u.lower()
        # SADECE gateway / events cevabini sakla - video burada
        if "gateway" in low or "/events" in low or "springstreams" in low:
            try:
                txt = resp.text()
                print(f"    [GW] {resp.request.method} {u[:160]} -> {resp.status} len={len(txt)}", flush=True)
                try:
                    pd = resp.request.post_data or ""
                except Exception:
                    pd = ""
                if pd:
                    print(f"    [GW-POST] {pd[:1000]}", flush=True)
                print(f"    [GW-BODY] {txt[:3000]}", flush=True)
                with open(gateway_dosya, "a", encoding="utf-8") as f:
                    f.write(f"\n=== {resp.request.method} {u} status={resp.status} ===\nPOST: {pd}\nBODY:\n{txt}\n")
                # cevap icinde video linki var mi?
                for m in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|smil)[^\s"\'<>\\]*', txt):
                    m = m.replace("\\/", "/")
                    if m not in bulunan:
                        print(f"    [GW-VIDEO] {m[:220]}", flush=True)
                        bulunan.append(m)
                # token / smil yolu gibi alanlar
                for anahtar in ["smil", "erbvr", "hlssubplaylist", "token", "url", "file", "source", "stream"]:
                    if anahtar in txt.lower():
                        idx = txt.lower().find(anahtar)
                        print(f"    [GW-KEY {anahtar}] ...{txt[max(0,idx-80):idx+300]}", flush=True)
            except Exception as e:
                print(f"    [!] GW okuma hata: {e}", flush=True)
        if any(x in low for x in [".m3u8", ".smil", "erbvr", "hlssubplaylist"]):
            if u not in bulunan:
                print(f"    [NET] {u[:220]}", flush=True)
                bulunan.append(u)
    page.on("response", on_response)
    try:
        # springstreams.js icini de oku - video URL nasil kuruluyor?
        try:
            js = istek("https://www.nowtv.com.tr/js/springstreams.js?v=1.1.344")
            with open("debug_springstreams.js", "w", encoding="utf-8") as f:
                f.write(js)
            for k in ["gateway", "erbvr", "smil", "hlssubplaylist", "PDT", "token", "api/"]:
                idx = js.lower().find(k.lower())
                if idx >= 0:
                    print(f"    [JS {k}] ...{js[max(0,idx-150):idx+400]}", flush=True)
        except Exception as e:
            print(f"    [!] JS okuma: {e}", flush=True)

        page.goto(bolum_url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        for _ in range(3):
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            except Exception:
                break
        try:
            html = page.content()
            # PDT kodu HTML'de nerede? cevresi ile yazdir
            for m in re.finditer(r"PDT[A-Z0-9_]+", html):
                print(f"    [PDT] ...{html[max(0,m.start()-200):m.end()+200]}", flush=True)
                break
            # data-* video alanlari var mi?
            for m in re.finditer(r'data-[a-zA-Z-]*video[^>]{0,200}|data-[a-zA-Z-]*source[^>]{0,200}|data-[a-zA-Z-]*file[^>]{0,200}', html, re.I):
                print(f"    [DATA] {m.group(0)[:300]}", flush=True)
                break
            with open(f"debug_video_{slug}_{bolum_no}.html", "w", encoding="utf-8") as f:
                f.write(html)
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
        page.wait_for_timeout(8000)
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
            try:
                page.goto(f"{BASE}/{slug}/bolumler", timeout=45000, wait_until="domcontentloaded")
                page.wait_for_timeout(3500)
                hrefs = page.evaluate("() => Array.from(document.querySelectorAll('a')).map(a => a.getAttribute('href') || '')")
                for h in (hrefs or []):
                    u = link_temizle(h)
                    if ("/" + slug.lower() + "/bolum/") in u.lower():
                        m = re.search(r"/bolum/(\d+)", u)
                        if m:
                            bolumler[int(m.group(1))] = u
                print(f"  Liste: {sorted(bolumler.keys())}", flush=True)
            except Exception as e:
                print(f"  [!] Liste hata: {e}", flush=True)
            print("  Direkt yoklama: /bolum/1..50", flush=True)
            bos_say = 0
            for no in range(1, 51):
                if no in bolumler:
                    bos_say = 0
                    continue
                url = f"{BASE}/{slug}/bolum/{no}"
                if bolum_var_mi(page, url, slug, no):
                    print(f"    Bulundu: {no}", flush=True)
                    bolumler[no] = url
                    bos_say = 0
                else:
                    bos_say += 1
                    if bolumler and bos_say >= 5 and no > max(bolumler.keys()):
                        print(f"    {no} sonrasi 5 bos, duruluyor", flush=True)
                        break
            print(f"  {ad}: {len(bolumler)} bolum -> {sorted(bolumler.keys())}", flush=True)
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
            for no in sorted(bolumler.keys()):
                bolum_url = bolumler[no]
                print(f"  Video araniyor: {ad} {no}. BOLUM - {bolum_url}", flush=True)
                video = video_bul_sayfada(page, bolum_url, no, slug, ad)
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
