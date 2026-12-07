import re, urllib.request, os
from concurrent.futures import ThreadPoolExecutor

# ===== TEK DOSYA - AYARLAR BURADA, YAML YOK =====
BASLIK = "Bu yayın YOUTUBE yayını"
KAYNAK = "https://raw.githubusercontent.com/yaskar661-lgtm/yaskar661-lgtm.github.io/refs/heads/main/yt1.m3u"
HEDEF = "mirti68.m3u"
KONTROL = True  # True = calismayani ekleme, False = hepsini ekle
ZAMAN_ASIMI = 10
TEKRAR = 2
# ================================================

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

def m3u_parse(text):
    """(ad, url) listesi doner, sirayi korur."""
    lines = [l for l in text.splitlines() if not l.strip().upper().startswith("#EXTM3U")]
    out, i = [], 0
    while i < len(lines):
        l = lines[i].strip()
        if l.startswith("#EXTINF"):
            ad = buyuk(l.split(",",1)[-1].strip()) if "," in l else ""
            while ad.endswith("⭕▶"):
                ad = ad[:-2].strip()
            url = lines[i+1].strip() if i+1 < len(lines) else ""
            if ad and url.startswith("http"):
                out.append((ad, url))
            i += 2
        else:
            i += 1
    return out

def eski_parse(text):
    """Ana liste icin: (ad, url, grup, ham_EXTINF) - grup/EPG/logo bozulmaz."""
    lines = text.splitlines()
    header = []
    for l in lines:
        if l.strip().upper().startswith("#EXTM3U"):
            header.append(l)
            break
        if l.strip().startswith("#") and "EXTINF" not in l:
            header.append(l)
    body = [l for l in lines if not l.strip().upper().startswith("#EXTM3U")]
    out, i = [], 0
    while i < len(body):
        l = body[i].strip()
        if l.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', l)
            grup = m.group(1) if m else ""
            ad = buyuk(l.split(",",1)[-1].strip()) if "," in l else ""
            while ad.endswith("⭕▶"):
                ad = ad[:-2].strip()
            url = body[i+1].strip() if i+1 < len(body) else ""
            if ad and url.startswith("http"):
                out.append((ad, url, grup, l))
            i += 2
        else:
            i += 1
    return header, out

def calisiyor_mu(url):
    for _ in range(TEKRAR):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="GET")
            with urllib.request.urlopen(req, timeout=ZAMAN_ASIMI) as r:
                if r.status != 200:
                    continue
                body = r.read(8000).decode("utf-8", errors="ignore")
                if "#EXTM3U" in body or ".ts" in body or ".m3u8" in body or "#EXT-X-STREAM-INF" in body:
                    return True
                return False
        except Exception:
            continue
    return False

# 1) Kaynagi oku
req = urllib.request.Request(KAYNAK, headers={"User-Agent": "Mozilla/5.0"})
try:
    data = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")
except Exception as e:
    print(f"KAYNAK OKUNAMADI: {KAYNAK} -> {e}")
    raise SystemExit(1)
if "#EXTINF" not in data:
    print("KAYNAK BOS / M3U DEGIL, dosya yazilmadi")
    raise SystemExit(1)
kaynak_kanallar = m3u_parse(data)

# 2) Eski hedef varsa oku - eskiler silinmez, sirasi korunur
eski = []
eski_detay = []
eski_header = ["#EXTM3U", f"# {BASLIK}"]
if os.path.exists(HEDEF):
    with open(HEDEF, encoding="utf-8", errors="ignore") as f:
        eski_header, eski_detay = eski_parse(f.read())
    eski = [(a, u) for a, u, g, h in eski_detay]
    # Ana listenin kendi basligi/EPG'si varsa onu koru, yoksa bizim basligi kullan
    if not eski_header:
        eski_header = ["#EXTM3U", f"# {BASLIK}"]
    print(f"ESKI DOSYA: {len(eski)} kanal bulundu, silinmeyecek, grup/EPG/logo korunacak")
