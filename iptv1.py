import re, os, shutil, requests
from concurrent.futures import ThreadPoolExecutor

OUT = "mirti68_ekstra.m3u"
GROUP = "🟨◆  ULUSAL"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.atv.com.tr/"}
LOGO = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"

CH = {
 "MC TV": ("https://mctv.live/", "mctv.png", "mceu", ["https://jetstre.am/mceu/mceu.m3u8"]),
 "SHOWMAX": ("https://www.showmax.com.tr/canliyayin", "showmax.png", "showmax", ["https://showmax-live.daioncdn.net/showmax/showmax.m3u8"]),
 "A2 TV": ("https://www.atv.com.tr/a2tv/canli-yayin", "a2.png", "a2tv", ["https://trkvz-live.daioncdn.net/a2tv/a2tv.m3u8"]),
 "DMAX": ("https://www.dmax.com.tr/canli-izle", "dmax.png", "dmax", []),
 "TLC": ("https://www.tlctv.com.tr/canli-izle", "tlc.png", "tlc", []),
 "BI KANAL": ("https://www.bikanal.com/canli-yayin", "bikanal.png", "bikanal", []),
 "TYT TURK": ("https://tytturk.com/", "tytturk.png", "tyt", []),
 "GZT TV": ("https://gzttv.tr/", "gzt.png", "gzt", []),
 "BEYAZ TV": ("https://m.beyaztv.com.tr/canli-yayin/", "beyaztv.png", "beyaztv", ["https://beyaztv-live.daioncdn.net/beyaztv/beyaztv.m3u8"]),
 "TV8 BUCUK": ("https://img.tv8bucuk.com/tv8-5-canli-yayin", "tv8bucuk.png", "tv8", []),
}

def bul(html, key):
    for u in re.findall(r"https?://[^\s'\"<>\\]+\.m3u8[^\s'\"<>\\]*", html or ""):
        if key in u.lower() or "daioncdn" in u or "ercdn" in u or "jetstre" in u:
            return u.replace("\\/", "/")
    return None

def req_link(page, key):
    try:
        r = requests.get(page, headers=H, timeout=10)
        return bul(r.text, key)
    except: return None

def pw_link(page, key):
    # sadece gerekirse çağrılıyor, 20 sn'de kesiliyor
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
            if key in u.lower(): return u
        for u in found:
            if ".m3u8" in u: return u
    except Exception as e: print("PW HATA", e)
    return None

def fallback_link(fbs):
    for u in fbs:
        try:
            r = requests.get(u, headers=H, timeout=8)
            if r.status_code in (200, 403):
                print("FALLBACK OLDU", u); return u
        except: pass
    return None

def tek_kanal(item):
    ad, (page, logo, key, fbs) = item
    print("KANAL:", ad, flush=True)
    url = req_link(page, key) or fallback_link(fbs)
    if not url:
        print(" -> PW deneniyor", ad, flush=True)
        url = pw_link(page, key)
    print(" ->", "BULUNDU" if url else "BULUNAMADI", ad, flush=True)
    return ad, logo, url

def main():
    if not os.path.exists(OUT):
        open(OUT, "w", encoding="utf-8").write('#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"\n')
    lines = open(OUT, encoding="utf-8-sig").read().splitlines()
    eski = {}
    for i, l in enumerate(lines):
        if l.startswith("# MIRTI68_EKSTRA"):
            for j in range(i, min(i+5, len(lines))):
                if lines[j].startswith("http"): eski[l.strip()] = lines[j].strip()

    # 3'er 3'er paralel - 30dk -> 1-2dk
    with ThreadPoolExecutor(max_workers=3) as ex:
        sonuclar = list(ex.map(tek_kanal, CH.items()))

    yeni = []
    for ad, logo, url in sonuclar:
        if not url: url = eski.get("# MIRTI68_EKSTRA_" + ad.replace(" ", "") + "_AUTO")
        if not url: continue
        marker = "# MIRTI68_EKSTRA_" + ad.replace(" ", "") + "_AUTO"
        ext = f'#EXTINF:-1 tvg-name="{ad}" tvg-logo="{LOGO}{logo}" group-title="{GROUP}",{ad}'
        yeni.append([marker, ext, url])

    out = []
    skip = False
    for l in lines:
        if l.startswith("# MIRTI68_EKSTRA") and any(n[0] == l.strip() for n in yeni):
            skip = True; continue
        if skip:
            if l.startswith("http"): skip = False
            continue
        out.append(l)
    idx = next((i for i, l in enumerate(out) if 'group-title="' in l and "ULUSAL" in re.sub(r"[^A-Za-z0-9]", "", l)), len(out))
    for n in reversed(yeni): out[idx:idx] = n
    shutil.copy2(OUT, OUT + ".bak")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print("BİTTİ")

if __name__ == "__main__":
    main()
