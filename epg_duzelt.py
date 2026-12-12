
# epg_duzelt.py v3 - LISTEYI AL, EPG'YE GORE tvg-id DEGISTIR
# Mantik: Tahmin tablosu YOK. EPG xml'i indirir, <channel id="..."> + <display-name> okur,
# listedeki kanal ismiyle eslestirir, tvg-id'yi EPG'deki gercek id ile degistirir.
# Kullanim: mirti68.m3u ile ayni klasor: python epg_duzelt.py
import re, urllib.request, xml.etree.ElementTree as ET

GIRIS = "mirti68.m3u"
CIKIS = "mirti68.m3u"
EPG_URLS = [
    "https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml",
    "https://epgshare01.online/epgshare01/epg_ripper_TR1.xml",
    "https://epgshare01.online/epgshare01/epg_ripper_TR3.xml",
]

def norm(s):
    s = (s or "").lower()
    for a, b in [("ç","c"),("ğ","g"),("ı","i"),("ö","o"),("ş","s"),("ü","u"),("â","a"),("î","i"),("û","u")]:
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]", "", s)
    # hd/fhd/4k gibi ekleri at, eslesme icin temiz isim kalsin
    for ek in ["fhd", "uhd", "4k", "2k", "hd", "sd"]:
        if s.endswith(ek):
            s = s[: -len(ek)]
    return s

# 1) EPG'leri indir, id -> display-name haritasi kur
epg_map = {}  # norm(display-name) -> gercek epg id
for url in EPG_URLS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=30).read()
        root = ET.fromstring(data)
        for ch in root.findall(".//channel"):
            cid = ch.get("id", "").strip()
            if not cid:
                continue
            for dn in ch.findall("display-name"):
                if dn.text:
                    epg_map.setdefault(norm(dn.text), cid)
            # id'nin kendisi de bir isim olabilir
            epg_map.setdefault(norm(cid), cid)
        print(f"EPG okundu: {url} -> toplam {len(epg_map)} isim")
    except Exception as e:
        print(f"EPG okunamadi, atlaniyor: {url} ({e})")

with open(GIRIS, encoding="utf-8", errors="ignore") as f:
    satirlar = f.read().splitlines()

# 2) Eski #EXTM3U'lari at, tek baslik yaz
baslik = "#EXTM3U " + " ".join(f'x-tvg-url="{u}"' for u in EPG_URLS)
ham = [s for s in satirlar if not s.startswith("#EXTM3U")]

# 3) Sahipsiz #EXTVLCOPT temizle
temiz = []
for s in ham:
    if s.startswith("#EXTVLCOPT"):
        if temiz and temiz[-1].startswith("#EXTINF"):
            temiz.append(s)
    else:
        temiz.append(s)

# 4) Her kanali EPG'ye gore eslestir
yeni, eslesen, eslesmeyen = [baslik], 0, []
for s in temiz:
    if s.startswith("#EXTINF"):
        # Kanal adi = virgulden sonraki isim, yoksa tvg-name
        ad = s.rsplit(",", 1)[-1].strip() if "," in s else ""
        m = re.search(r'tvg-name="([^"]+)"', s)
        tvg_name = m.group(1) if m else ""
        m2 = re.search(r'tvg-id="([^"]+)"', s)
        eski_id = m2.group(1) if m2 else ""
        # deneme sirasi: kanal adi -> tvg-name -> eski tvg-id
        yeni_id = None
        for aday in [ad, tvg_name, eski_id]:
            if aday and norm(aday) in epg_map:
                yeni_id = epg_map[norm(aday)]
                break
        if yeni_id:
            eslesen += 1
            if m2:
                s = s.replace(f'tvg-id="{eski_id}"', f'tvg-id="{yeni_id}"', 1)
            else:
                s = s.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-id="{yeni_id}"', 1)
        else:
            eslesmeyen.append(ad or tvg_name or eski_id or s[:60])
    yeni.append(s)

with open("mirti68.yedek.m3u", "w", encoding="utf-8") as f:
    f.write("\n".join(satirlar))
with open(CIKIS, "w", encoding="utf-8") as f:
    f.write("\n".join(yeni))
with open("epg_eslesmeyen.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(set(eslesmeyen))))

print(f"Bitti. {len(yeni)} satir, {eslesen} kanal EPG'ye gore degisti.")
print(f"Eslesmeyen: {len(set(eslesmeyen))} kanal -> epg_eslesmeyen.txt dosyasina yazildi")
