import re, os, shutil, requests
from concurrent.futures import ThreadPoolExecutor

OUT = "mirti68_ekstra.m3u"
GROUP = "🟨◆  ULUSAL"
LOGO = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"
H = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Referer": "https://mctv.live/",
}

# SENİN REFERANSIN
MC_REFERANS = "https://n2.burst.cdn.jetstre.am/session/450f4c594b612903b7d42d421fb93c21/sz/mceutv/wowza4/live/mc2/chunklist.m3u8"

CH = {
    "MC TV": ("https://mctv.live/", "mctv.png", "mceu", [], "https://mctv.live/"),
    "DMAX": ("https://www.dmax.com.tr/canli-izle", "dmax.png", "dmax", [], "https://www.dmax.com.tr/"),
    "TLC": ("https://www.tlctv.com.tr/canli-izle", "tlc.png", "tlc", [], "https://www.tlctv.com.tr/"),
    "BI KANAL": ("https://www.bikanal.com/canli-yayin", "bikanal.png", "bikanal", [], "https://www.bikanal.com/"),
    "TYT TURK": ("https://tytturk.com/", "tytturk.png", "tyt", [], "https://tytturk.com/"),
    "SHOWMAX": ("https://www.showmax.com.tr/canliyayin", "showmax.png", "showmax",
                ["https://showmax-live.daioncdn.net/showmax/showmax.m3u8"], "https://www.showmax.com.tr/"),
    "GZT TV": ("https://gzttv.tr/", "gzt.png", "gzt", [], "https://gzttv.tr/"),
    "A2 TV": ("https://www.atv.com.tr/a2tv/canli-yayin", "a2.png", "a2tv",
              ["https://trkvz-m.ercdn.net/trkvz-temp/a2tvm.m3u8"], "https://www.atv.com.tr/"),
    "BEYAZ TV": ("https://m.beyaztv.com.tr/canli-yayin/", "beyaztv.png", "beyaztv",
                 ["https://beyaztv-live.daioncdn.net/beyaztv/beyaztv.m3u8",
                  "https://mn-nl.mncdn.com/blutv_beyaztv2/live_720p2000000kbps/index.m3u8"], "https://www.beyaztv.com.tr/"),
    "TV8 BUCUK": ("https://img.tv8bucuk.com/tv8-5-canli-yayin", "tv8bucuk.png", "tv8", [], "https://www.tv8.com.tr/"),
}

def teyit_et(url, referer):
    """Önce bak, teyit et, sonra ekle"""
    if not url:
        return False
    hh = dict(H); hh["Referer"] = referer
    try:
        r = requests.get(url, headers=hh, timeout=12)
        print(f"  TEYİT: {url[:80]} -> HTTP {r.status_code}", flush=True)
        # A2 / BEYAZ 403 veriyor ama playerda açılıyor, onu da kabul et
        # ama içerik boşsa kabul etme
        if r.status_code == 200 and "#EXTM3U" in r.text[:2000]:
            print("  TEYİT OK", flush=True)
            return True
        if r.status_code in (403, 302) and len(r.text) > 100:
            print("  TEYİT OK (403 ama içerik var)", flush=True)
            return True
        print("  TEYİT BAŞARISIZ", flush=True)
        return False
    except Exception as e:
        print("  TEYİT HATA:", e, flush=True)
        return False

def mc_link_bul():
    print("MC: referans kontrol ediliyor...", flush=True)
    # 1. Önce senin referansına bak
    if teyit_et(MC_REFERANS, "https://mctv.live/"):
        print("MC: referans teyit edildi, aynısı ekleniyor", flush=True)
        return MC_REFERANS
    # 2. Olmadıysa siteden aynı kalıpta yenisini bul
    print("MC: referans olmadı, siteden yenisi aranıyor...", flush=True)
    try:
        r = requests.get("https://mctv.live/", headers=H, timeout=15)
        pats = [
            r"https?://n\d+\.(?:burst\.)?cdn\.jetstre\.am/session/[^\s'\"<>\\]+?/sz/mceutv/wowza4/live/mc2/(?:playlist|chunklist)\.m3u8[^\s'\"<>\\]*",
            r"https?://[^\s'\"<>\\]*jetstre\.am/session/[^\s'\"<>\\]*mc2[^\s'\"<>\\]*\.m3u8[^\s'\"<>\\]*",
        ]
        for pat in pats:
            for aday in re.findall(pat, r.text):
                aday = aday.replace("\\/", "/")
                if teyit_et(aday, "https://mctv.live/"):
                    print("MC: yeni link teyit edildi:", aday[:120])
                    return aday
    except Exception as e:
        print("MC site hata:", e)
    print("MC: teyitli link bulunamadı")
    return None

def bul(html, key):
    for u in re.findall(r"https?://[^\s'\"<>\\]+\.m3u8[^\s'\"<>\\]*", html or ""):
        lu = u.lower()
        if key in lu or "daioncdn" in lu or "ercdn" in lu or "mncdn" in lu:
            return u.replace("\\/", "/")
    return None

def tek_kanal(item):
    ad, (page, logo, key, fbs, referer) = item
    print("\nKANAL:", ad, flush=True)
    url = None
    if ad == "MC TV":
        url = mc_link_bul()
    else:
        # 1. Sayfadan bul
        aday = None
        try:
            r = requests.get(page, headers=H, timeout=10)
            aday = bul(r.text, key)
        except: pass
        # 2. Bulduğunu teyit et
        if aday and teyit_et(aday, referer):
            url = aday
        else:
            # 3. Fallbackleri tek tek teyit et
            for fb in fbs:
                if teyit_et(fb, referer):
                    url = fb
                    break
    print(" ->", "TEYİTLİ EKLENECEK" if url else "TEYİTSİZ - EKLENMEYECEK", ad, flush=True)
    return (ad, logo, referer, url)

def main():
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
            # Teyit yoksa eski kalsın, silme
            eski_url = eski.get(marker)
            if eski_url:
                print("ESKİ KORUNDU (teyitsiz):", ad)
                continue
            print("ATLANIYOR (teyitsiz, eskisi de yok):", ad)
            continue
        yeni.append([marker,
            f'#EXTINF:-1 tvg-name="{ad}" tvg-logo="{LOGO}{logo}" group-title="{GROUP}",{ad}',
            "#EXTVLCOPT:http-referrer=" + referer,
            "#EXTVLCOPT:http-user-agent=" + H["User-Agent"],
            url])

    # Sadece teyitli olanların eski bloğunu sil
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
    print("\nBİTTİ - Sadece teyitli olanlar eklendi")

if __name__ == "__main__":
    main()
