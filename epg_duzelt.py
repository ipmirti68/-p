# epg_duzelt.py - MIRTI68 EPG düzeltme
import re

GIRIS = "mirti68.m3u"
CIKIS = "mirti68.m3u"

with open(GIRIS, encoding="utf-8", errors="ignore") as f:
    satirlar = f.read().splitlines()

# 1) Tüm eski #EXTM3U satırlarını at, tek doğru başlık yaz
EPG_URLS = [
    "https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml",
    "https://epgshare01.online/epgshare01/epg_ripper_TR1.xml",
    "https://epgshare01.online/epgshare01/epg_ripper_TR3.xml",
]
baslik = "#EXTM3U " + " ".join(f'x-tvg-url="{u}"' for u in EPG_URLS)

# 2) EPG'de en çok kullanılan tvg-id formatına çevir
DUZELT = {
    "trt 1.tr": "trt1.tr",
    "ATV.tr@SD": "atv.tr",
    "Show TV": "showtv.tr",
    "kanal d HD.tr": "kanald.tr",
    "Star tv": "startv.tr",
    "kanal 7.tr": "kanal7.tr",
    "Fox.tr": "now.tr",
    "beyaz tv.tr": "beyaztv.tr",
    "360.tr": "tv360.tr",
    "TV 8,5.tr": "tv8bucuk.tr",
    "tv4.tr": "tv4.tr",
    "TV2.tr": "teve2.tr",
    "dmax.tr": "dmax.tr",
    "tlc.tr": "tlc.tr",
    "SÖZCÜ TV": "szctv.tr",
}

yeni = [baslik]
for s in satirlar:
    if s.startswith("#EXTM3U"):
        continue
    if s.startswith("#EXTINF"):
        for eski, yenis in DUZELT.items():
            s = s.replace(f'tvg-id="{eski}"', f'tvg-id="{yenis}"')
        # tvg-id yoksa tvg-name'den üret, EPG eşleşmesi için boş bırakma
        if 'tvg-id=' not in s:
            m = re.search(r'tvg-name="([^"]+)"', s)
            if m:
                tid = m.group(1).lower().replace(" ", "").replace(".", "")
                s = s.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-id="{tid}"', 1)
    yeni.append(s)

with open("mirti68.yedek.m3u", "w", encoding="utf-8") as f:
    f.write("\n".join(satirlar))
with open(CIKIS, "w", encoding="utf-8") as f:
    f.write("\n".join(yeni))

print(f"Bitti. {len(yeni)} satir yazildi, yedek: mirti68.yedek.m3u")
