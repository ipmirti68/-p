# ytube_radio.py - RADYO grubunu mirti68.m3u icinde yerinde gunceller
# Grup: ⏹ RADYO | YOUTUBE  ▶️⭕
# Kural: Grup varsa yerinde guncelle / Grup yoksa BENZER GRUBUN YANINA git / Benzer yoksa en sona ekle
# Baska gruba, siraya, isme, EPG basligina DOKUNMAZ
# Calistirma: python ytube_radio.py
import json, re, subprocess, sys, urllib.request, urllib.parse
from pathlib import Path

WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
HEDEF_GRUP = "⏹️ RADYO | YOUTUBE  ▶️⭕"
HEDEF_DOSYA = Path("mirti68.m3u")

KANALLAR = [
    {"handle": "@gecesozlerimuzik", "etiket": "GECE SOZLERI", "max": 6},
    {"handle": "@radyodinle", "etiket": "RADYO DINLE", "max": 6},
    {"handle": "@zamansizseslertv", "etiket": "NOSTALJI RADYO", "max": 1},
    {"handle": "@GrupFizuu", "etiket": "GRUP FIZUU", "max": 6},
    {"handle": "@Sazphoria", "etiket": "SAZPHORIA", "max": 6},
]

def normalize(s):
    # Sembol / emoji / bosluk sil, sadece harf+rakam kalsin - benzer grup bulmak icin
    return re.sub(r"[^a-z0-9]", "", s.lower())

def yt_dlp_flat(url):
    cmd = ["yt-dlp", "--flat-playlist", "--skip-download", "-J", url]
    out = subprocess.check_output(cmd, text=True, timeout=120)
    data = json.loads(out)
    items = []
    for e in data.get("entries", []):
        vid = e.get("id") or e.get("url")
        title = (e.get("title") or "").strip()
        live = str(e.get("live_status") or e.get("is_live") or "").lower()
        thumb = e.get("thumbnail") or ""
        if vid and len(str(vid)) == 11:
            items.append({"id": str(vid), "title": title, "live": live, "thumbnail": thumb})
    return items

def logo_al(video_id, thumbnail=""):
    if thumbnail:
        return thumbnail
    try:
        q = urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}", safe="")
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?url={q}&format=json", timeout=10) as r:
            d = json.loads(r.read().decode("utf-8"))
            if d.get("thumbnail_url"):
                return d["thumbnail_url"]
    except Exception:
        pass
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"

def temiz_isim(title, etiket, idx):
    t = re.sub(r"[🔴🎙️🎶🌙|]+", "", title or "").strip()
    t = re.sub(r"(?i)\s*(canli|canlı|7/24|live).*?$", "", t).strip()
    t = re.sub(r"\s+", " ", t).upper()
    if not t or len(t) < 3:
        t = f"{etiket} {idx}"
    return t[:45].strip()

def radyo_satirlari():
    blok, yml = [], []
    for k in KANALLAR:
        handle = k["handle"]
        url = f"https://www.youtube.com/{handle}/streams"
        print(f"\n{handle} taraniyor: {url}")
        try:
            items = yt_dlp_flat(url)
        except Exception as e:
            print(f"HATA {handle}: {e} - bu kanal atlandi")
            continue
        canli = [x for x in items if "live" in x["live"] or x["live"] == "true"]
        secilen = (canli + [x for x in items if x not in canli])[:k["max"]]
        for i, it in enumerate(secilen, 1):
            isim = temiz_isim(it["title"], k["etiket"], i)
            ad = isim
            if k["max"] > 1 and ad == k["etiket"]:
                ad = f"{k['etiket']} {i}"
            ad_full = f"{ad} ⭕▶️" if "⭕" not in ad else ad
            epg_id = ad.replace("⭕▶️", "").strip()
            logo = logo_al(it["id"], it.get("thumbnail", ""))
            blok.append(f'#EXTINF:-1 tvg-id="{epg_id}" tvg-name="{epg_id}" tvg-logo="{logo}" group-title="{HEDEF_GRUP}",{ad_full}')
            blok.append(f"{WORKER_BASE}{it['id']}")
            yml.append(f'- ad: "{ad_full}"')
            yml.append(f'  grup: "{HEDEF_GRUP}"')
            yml.append(f'  logo: "{logo}"')
            yml.append(f'  kanal_handle: "{handle}"')
            yml.append(f'  kanal_id: "{it["id"]}"')
            yml.append(f'  yedek_id: "{it["id"]}"')
            yml.append(f'  kaynak: "{url}"')
            yml.append(f'  epg_id: "{epg_id}"')
            print(f"  {i}. {ad_full} | EPG={epg_id} | {it['id']}")
    return blok, yml

