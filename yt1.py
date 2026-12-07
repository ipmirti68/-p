import re, urllib.request

# ===== TEK DOSYA - AYARLAR BURADA, YAML YOK =====
BASLIK = "Bu yayın YOUTUBE yayını"  # EPG yerine cikan yazi, bunu degistir yeter
KAYNAK = "https://raw.githubusercontent.com/yaskar661-lgtm/yaskar661-lgtm.github.io/refs/heads/main/yt1.m3u"
HEDEF = "mirti68test.m3u"  # Test tamam olunca bunu "mirti68.m3u" yap
# ================================================

# SIRA ONEMLI: DIZI, SINEMA'dan ONCE kontrol edilir
GRUPLAR = [
    ("🟦◆ HABER 📰", ["HABER","CNN","NTV","A HABER","HABER TURK","TGRT","TV100","HABER GLOBAL","24 TV","MEDYA HABER","KRT","APARA","A NEWS","TVNET","SOZCU","EYS TV","FLASH TV","ABB WEB","AKIT TV","BEINSPOR HABER"]),
    ("⬜◆ DİNİ 🤲", ["VAV TV","DIYANET","BIZIM EV","DINI"]),
    ("🟥◆ ÇOCUK 🧒", ["COCUK","BEBEFIN","SIRINLER","KRAL SAKIR","NILOYA","RAFADAN","TOM JERRY","MY LITTLE PONY","CARTOON","GUMBALL","WHERE'S CHICKY","DIYANET COCUK","NAT GEO KIDS","TRT COCUK","SEALOOK"]),
    ("🎭◆ DİZİ - 7/24  ⭕▶", ["GUZEL KOYLU","MENAJERIMI ARA","ASK YENIDEN","KARDES PAYI","YARGI","GELSIN HAYAT","GULDUR","CICEK TAKSI","SEKSENLER","AVRUPA YAKASI","YEDI NUMARA","BIZIMKILER","LEYLA ILE MECNUN","CUKUR","CENNET MAHALLESI","ESREF RUYA","GADDAR","SELENA","DIRILIS","MUCIZE DOKTOR","ADANALI","KANAL D ARSIV","FETIHLER","YETENEK","TOLGSHOW","IBRAHIM SELIM","MR BEAN","IKINCI EL"]),
    ("⬛◆  SİNEMA  🎬", ["FILM","KEMAL SUNAL","ARZU FILM","FILM ATOLYESI","TURK FILM","AKSIYON FILM","WARNER"]),
    ("🩷◆  RADYO  📻", ["RADYO","RADIO"]),
    ("🎵 MÜZİK", ["MUZIK","MUSIC","KLIP","KONSER"]),
    ("🟫◆  BELGESEL 🏔", ["NATURETIME","NAT GEO","SURVIVING","INSIDE THE WORLD","GEZ DOLAS","ANTIK"]),
]
VARSAYILAN = "⬛◆  SİNEMA  🎬"

def buyuk(s):
    s = s.replace("i","İ").replace("ı","I").replace("ş","Ş").replace("ğ","Ğ").replace("ü","Ü").replace("ö","Ö").replace("ç","Ç")
    return s.upper()

def norm(s):
    s = s.upper()
    for a,b in [("İ","I"),("ı","I"),("Ş","S"),("Ğ","G"),("Ü","U"),("Ö","O"),("Ç","C")]:
        s = s.replace(a,b)
    return s

def grup_bul(ad):
    n = norm(ad)
    for grup, keys in GRUPLAR:
        for k in keys:
            if norm(k) in n:
                return grup
    return VARSAYILAN

def tvg_id(ad):
    return re.sub(r"[^a-z0-9]+",".", norm(ad).lower()).strip(".")

data = urllib.request.urlopen(KAYNAK).read().decode("utf-8", errors="ignore")
lines = [l for l in data.splitlines() if not l.strip().upper().startswith("#EXTM3U")]
kanallar = []
i = 0
while i < len(lines):
    l = lines[i].strip()
    if l.startswith("#EXTINF"):
        ad = buyuk(l.split(",",1)[-1].strip()) if "," in l else ""
        url = lines[i+1].strip() if i+1 < len(lines) else ""
        if ad and url.startswith("http"):
            kanallar.append((ad, url))
        i += 2
    else:
        i += 1

sirali = [g for g,_ in GRUPLAR]
by = {g: [] for g in sirali}
for ad, url in kanallar:
    by.setdefault(grup_bul(ad), []).append((ad, url))

out = []
out.append("#EXTM3U")
out.append(f"# {BASLIK}")
out.append("")
for g in sirali:
    for ad, url in by.get(g, []):
        out.append(f'#EXTINF:-1 tvg-id="{tvg_id(ad)}" group-title="{g}",{ad}')
        out.append(url)
        out.append("")

with open(HEDEF, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print(f"{len(kanallar)} kanal -> {HEDEF}")
for g in sirali:
    print(g, len(by.get(g, [])))
