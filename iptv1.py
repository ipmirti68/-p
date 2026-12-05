from playwright.sync_api import sync_playwright
import re, os, shutil, requests

OUT = "mirti68_ekstra.m3u"
GROUP = "🟨◆  ULUSAL"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.atv.com.tr/"}

# ad: (sayfa, logo, anahtar, fallbacklar)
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
LOGO = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"

def bul(html, key):
    urls = re.findall(r"https?://[^\s'\"<>\\]+\.m3u8[^\s'\"<>\\]*", html)
    for u in urls:
        if key in u.lower() or "daioncdn" in u or "ercdn" in u or "jetstre" in u:
            return u.replace("\\/", "/")
    return None

def req_link(page, key):
    try:
        r = requests.get(page, headers=H, timeout=20)
        u = bul(r.text, key)
        if u: return u
        for src in re.findall(r'<iframe[^>]+src=["\']([^"\']+)["\']', r.text, re.I):
            if src.startswith("http"):
                u = req_link(src, key)
                if u: return u
    except Exception as e: print("REQ HATA", e)
    return None

def pw_link(page, key):
    found = []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(user_agent=H["User-Agent"])
        pg.on("response", lambda r: found.append(r.url) if ".m3u8" in r.url else None)
        try:
            pg.goto(page, timeout=60000, wait_until="domcontentloaded")
            pg.wait_for_timeout(4000)
            for s in ["video", "button", ".play-button", "[class*=play]", ".player"]:
                try: pg.click(s, timeout=800); pg.wait_for_timeout(1000)
                except: pass
            pg.wait_for_timeout(5000)
            for f in pg.frames:
                try:
                    for u in re.findall(r"https?://[^\s'\"<>]+\.m3u8[^\s'\"<>]*", f.content()):
                        found.append(u)
                except: pass
        except Exception as e: print("PW HATA", e)
        b.close()
    for u in found:
        if key in u.lower(): return u
    for u in found:
        if ".m3u8" in u.lower(): return u
    return None

def fallback_link(fbs):
    for u in fbs:
        try:
            r = requests.get(u, headers=H, timeout=10)
            if r.status_code in (200, 403):  # A2 403 veriyor ama playerda açılıyor
                print("FALLBACK OLDU", u)
                return u
        except: pass
    return None

def get_link(page, key, fbs):
    return req_link(page, key) or pw_link(page, key) or fallback_link(fbs)

def main():
    if not os.path.exists(OUT):
        txt = '#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"\n'
        open(OUT, "w", encoding="utf-8").write(txt)
    lines = open(OUT, encoding="utf-8-sig").read().splitlines()
    # eski marker -> url
    eski = {}
    for i, l in enumerate(lines):
        if l.startswith("# MIRTI68_EKSTRA"):
            for j in range(i, min(i+5, len(lines))):
                if lines[j].startswith("http"):
                    eski[l.strip()] = lines[j].strip()
    # yeni kayıtlar
    yeni = []
    for ad, (page, logo, key, fbs) in CH.items():
        marker = "# MIRTI68_EKSTRA_" + ad.replace(" ", "") + "_AUTO"
        print("KANAL:", ad)
        url = get_link(page, key, fbs) or eski.get(marker)
        if not url:
            print("BULUNAMADI, atlanıyor"); continue
        print("BULUNDU", url[:80])
        ext = f'#EXTINF:-1 tvg-name="{ad}" tvg-logo="{LOGO}{logo}" group-title="{GROUP}",{ad}'
        yeni.append([marker, ext, url])
    # eski marker'lıları sil, diğerleri kalsın
    out_lines = []
    skip = False
    for l in lines:
        if l.startswith("# MIRTI68_EKSTRA"):
            # bu marker bizim listede mi?
            if any(n[0] == l.strip() for n in yeni):
                skip = True; continue
        if skip:
            if l.startswith("http"):
                skip = False
            continue
        out_lines.append(l)
    # ULUSAL'ın başına ekle, yoksa sona
    idx = next((i for i, l in enumerate(out_lines) if 'group-title="' in l and "ULUSAL" in re.sub(r"[^A-Za-z0-9]", "", l)), len(out_lines))
    for n in reversed(yeni):
        out_lines[idx:idx] = n
    shutil.copy2(OUT, OUT + ".bak")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(out_lines) + "\n")
    print("BİTTİ, toplam:", sum(1 for l in out_lines if l.startswith("#EXTINF")))

if __name__ == "__main__":
    main()
