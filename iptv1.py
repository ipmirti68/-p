import re, os, shutil, requests
from concurrent.futures import ThreadPoolExecutor

OUT = "mirti68_ekstra.m3u"
GROUP = "🟨◆  ULUSAL"
LOGO = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"
H = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Referer": "https://www.atv.com.tr/",
}

# ad: (sayfa, logo, anahtar, fallbacklar, referer)
CH = {
    "MC TV": ("https://mctv.live/", "mctv.png", "mceu",
              [], "https://mctv.live/"),
    "DMAX": ("https://www.dmax.com.tr/canli-izle", "dmax.png", "dmax", [], "https://www.dmax.com.tr/"),
    "TLC": ("https://www.tlctv.com.tr/canli-izle", "tlc.png", "tlc", [], "https://www.tlctv.com.tr/"),
    "BI KANAL": ("https://www.bikanal.com/canli-yayin", "bikanal.png", "bikanal", [], "https://www.bikanal.com/"),
    "TYT TURK": ("https://tytturk.com/", "tytturk.png", "tyt", [], "https://tytturk.com/"),
    "SHOWMAX": ("https://www.showmax.com.tr/canliyayin", "showmax.png", "showmax",
                ["https://showmax-live.daioncdn.net/showmax/showmax.m3u8"], "https://www.showmax.com.tr/"),
    "GZT TV": ("https://gzttv.tr/", "gzt.png", "gzt", [], "https://gzttv.tr/"),
    "A2 TV": ("https://www.atv.com.tr/a2tv/canli-yayin", "a2.png", "a2tv",
              ["https://trkvz-m.ercdn.net/trkvz-temp/a2tvm.m3u8",
               "https://trkvz-live.daioncdn.net/a2tv/a2tv.m3u8"], "https://www.atv.com.tr/"),
    "BEYAZ TV": ("https://m.beyaztv.com.tr/canli-yayin/", "beyaztv.png", "beyaztv",
                 ["https://beyaztv-live.daioncdn.net/beyaztv/beyaztv.m3u8",
                  "https://mn-nl.mncdn.com/blutv_beyaztv2/live_720p2000000kbps/index.m3u8"], "https://www.beyaztv.com.tr/"),
    "TV8 BUCUK": ("https://img.tv8bucuk.com/tv8-5-canli-yayin", "tv8bucuk.png", "tv8", [], "https://www.tv8.com.tr/"),
}

def bul(html, key):
    for u in re.findall(r"https?://[^\s'\"<>\\]+\.m3u8[^\s'\"<>\\]*", html or ""):
        lu = u.lower()
        if key in lu or "daioncdn" in lu or "ercdn" in lu or "jetstre" in lu or "mncdn" in lu:
            return u.replace("\\/", "/").replace("chunklist.m3u8", "playlist.m3u8")
    return None

def mc_link_bul():
    # MC özel: n1 / n2.burst / session / token hepsi burada
    pats = [
        r"https?://n\d+\.(?:burst\.)?cdn\.jetstre\.am/session/[^\s'\"<>\\]+?/mc2/(?:playlist|chunklist)\.m3u8[^\s'\"<>\\]*",
        r"https?://[^\s'\"<>\\]*jetstre\.am/session/[^\s'\"<>\\]*\.m3u8[^\s'\"<>\\]*",
    ]
    for url in ["https://mctv.live/", "https://mctv.live/#canli"]:
        try:
            r = requests.get(url, headers={**H, "Referer": "https://mctv.live/"}, timeout=15)
            for pat in pats:
                m = re.findall(pat, r.text)
                if m:
                    link = m[0].replace("\\/", "/").replace("chunklist.m3u8", "playlist.m3u8")
                    print("MC BULUNDU:", link[:140])
                    return link
        except Exception as e:
            print("MC REQ HATA", e)
    # Sayfada yoksa Playwright
    try:
        from playwright.sync_api import sync_playwright
        found = []
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            pg = b.new_page(user_agent=H["User-Agent"])
            pg.on("response", lambda r: found.append(r.url) if "jetstre" in r.url and ".m3u8" in r.url else None)
            pg.goto("https://mctv.live/#canli", timeout=20000, wait_until="domcontentloaded")
            pg.wait_for_timeout(4000)
            try: pg.click("video, button, .play-button", timeout=1000)
            except: pass
            pg.wait_for_timeout(5000)
            b.close()
        if found:
            link = found[0].replace("chunklist.m3u8", "playlist.m3u8")
            print("MC PW BULUNDU:", link[:140])
            return link
    except Exception as e:
        print("MC PW HATA", e)
    return None