def benzer_grup_sonu(govde):
    """HEDEF_GRUP yoksa, benzer grubun bittigi yeri dondur: RADYO / YOUTUBE / MUZIK iceren grup"""
    hedef_norm = normalize(HEDEF_GRUP)
    son_index = None
    i = 0
    while i < len(govde):
        satir = govde[i]
        if satir.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]+)"', satir)
            if m:
                g = normalize(m.group(1))
                # Benzer mi? RADYO geciyor mu veya YOUTUBE geciyor mu
                if ("radyo" in g) or ("youtube" in g) or ("muzik" in g) or ("music" in g):
                    # Bu grubun son satiri = bu EXTINF + altindaki URL
                    son = i + 2 if i + 1 < len(govde) and not govde[i+1].startswith("#") else i + 1
                    son_index = max(son_index or 0, son)
        i += 1
    return son_index

def mirti68_guncelle(yeni_blok):
    if not HEDEF_DOSYA.exists():
        HEDEF_DOSYA.write_text("\n".join(["#EXTM3U"] + yeni_blok) + "\n", encoding="utf-8")
        print(f"\n{HEDEF_DOSYA} yoktu, yeni olusturuldu.")
        return
    satirlar = HEDEF_DOSYA.read_text(encoding="utf-8").splitlines()
    baslik = satirlar[0] if satirlar and satirlar[0].startswith("#EXTM3U") else "#EXTM3U"
    govde = satirlar[1:] if satirlar and satirlar[0].startswith("#EXTM3U") else satirlar
    ilk_index = None
    yeni_govde = []
    i = 0
    while i < len(govde):
        satir = govde[i]
        if satir.startswith("#EXTINF") and f'group-title="{HEDEF_GRUP}"' in satir:
            if ilk_index is None:
                ilk_index = len(yeni_govde)
            i += 1
            if i < len(govde) and not govde[i].startswith("#"):
                i += 1
            continue
        yeni_govde.append(satir)
        i += 1
    if ilk_index is not None:
        print(f"\nGrup bulundu, yerinde guncellendi: {HEDEF_GRUP}")
    else:
        # Grup yok -> BENZER GRUBUN YANINA git
        benzer = benzer_grup_sonu(yeni_govde)
        if benzer is not None:
            ilk_index = benzer
            print(f"\nGrup yoktu, BENZER GRUBUN YANINA eklendi (satir {benzer})")
        else:
            ilk_index = len(yeni_govde)
            print(f"\nBenzer grup yoktu, en sona eklendi")
    son = yeni_govde[:ilk_index] + yeni_blok + yeni_govde[ilk_index:]
    HEDEF_DOSYA.write_text("\n".join([baslik] + son) + "\n", encoding="utf-8")
    print(f"{HEDEF_DOSYA} guncellendi, diger gruplara dokunulmadi.")

def main():
    blok, yml = radyo_satirlari()
    if not blok:
        print("HATA: Hic radyo bulunamadi, mirti68.m3u bozulmasin diye dokunulmadi.")
        sys.exit(1)
    Path("radyo.m3u").write_text("\n".join(["#EXTM3U"] + blok) + "\n", encoding="utf-8")
    Path("radyo_ytube.yml").write_text("\n".join(yml) + "\n", encoding="utf-8")
    mirti68_guncelle(blok)
    print("Bitti: radyo.m3u + radyo_ytube.yml + mirti68.m3u")

if __name__ == "__main__":
    main()
