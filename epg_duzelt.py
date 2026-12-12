
# epg_duzelt.py v5 - LISTEYI AL, EPG'YE GORE tvg-id DEGISTIR + COPLERI TEMIZLE
# v5 farki:
#  - Altinda link olmayan sahipsiz #EXTINF satirini siliyor (TRT1 / ATV'deki 1. satir gibi)
#  - Ayni kanal + ayni link tekrar ediyorsa tekine dusuruyor
#  - Bos tvg-id="" ise EPG'den dolduruyor
import re, urllib.request, xml.etree.ElementTree as ET

GIRIS = "mirti68.m3u"
CIKIS = "mirti68.m3u"
EPG_URLS = ["https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"]

def norm(s):
    s = (s or "").lower()
    for a, b in [("ç","c"),("ğ","g"),("ı","i"),("ö","o"),("ş","s"),("ü","u"),("â","a"),("î","i"),("û","u")]:
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]", "", s)
    for ek in ["fhd", "uhd", "4k", "2k", "hd", "sd"]:
        if s.endswith(ek):
            s = s[: -len(ek)]
    if s.endswith("tr") and len(s) > 3:
        s = s[: -2]
    return s

epg_map = {}
for url in EPG_URLS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=30).read()
        root = ET.fromstring(data)
        for ch in root.findall(".//channel"):
            cid = (ch.get("id") or "").strip()
            if not cid:
                continue
            for dn in ch.findall("display-name"):
                if dn.text:
                    epg_map.setdefault(norm(dn.text), cid)
            epg_map.setdefault(norm(cid), cid)
        print(f"EPG okundu: {url} -> {len(epg_map)} isim")
        print("EPG ornek id'ler:", list(dict.fromkeys(epg_map.values()))[:8])
    except Exception as e:
        print(f"EPG okunamadi: {url} ({e})")

with open(GIRIS, encoding="utf-8", errors="ignore") as f:
    satirlar = f.read().splitlines()

baslik = "#EXTM3U " + " ".join(f'x-tvg-url="{u}"' for u in EPG_URLS)
ham = [s for s in satirlar if not s.startswith("#EXTM3U")]

# Bloklara ayir: EXTINF + EXTVLCOPT'ler + URL
bloklar, cur = [], None
for s in ham:
    if s.startswith("#EXTINF"):
        if cur:
            bloklar.append(cur)
        cur = [s]
    elif cur is not None:
        cur.append(s)
    # EXTINF disinda basibos satir (banner vs.) atlanir, blok disi sayilmaz
if cur:
    bloklar.append(cur)

yeni, degisen, ayni, silinen_sahipsiz, silinen_tekrar = [baslik], 0, 0, 0, 0
gorulen = set()
eslesmeyen = set()
for blok in bloklar:
    extinf = blok[0]
    vlcopt = [x for x in blok[1:] if x.startswith("#EXTVLCOPT")]
    url = next((x for x in blok[1:] if x.startswith("http")), None)
    if not url:
        silinen_sahipsiz += 1  # altinda link yok, cop
        continue
    # Ayni kanal + ayni link tekrar mi?
    anahtar = (norm(extinf.rsplit(",", 1)[-1]), url.strip())
    if anahtar in gorulen:
        silinen_tekrar += 1
        continue
    gorulen.add(anahtar)
    # EPG'ye gore tvg-id
    ad = extinf.rsplit(",", 1)[-1].strip() if "," in extinf else ""
    m = re.search(r'tvg-name="([^"]+)"', extinf)
    tvg_name = m.group(1) if m else ""
    m2 = re.search(r'tvg-id="([^"]*)"', extinf)
    eski_id = m2.group(1) if m2 else ""
    yeni_id = None
    for aday in [ad, tvg_name, eski_id]:
        if aday and norm(aday) in epg_map:
            yeni_id = epg_map[norm(aday)]
            break
    if yeni_id:
        if yeni_id != eski_id:
            degisen += 1
            if m2:
                extinf = extinf.replace(f'tvg-id="{eski_id}"', f'tvg-id="{yeni_id}"', 1)
            else:
                extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-id="{yeni_id}"', 1)
        else:
            ayni += 1
    else:
        eslesmeyen.add(ad or tvg_name or eski_id or extinf[:60])
    yeni.append(extinf)
    yeni.extend(vlcopt)
    yeni.append(url)

with open("mirti68.yedek.m3u", "w", encoding="utf-8") as f:
    f.write("\n".join(satirlar))
with open(CIKIS, "w", encoding="utf-8") as f:
    f.write("\n".join(yeni))
with open("epg_eslesmeyen.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(eslesmeyen)))

print(f"Bitti. {len(yeni)} satir yazildi.")
print(f"Degisen: {degisen}, zaten dogru olan: {ayni}")
print(f"Silinen sahipsiz (linksiz) EXTINF: {silinen_sahipsiz}, silinen tekrar: {silinen_tekrar}")
print(f"Eslesmeyen tekil: {len(eslesmeyen)} -> epg_eslesmeyen.txt")