def req_link(page, key):
    try:
        r = requests.get(page, headers=H, timeout=10)
        return bul(r.text, key)
    except: return None

def pw_link(page, key):
    try:
        from playwright.sync_api import sync_playwright
        found = []
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            pg = b.new_page(user_agent=H["User-Agent"])
            pg.on("response", lambda r: found.append(r.url) if ".m3u8" in r.url else None)
            pg.goto(page, timeout=15000, wait_until="domcontentloaded")
            pg.wait_for_timeout(3000)
            try: pg.click("video, button, .play-button", timeout=1000)
            except: pass
            pg.wait_for_timeout(4000)
            b.close()
        for u in found:
            if key in u.lower(): return u.replace("chunklist.m3u8", "playlist.m3u8")
        for u in found:
            if ".m3u8" in u: return u.replace("chunklist.m3u8", "playlist.m3u8")
    except Exception as e: print("PW HATA", e)
    return None

def fallback_link(fbs, referer):
    hh = dict(H); hh["Referer"] = referer
    for u in fbs:
        try:
            r = requests.get(u, headers=hh, timeout=8)
            if r.status_code in (200, 403, 302):
                print("FALLBACK OLDU", u); return u
        except: pass
    return None

def tek_kanal(item):
    ad, (page, logo, key, fbs, referer) = item
    print("KANAL:", ad, flush=True)
    if ad == "MC TV":
        url = mc_link_bul()
    else:
        url = req_link(page, key) or fallback_link(fbs, referer)
        if not url:
            print(" -> PW deneniyor", ad, flush=True)
            url = pw_link(page, key)
    print(" ->", "BULUNDU" if url else "BULUNAMADI", ad, flush=True)
    return (ad, logo, referer, url)

def main():
    print("=" * 50)
    print("MIRTI68 EKSTRA - HEPSI BERABER")
    print("=" * 50)
    if not os.path.exists(OUT):
        open(OUT, "w", encoding="utf-8").write('#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"\n')
    lines = open(OUT, encoding="utf-8-sig").read().splitlines()
    eski = {}
    for i, l in enumerate(lines):
        if l.startswith("# MIRTI68_EKSTRA"):
            for j in range(i, min(i+6, len(lines))):
                if lines[j].startswith("http"): eski[l.strip()] = lines[j].strip(); break

    with ThreadPoolExecutor(max_workers=3) as ex:
        sonuclar = list(ex.map(tek_kanal, CH.items()))

    yeni = []
    for ad, logo, referer, url in sonuclar:
        marker = "# MIRTI68_EKSTRA_" + ad.replace(" ", "") + "_AUTO"
        if not url:
            url = eski.get(marker)
            if url: print("ESKI KORUNDU", ad)
            else: print("ATLANIYOR", ad); continue
        rec = [marker,
               f'#EXTINF:-1 tvg-name="{ad}" tvg-logo="{LOGO}{logo}" group-title="{GROUP}",{ad}',
               "#EXTVLCOPT:http-referrer=" + referer,
               "#EXTVLCOPT:http-user-agent=" + H["User-Agent"],
               url]
        yeni.append(rec)

    out = []
    skip = False
    for l in lines:
        if l.startswith("# MIRTI68_EKSTRA") and any(n[0] == l.strip() for n in yeni):
            skip = True; continue
        if skip:
            if l.startswith("http"): skip = False
            continue
        out.append(l)

    idx = len(out)
    for i, l in enumerate(out):
        if 'group-title="' in l and "ULUSAL" in re.sub(r"[^A-Za-z0-9]", "", l):
            idx = i; break
    for n in reversed(yeni):
        out[idx:idx] = n

    shutil.copy2(OUT, OUT + ".bak")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print("BİTTİ - Toplam:", sum(1 for l in out if l.startswith("#EXTINF")))

if __name__ == "__main__":
    main()
