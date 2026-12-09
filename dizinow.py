# dizinow.py - NOW TV - NETWORK + SPRINGSTREAMS KESIF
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
    for u in bulunan:
        if ".smil" in u.lower():
            return u
    return None

def pdt_bul(html):
    if not html:
        return "", ""
    m = re.search(r'video:\s*\{\s*"id"\s*:\s*(\d+)[^}]*?"video_code"\s*:\s*"([^"]+)"', html)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r'"video_code"\s*:\s*"(PDT[^"]+)"', html)
    if m:
        m2 = re.search(r'"id"\s*:\s*(\d+)', html)
        return (m2.group(1) if m2 else ""), m.group(1)
    m = re.search(r'(PDT[A-Z0-9_]+)', html)
    if m:
        return "", m.group(1)
    return "", ""

def jsondan_video_bul(txt, bulunan):
    for m in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|smil)[^\s"\'<>\\]*', txt):
        m = m.replace("\\/", "/")
        if m not in bulunan:
            bulunan.append(m)
    try:
        data = json.loads(txt)
        def tara(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if isinstance(v, str) and (".m3u8" in v or ".smil" in v or "erbvr" in v):
                        u = v.replace("\\/", "/")
                        if u.startswith("//"):
                            u = "https:" + u
                        if u not in bulunan:
                            bulunan.append(u)
                    else:
                        tara(v)
            elif isinstance(obj, list):
                for v in obj:
                    tara(v)
        tara(data)
    except Exception:
        pass

def bolum_var_mi(page, url, slug, no):
    try:
        resp = page.goto(url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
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
    pdt_kod = ["", ""]

    def on_request(req):
        # TUM istekleri dosyaya yaz - gateway nereye gidiyor gorecegiz
        try:
            with open(f"debug_network_{slug}_{bolum_no}.txt", "a", encoding="utf-8") as f:
                f.write(f"{req.method} {req.url}\n")
                if req.post_data:
                    f.write(f"  POST: {req.post_data[:1000]}\n")
        except Exception:
            pass

    def on_response(resp):
        try:
            u = resp.url
        except Exception:
            return
        low = u.lower()
        if any(x in low for x in [".m3u8", ".smil", "erbvr", "hlssubplaylist"]):
            if u not in bulunan:
                print(f"    [NET] {u[:200]}", flush=True)
                bulunan.append(u)
            return
        if "gateway" in low or "/events" in low or "springstreams" in low or "api" in low:
            try:
                txt = resp.text()
                with open(f"debug_gateway_{slug}_{bolum_no}.txt", "a", encoding="utf-8") as f:
                    f.write(f"\n=== {resp.request.method} {u} status={resp.status} ===\n{txt[:8000]}\n")
                jsondan_video_bul(txt, bulunan)
            except Exception:
                pass

    page.on("request", on_request)
    page.on("response", on_response)
    try:
        page.goto(bolum_url, timeout=45000, wait_until="domcontentloaded")
        page.wait_for_timeout(3500)

        try:
            html = page.content()
            vid_id, vid_code = pdt_bul(html)
            if vid_code:
                pdt_kod[0] = vid_id
                pdt_kod[1] = vid_code
                print(f"    [PDT] id={vid_id} code={vid_code[:40]}...", flush=True)
            with open(f"debug_video_{slug}_{bolum_no}.html", "w", encoding="utf-8") as f:
                f.write(html)
        except Exception:
            pass

        # springstreams.js icini oku - gateway URL'i burada
        try:
            js = istek("https://www.nowtv.com.tr/js/springstreams.js?v=1.1.344")
            with open("debug_springstreams.js", "w", encoding="utf-8") as f:
                f.write(js)
            for k in ["gateway", "api/", "events", "erbvr", "smil", "play", "video_code"]:
                idx = js.lower().find(k.lower())
                if idx >= 0:
                    print(f"    [JS {k}] ...{js[max(0,idx-120):idx+350]}", flush=True)
        except Exception as e:
            print(f"    [!] JS okuma: {e}", flush=True)

        for sel in [".play-button", ".vjs-big-play-button", "[class*=play]",
                    "button[aria-label*=Oynat]", "button[aria-label*=Play]",
                    ".player", ".video-player", "video"]:
            try:
                page.click(sel, timeout=1200)
                page.wait_for_timeout(2000)
                break
            except Exception:
                pass

        page.wait_for_timeout(6000)

        if not video_sec(bulunan) and pdt_kod[1]:
            print(f"    [GATEWAY-RETRY] PDT ile tekrar deneniyor", flush=True)
            try:
                # SpringStreams'in ne bekledigini ogren
                sonuc = page.evaluate("""(args) => {
                    const code = args.code;
                    const out = { keys: [], sources: [], perf: [] };
                    try {
                        if (window.SpringStreams) {
                            out.keys = Object.keys(window.SpringStreams);
                            // play'i 3 farkli sekilde dene
                            try { window.SpringStreams.play(code); out.play1 = 'ok'; } catch(e) { out.play1 = String(e); }
                            try { window.SpringStreams.play({video_code: code}); out.play2 = 'ok'; } catch(e) { out.play2 = String(e); }
                            try { window.SpringStreams.play({code: code, video_code: code}); out.play3 = 'ok'; } catch(e) { out.play3 = String(e); }
                        }
                        document.querySelectorAll('video, source').forEach(el => {
                            if (el.src) out.sources.push(el.src);
                        });
                        // performance'da video istegi var mi?
                        try {
                            performance.getEntriesByType('resource').forEach(r => {
                                if (r.name.includes('m3u8') || r.name.includes('smil') || r.name.includes('erbvr') || r.name.includes('gateway') || r.name.includes('events')) {
                                    out.perf.push(r.name);
                                }
                            });
                        } catch(e) {}
                    } catch(e) {
                        out.err = String(e);
                    }
                    return out;
                }""", {"code": pdt_kod[1], "vid": pdt_kod[0]})
                print(f"    [RETRY-SONUC] {sonuc}", flush=True)
                if sonuc and sonuc.get("sources"):
                    for s in sonuc["sources"]:
                        if s not in bulunan:
                            bulunan.append(s)
                if sonuc and sonuc.get("perf"):
                    for s in sonuc["perf"]:
                        if s not in bulunan:
                            bulunan.append(s)
                page.wait_for_timeout(8000)
            except Exception as e:
                print(f"    [!] Gateway retry hata: {e}", flush=True)

        return video_sec(bulunan)
    except Exception as e:
        print(f"    [!] Video hata B{bolum_no}: {e}", flush=True)
        return None
    finally:
        try:
            page.remove_listener("request", on_request)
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
                page.wait_for_timeout(3000)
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
                    page.wait_for_timeout(2500)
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