else:
    print("ESKI DOSYA YOK: ilk kurulum, hepsi yeni sayilir")

eski_url = {u for _, u in eski}
eski_ad = {a for a, _ in eski}

# 3) YENI GELENLER: kaynakta var, eskide yok (URL + AD ikisi de yoksa yeni)
yeni = [(a, u) for a, u in kaynak_kanallar if u not in eski_url and a not in eski_ad]
# Ayni URL tekrar ederse tekle
gorulen, yeni_tek = set(), []
for a, u in yeni:
    if u not in gorulen:
        gorulen.add(u)
        yeni_tek.append((a, u))
yeni = yeni_tek
print(f"YENI GELEN: {len(yeni)} kanal")

# 4) KONTROL: sadece YENI gelenler kontrol edilir, eskiler tekrar kontrol edilmez
eklenecek, olu = [], []
if yeni:
    if KONTROL:
        print("KONTROL: sadece yeni gelenler kontrol ediliyor...")
        with ThreadPoolExecutor(max_workers=10) as ex:
            sonuclar = list(ex.map(calisiyor_mu, [u for _, u in yeni]))
        for (a, u), ok in zip(yeni, sonuclar):
            print(f"{'OK   YENI EKLENDI' if ok else 'OLU  EKLENMEDI'} {a}")
            (eklenecek if ok else olu).append((a, u))
        with open("calismayan.txt", "w", encoding="utf-8") as f:
            for a, u in olu:
                f.write(f"{a} | {u}\n")
    else:
        eklenecek = yeni
        print("KONTROL KAPALI: yeni gelenlerin hepsi eklendi")
else:
    print("YENI GELEN YOK: dosya aynen kalir, sadece baslik tazelenir")

# 5) BIRLESTIR: eskiler once, yeni gelenler sonra
# Gruplama yapilirken bu sira korunur, yani yeni gelen grubunun EN ALTINA duser
kanallar = eski + eklenecek

# 5) YAZMA: eskiler aynen (grup/EPG/logo korunur), yeniler grubunun altina
# Grup sirasi: once ana listede olan gruplar (ilk gorunus sirasi), sonra yeni gruplar
grup_sirasi = []
for _, _, g, _ in eski_detay:
    if g not in grup_sirasi:
        grup_sirasi.append(g)
yeni_by = {}
for ad, url in eklenecek:
    g = grup_bul(ad)
    yeni_by.setdefault(g, []).append((ad, url))
for g in [x for x, _ in GRUPLAR]:
    if g not in grup_sirasi and g in yeni_by:
        grup_sirasi.append(g)

out = []
out.extend(eski_header)
out.append("")
for g in grup_sirasi:
    # Once o grubun eski kanallari, ham EXTINF ile (sadece isim sonuna ⭕▶)
    for ad, url, gg, ham in eski_detay:
        if gg != g:
            continue
        # Ham satirdaki isim kismini ⭕▶ ile yenile, geri kalan (tvg-id/logo) aynen
        if "," in ham:
            bas, _isim = ham.rsplit(",", 1)
            out.append(f"{bas},{ad} ⭕▶")
        else:
            out.append(ham)
        out.append(url)
        out.append("")
    # Sonra o gruba yeni gelenler
    for ad, url in yeni_by.get(g, []):
        out.append(f'#EXTINF:-1 tvg-id="{tvg_id(ad)}" group-title="{g}",{ad} ⭕▶')
        out.append(url)
        out.append("")

with open(HEDEF, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print(f"TOPLAM: {len(eski) + len(eklenecek)} kanal -> {HEDEF} (eski {len(eski)} + yeni eklenen {len(eklenecek)} + atilan {len(olu)})")
for g in grup_sirasi:
    eski_say = sum(1 for _, _, gg, _ in eski_detay if gg == g)
    print(g, f"eski {eski_say} + yeni {len(yeni_by.get(g, []))}")
