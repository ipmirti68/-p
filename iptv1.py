import re, os, shutil, requests

OUT = "mirti68_ekstra.m3u"
GROUP = "🟨◆  ULUSAL"
LOGO = "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/"
H = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Referer": "https://mctv.live/",
}

MC_REFERANS = "https://n2.burst.cdn.jetstre.am/session/450f4c594b612903b7d42d421fb93c21/sz/mceutv/wowza4/live/mc2/chunklist.m3u8"

CH = {
    "MC TV": ("mc.png", "https://mctv.live/", [MC_REFERANS], "https://mctv.live/"),
    "A2 TV": ("a2.png", "https://www.atv.com.tr/", 
              ["https://rnttwmjcin.turknet.ercdn.net/lcpmve",
               "https://trkvz-m.ercdn.net/trkvz-temp/a2tvm.m3u8"], "https://www.atv.com.tr/"),
    "BEYAZ TV": ("beyaztv.png", "https://www.beyaztv.com.tr/",
                 ["https://beyaztv-live.daioncdn.net/beyaztv/beyaztv.m3u8",
                  "https://mn-nl.mncdn.com/blutv_beyaztv2/live_720p2000000kbps/index.m3u8"], "https://www.beyaztv.com.tr/"),
    "DMAX": ("dmax.png", "https://www.dmax.com.tr/", [], "https://www.dmax.com.tr/"),
    "TLC": ("tlc.png", "https://www.tlctv.com.tr/", [], "https://www.tlctv.com.tr/"),
    "BI KANAL": ("bikanal.png", "https://www.bikanal.com/", [], "https://www.bikanal.com/"),
    "TYT TURK": ("tytturk.png", "https://tytturk.com/", [], "https://tytturk.com/"),
    "SHOWMAX": ("showmax.png", "https://www.showmax.com.tr/",
                ["https://showmax-live.daioncdn.net/showmax/showmax.m3u8"], "https://www.showmax.com.tr/"),
    "GZT TV": ("gzt.png", "https://gzttv.tr/", [], "https://gzttv.tr/"),
    "TV8 BUCUK": ("tv8bucuk.png", "https://www.tv8.com.tr/", [], "https://www.tv8.com.tr/"),
}

def teyit_et(url, referer):
    if not url:
        return False
    hh = dict(H); hh["Referer"] = referer
    try:
        r = requests.get(url, headers=hh, timeout=12)
        print(f"  TEYİT: {url[:80]} -> {r.status_code}", flush=True)
        if r.status_code == 200 and "#EXTM3U" in r.text[:2000]:
            print("  TEYİT OK ✅", flush=True)
            return True
        if r.status_code in (403, 302) and len(r.text) > 100:
            print("  TEYİT OK (403 ama içerik var) ✅", flush=True)
            return True
        print("  TEYİT BAŞARISIZ ❌", flush=True)
        return False
    except Exception as e:
        print("  TEYİT HATA:", e, flush=True)
        return False

def mc_link_bul():
    print("MC: referans kontrol...", flush=True)
    if teyit_et(MC_REFERANS, "https://mctv.live/"):
        return MC_REFERANS
    print("MC: referans olmadı, siteden yenisi aranıyor...", flush=True)
    try:
        r = requests.get("https://mctv.live/", headers=H, timeout=15)
        for pat in [
            r"https?://n\d+\.(?:burst\.)?cdn\.jetstre\.am/session/[^\s'\"<>\\]+?/sz/mceutv/wowza4/live/mc2/(?:playlist|chunklist)\.m3u8[^\s'\"<>\\]*",
            r"https?://[^\s'\"<>\\]*jetstre\.am/session/[^\s'\"<>\\]*mc2[^\s'\"<>\\]*\.m3u8[^\s'\"<>\\]*",
        ]:
            for aday in re.findall(pat, r.text):
                aday = aday.replace("\\/", "/")
                if teyit_et(aday, "https://mctv.live/"):
                    return aday
    except Exception as e:
        print("MC site hata:", e)
    return None

def main():
    if not os.path.exists(OUT):
        open(OUT, "w", encoding="utf-8").write('#EXTM3U x-tvg-url="https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"\n')
    lines = open(OUT, encoding="utf-8-sig").read().splitlines()
    eski = {}
    for i, l in enumerate(lines):
        if l.startswith("# MIRTI68_EKSTRA"):
            for j in range(i, min(i+7, len(lines))):
                if lines[j].startswith("http"): eski[l.strip()] = lines[j].strip(); break

    yeni = []
    for ad, (logo, ref, fbs, referer) in CH.items():
        print(f"\nKANAL: {ad}", flush=True)
        url = None
        if ad == "MC TV":
            url = mc_link_bul()
        else:
            for fb in fbs:
                if teyit_et(fb, referer):
                    url = fb
                    break
        marker = "# MIRTI68_EKSTRA_" + ad.replace(" ", "") + "_AUTO"
        if not url:
            if eski.get(marker):
                print(f"ESKİ KORUNDU: {ad}")
                continue
            print(f"ATLANIYOR (teyitsiz): {ad}")
            continue
        extinf = f'#EXTINF:-1 tvg-id="{ad}" tvg-name="{ad}" tvg-logo="{LOGO}{logo}" tvg-rec="3" catchup="flussonic" catchup-days="1" catchup-source="{url.split("?")[0]}?from={{utc}}&to={{lutc}}" group-title="{GROUP}",{ad}'
        yeni.append([marker, extinf,
            "#EXTVLCOPT:http-referrer=" + referer,
            "#EXTVLCOPT:http-user-agent=" + H["User-Agent"],
            url])
        print(f"  EKLENECEK: {ad}")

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

    # Ekstra dosyasının başına ekle
    idx = 1 if out and out[0].startswith("#EXTM3U") else 0
    for n in reversed(yeni):
        out[idx:idx] = n

    shutil.copy2(OUT, OUT + ".bak")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print(f"\nBİTTİ - {OUT} güncellendi, ana listeye dokunulmadı")
    print(f"Eklenen: {len(yeni)} kanal")

if __name__ == "__main__":
    main()
