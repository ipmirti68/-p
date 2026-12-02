# yt1_to_m3u.py
# http://45.88.139.156/yt1/ klasorunu okur, orada olan .m3u8'lerden yt1.m3u uretir
# Calistir: python yt1_to_m3u.py
import re
import urllib.request

BASE = "http://45.88.139.156/yt1/"
OUT = "yt1.m3u"

# dosya -> (isim, grup, youtube_id)
KANALLAR = {
    "szctv.m3u8": ("sozcu tv", "HABER", "ztmY_cCtUl0"),
    "cnn.m3u8": ("cnn turk", "HABER", "6N8_r2uwLEc"),
    "bh.m3u8": ("BeinSpor Haber", "HABER", "i7UpPgxfZZ8"),
    "ntv.m3u8": ("NTV", "HABER", "pqq5c6k70kk"),
    "ah.m3u8": ("A HABER", "HABER", "VGXOgMifvpk"),
    "ht.m3u8": ("Haber Turk", "HABER", "RNVNlJSUFoE"),
    "tgrt.m3u8": ("TGRT HABER", "HABER", "WX29nlgdqho"),
    "tv100.m3u8": ("TV100", "HABER", "4WSvLRk83-c"),
    "hg.m3u8": ("Haber Global", "HABER", "EqoCJ8BPxtE"),
    "24tv.m3u8": ("24 TV", "HABER", "6B-nPOdP720"),
    "arzufilm.m3u8": ("Arzu Film", "FILM", "GQ6t0cq2n2c"),
    "naturtime.m3u8": ("NatureTime Turkce", "BELGESEL", "gC_YZh_OHRc"),
    "kemalsunal.m3u8": ("Kemal Sunal Filmleri", "FILM", "CrB2M8gKWo0"),
    "naturtime2.m3u8": ("NatureTime Turkce 2", "BELGESEL", "KqnzY0CDagc"),
    "gk.m3u8": ("Guzel Koylu", "DIZI", "9aPyolmOTPA"),
    "ma.m3u8": ("Menajerimi Ara", "DIZI", "qobrkh3fPlQ"),
    "mh.m3u8": ("MEDYA HABER", "HABER", "otBzstJGtw4"),
    "ay.m3u8": ("Ask Yeniden", "DIZI", "67GXDXW35l8"),
    "nga.m3u8": ("Nat Geo Animals", "BELGESEL", "MiQe9ob9aDc"),
    "kardes.m3u8": ("Kardes Payi", "DIZI", "eYeu4VUkhYc"),
    "natgeo.m3u8": ("Surviving Animal", "BELGESEL", "Qp2BQr6BaPk"),
    "natgeo1.m3u8": ("Inside the World", "BELGESEL", "R7Jfda-StTA"),
    "yargi.m3u8": ("Yargi", "DIZI", "pUjdw26nVhQ"),
    "natgeokids.m3u8": ("Nat Geo Kids", "COCUK", "q5xC6wv9Ut0"),
    "krt.m3u8": ("KRT Haber", "HABER", "yRBufi6xue8"),
    "gelsinhayat.m3u8": ("Gelsin Hayat Bildigi Gibi", "DIZI", "dl-xY9GNJro"),
    "kmsf.m3u8": ("Kemal Sunal Filmleri 2", "FILM", "uA2Lffjey3g"),
    "filmatolyesi.m3u8": ("Film Atolyesi", "FILM", "AEwNCbcVDEY"),
    "gg.m3u8": ("Guldur Guldur Show", "DIZI", "-Gr6jzWUUlg"),
    "seal.m3u8": ("SEALOOK", "BELGESEL", "3L9PsKhgRjM"),
    "tj.m3u8": ("Tom Jerry", "COCUK", "rEKifG2XUZg"),
    "warners.m3u8": ("Warner Bros. Classics", "COCUK", "400k2SKoeh4"),
    "pony.m3u8": ("My Little Pony", "COCUK", "tv0brdO-lU8"),
    "cartoon.m3u8": ("CartoonNetwork", "COCUK", "uPsMXDQg-eU"),
    "aksiyon.m3u8": ("Aksiyon Filmleri Yesilcam", "FILM", "i2hNctAT7jE"),
    "turkfilm.m3u8": ("Turk Filmleri", "FILM", "ipG8LTPdR0Y"),
    "Cartoonito.m3u8": ("Cartoonito Turkiye", "COCUK", "d4_VvTXo62A"),
    "anews.m3u8": ("A News", "HABER", "e4aknqwzqPw"),
    "vav.m3u8": ("VAV TV", "HABER", "9JdmmsGpSCQ"),
    "diyanet.m3u8": ("Diyanet Cocuk", "COCUK", "_VsMIRdOtXI"),
    "bebefin.m3u8": ("Bebefinn", "COCUK", "asffbBl7bsY"),
    "sirinler.m3u8": ("Sirinler", "COCUK", "OLIZEfi_yAM"),
    "cnt.m3u8": ("Cartoon Network Turkiye", "COCUK", "uPsMXDQg-eU"),
    "kralsakir.m3u8": ("Kral Sakir", "COCUK", "vUNydkil1i8"),
    "trtcocuk.m3u8": ("TRT COCUK", "COCUK", "0LF_8v329dk"),
    "niloya.m3u8": ("Niloya", "COCUK", "8g_T3syXahE"),
    "gumball3.m3u8": ("GUMBALL 3 SEZON", "COCUK", "9LDR3lHACKM"),
    "cicektaksi.m3u8": ("Cicek Taksi", "DIZI", "6SkIsrCIPfQ"),
    "avrupayakasi.m3u8": ("Avrupa Yakasi", "DIZI", "NGsjOrzwjZk"),
    "rafadan.m3u8": ("Rafadan Tayfa", "COCUK", "0LF_8v329dk"),
    "7numara.m3u8": ("Yedi Numara", "DIZI", "rS5dHYQsSxs"),
    "bizimkiler.m3u8": ("Bizimkiler", "DIZI", "jvC6-s5exnI"),
    "leylamecnun.m3u8": ("Leyla ile Mecnun", "DIZI", "3nlND4audLg"),
    "cukur.m3u8": ("Cukur", "DIZI", "nZntWwlV3BA"),
    "cennetmah.m3u8": ("Cennet Mahallesi", "DIZI", "7XeDf9y0ocg"),
    "esref.m3u8": ("Esref Ruya", "DIZI", "iYsBGrOHXx8"),
    "yetenek.m3u8": ("Yetenek Sizsiniz", "DIZI", "osqG0f1yNZA"),
    "gaddar.m3u8": ("Gaddar", "DIZI", "UmwelNd2iB0"),
    "selena.m3u8": ("Selena", "DIZI", "1lyLi6l74fs"),
    "mrbean.m3u8": ("Classic Mr Bean", "COCUK", "mF3s5-6mIH4"),
    "mrbean1.m3u8": ("Mr Bean LIVE", "COCUK", "S_71wzZMf0M"),
    "tolgashow.m3u8": ("Tolgshow Yildizlar", "DIZI", "Q13YeYt__XE"),
    "tvnet.m3u8": ("TVNET", "HABER", "q7U7ge9x-c8"),
    "2el.m3u8": ("Ikinci El Krallari", "DIZI", "wOxINEYLTl8"),
    "kanald.m3u8": ("Kanal D Arsiv", "DIZI", "D0biEf4VlxU"),
    "dirilis.m3u8": ("Dirilis Ertugrul", "DIZI", "GOCHAfe2ZQ8"),
    "adanali.m3u8": ("Adanali", "DIZI", "sF1AgroEr60"),
    "lider.m3u8": ("Lider Haber", "HABER", "jtGIX29EgQ0"),
    "cgh2.m3u8": ("Cok Guzel Hareketler 2", "DIZI", "XiyVMysM9Uc"),
    "hercai.m3u8": ("Hercai", "DIZI", "XrBRlsZBBAc"),
    "mrbeanworld.m3u8": ("Mr Bean World - Animated Series", "COCUK", "nugWjdbb_GM"),
    "larva.m3u8": ("Larva New Version 2026", "COCUK", "dK5ZCBzUf7Y"),
    "teskilat.m3u8": ("Teskilat - 7. Sezon", "DIZI", "lh3dA-Smnso"),
    "25film.m3u8": ("TOLGSHOW Filtresiz Tum Bolumler", "DIZI", "Es9gBbwuTU8"),
    "savasci.m3u8": ("Savasci Tum Bolumler 7/24", "DIZI", "wf42NQ_VJgY"),
    "taffilm.m3u8": ("TAFF Pictures", "FILM", "PHndg2Opofw"),
    "rayoturku.m3u8": ("Radyo Turku Canli Dinle", "RADYO", "zqi1IggVXCk"),
    "altiistanbul.m3u8": ("Alti Ustu Istanbul", "DIZI", "6pU7QDkeVr8"),
    "evlilik.m3u8": ("Evlilik Guzeldir", "DIZI", "3215uQY_B-c"),
    "ahmethoca.m3u8": ("7/24 Cubbeli Ahmet Hoca", "DIZI", "qOFpG-PC6z8"),
}

def klasordekiler():
    req = urllib.request.Request(BASE, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
    # Index of /yt1 sayfasindaki href="xxx.m3u8" leri al
    return set(re.findall(r'href="([^"]+\.m3u8)"', html))

def main():
    mevcut = klasordekiler()
    print(f"Klasorde {len(mevcut)} adet .m3u8 gorundu")
    satirlar = ["#EXTM3U"]
    eklenen = 0
    eksik = []
    for dosya, (isim, grup, yt_id) in KANALLAR.items():
        if dosya not in mevcut:
            eksik.append(f"{isim} -> {dosya} klasorde yok")
            continue
        logo = f"https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg"
        satirlar.append(f'#EXTINF:-1 tvg-name="{isim}" tvg-logo="{logo}" group-title="{grup}",{isim}')
        satirlar.append(BASE + dosya)
        eklenen += 1
    open(OUT, "w", encoding="utf-8").write("\n".join(satirlar) + "\n")
    print(f"OK: {eklenen} kanal -> {OUT}")
    for e in eksik:
        print("EKSIK:", e)

if __name__ == "__main__":
    main()
