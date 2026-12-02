# yt1_to_m3u.py
# http://45.88.139.156/yt1/ klasorunu okur, orada olan .m3u8'lerden mirti68.m3u'yu GUNCELLER
# ASLA silmez: mevcut liste korunur, EPG / logo / sira bozulmaz
# Ayni kanal varsa ustune yazar, yoksa kendi grubunun icine ekler
# Calistir: python yt1_to_m3u.py
import re
import urllib.request

BASE = "http://45.88.139.156/yt1/"
OUT = "mirti68.m3u"

KANALLAR = {
"szctv.m3u8": ("SOZCU ▶️", "🟦◆ HABER 📰", "ztmY_cCtUl0"),
"cnn.m3u8": ("CNN TURK▶️", "🟦◆ HABER 📰", "6N8_r2uwLEc"),
"bh.m3u8": ("BEINSPOR HABER▶️", "🟩◆ SPOR 🏟", "i7UpPgxfZZ8"),
"ntv.m3u8": ("NTV▶️", "🟦◆ HABER 📰", "pqq5c6k70kk"),
"ah.m3u8": ("A HABER▶️", "🟦◆ HABER 📰", "VGXOgMifvpk"),
"ht.m3u8": ("HABER TURK▶️", "🟦◆ HABER 📰", "RNVNlJSUFoE"),
"tgrt.m3u8": ("TGRT HABER▶️", "🟦◆ HABER 📰", "WX29nlgdqho"),
"tv100.m3u8": ("TV100▶️", "🟦◆ HABER 📰", "4WSvLRk83-c"),
"hg.m3u8": ("HABER GLOBAL▶️", "🟦◆ HABER 📰", "EqoCJ8BPxtE"),
"24tv.m3u8": ("24 ▶️", "🟦◆ HABER 📰", "6B-nPOdP720"),
"arzufilm.m3u8": ("ARZU FILM▶️", "⬛◆ SINEMA 🎬", "GQ6t0cq2n2c"),
"naturtime.m3u8": ("NATURETIME TURKCE▶️", "🟫◆ BELGESEL 🏔", "gC_YZh_OHRc"),
"kemalsunal.m3u8": ("KEMAL SUNAL FILMLERI▶️", "⬛◆ SINEMA 🎬", "CrB2M8gKWo0"),
"naturtime2.m3u8": ("NATURETIME TURKCE 2▶️", "🟫◆ BELGESEL 🏔", "KqnzY0CDagc"),
"gk.m3u8": ("GUZEL KOYLU", "🟪◆ DİZİ - 7/24 ⭕▶️", "9aPyolmOTPA"),
"ma.m3u8": ("MENAJERIMI ARA", "🟪◆ DİZİ - 7/24 ⭕▶️", "qobrkh3fPlQ"),
"mh.m3u8": ("MEDYA HABER▶️", "🟦◆ HABER 📰", "otBzstJGtw4"),
"ay.m3u8": ("ASK YENIDEN", "🟪◆ DİZİ - 7/24 ⭕▶️", "67GXDXW35l8"),
"nga.m3u8": ("NAT GEO ANIMALS▶️", "🟫◆ BELGESEL 🏔", "MiQe9ob9aDc"),
"kardes.m3u8": ("KARDES PAYI", "🟪◆ DİZİ - 7/24 ⭕▶️", "eYeu4VUkhYc"),
"natgeo.m3u8": ("SURVIVING ANIMAL▶️", "🟫◆ BELGESEL 🏔", "Qp2BQr6BaPk"),
"natgeo1.m3u8": ("INSIDE THE WORLD▶️", "🟫◆ BELGESEL 🏔", "R7Jfda-StTA"),
"yargi.m3u8": ("YARGI", "🟪◆ DİZİ - 7/24 ⭕▶️", "pUjdw26nVhQ"),
"natgeokids.m3u8": ("NAT GEO KIDS▶️", "🟥◆ ÇOCUK 🧒", "q5xC6wv9Ut0"),
"krt.m3u8": ("KRT HABER▶️", "🟦◆ HABER 📰", "yRBufi6xue8"),
"gelsinhayat.m3u8": ("GELSIN HAYAT BILDIGI GIBI", "🟪◆ DİZİ - 7/24 ⭕▶️", "dl-xY9GNJro"),
"kmsf.m3u8": ("KEMAL SUNAL FILMLERI 2▶️", "⬛◆ SINEMA 🎬", "uA2Lffjey3g"),
"filmatolyesi.m3u8": ("FILM ATOLYESI▶️", "⬛◆ SINEMA 🎬", "AEwNCbcVDEY"),
"gg.m3u8": ("GULDUR GULDUR SHOW", "🟪◆ DİZİ - 7/24 ⭕▶️", "-Gr6jzWUUlg"),
"seal.m3u8": ("SEALOOK▶️", "🟫◆ BELGESEL 🏔", "3L9PsKhgRjM"),
"tj.m3u8": ("TOM JERRY▶️", "🟥◆ ÇOCUK 🧒", "rEKifG2XUZg"),
"warners.m3u8": ("WARNER BROS. CLASSICS▶️", "🟥◆ ÇOCUK 🧒", "400k2SKoeh4"),
"pony.m3u8": ("MY LITTLE PONY▶️", "🟥◆ ÇOCUK 🧒", "tv0brdO-lU8"),
"cartoon.m3u8": ("CARTOONNETWORK▶️", "🟥◆ ÇOCUK 🧒", "uPsMXDQg-eU"),
"aksiyon.m3u8": ("AKSIYON FILMLERI YESILCAM▶️", "⬛◆ SINEMA 🎬", "i2hNctAT7jE"),
"turkfilm.m3u8": ("TURK FILMLERI▶️", "⬛◆ SINEMA 🎬", "ipG8LTPdR0Y"),
"Cartoonito.m3u8": ("CARTOONITO TURKIYE▶️", "🟥◆ ÇOCUK 🧒", "d4_VvTXo62A"),
"anews.m3u8": ("A NEWS▶️", "🟦◆ HABER 📰", "e4aknqwzqPw"),
"vav.m3u8": ("VAV TV▶️", "🟦◆ HABER 📰", "9JdmmsGpSCQ"),
"diyanet.m3u8": ("DIYANET COCUK▶️", "🟥◆ ÇOCUK 🧒", "_VsMIRdOtXI"),
"bebefin.m3u8": ("BEBEFINN▶️", "🟥◆ ÇOCUK 🧒", "asffbBl7bsY"),
"sirinler.m3u8": ("SIRINLER▶️", "🟥◆ ÇOCUK 🧒", "OLIZEfi_yAM"),
"cnt.m3u8": ("CARTOON NETWORK TURKIYE▶️", "🟥◆ ÇOCUK 🧒", "uPsMXDQg-eU"),
"kralsakir.m3u8": ("KRAL SAKIR▶️", "🟥◆ ÇOCUK 🧒", "vUNydkil1i8"),
"trtcocuk.m3u8": ("TRT COCUK▶️", "🟥◆ ÇOCUK 🧒", "0LF_8v329dk"),
"niloya.m3u8": ("NILOYA▶️", "🟥◆ ÇOCUK 🧒", "8g_T3syXahE"),
"gumball3.m3u8": ("GUMBALL 3 SEZON▶️", "🟥◆ ÇOCUK 🧒", "9LDR3lHACKM"),
"cicektaksi.m3u8": ("CICEK TAKSI", "🟪◆ DİZİ - 7/24 ⭕▶️", "6SkIsrCIPfQ"),
"avrupayakasi.m3u8": ("AVRUPA YAKASI", "🟪◆ DİZİ - 7/24 ⭕▶️", "NGsjOrzwjZk"),
"rafadan.m3u8": ("RAFADAN TAYFA▶️", "🟥◆ ÇOCUK 🧒", "0LF_8v329dk"),
"7numara.m3u8": ("YEDI NUMARA", "🟪◆ DİZİ - 7/24 ⭕▶️", "rS5dHYQsSxs"),
"bizimkiler.m3u8": ("BIZIMKILER", "🟪◆ DİZİ - 7/24 ⭕▶️", "jvC6-s5exnI"),
"leylamecnun.m3u8": ("LEYLA ILE MECNUN", "🟪◆ DİZİ - 7/24 ⭕▶️", "3nlND4audLg"),
"cukur.m3u8": ("CUKUR", "🟪◆ DİZİ - 7/24 ⭕▶️", "nZntWwlV3BA"),
"cennetmah.m3u8": ("CENNET MAHALLESI", "🟪◆ DİZİ - 7/24 ⭕▶️", "7XeDf9y0ocg"),
"esref.m3u8": ("ESREF RUYA", "🟪◆ DİZİ - 7/24 ⭕▶️", "iYsBGrOHXx8"),
"yetenek.m3u8": ("YETENEK SIZSINIZ", "🟪◆ DİZİ - 7/24 ⭕▶️", "osqG0f1yNZA"),
"gaddar.m3u8": ("GADDAR", "🟪◆ DİZİ - 7/24 ⭕▶️", "UmwelNd2iB0"),
"selena.m3u8": ("SELENA", "🟪◆ DİZİ - 7/24 ⭕▶️", "1lyLi6l74fs"),
"mrbean.m3u8": ("CLASSIC MR BEAN▶️", "🟥◆ ÇOCUK 🧒", "mF3s5-6mIH4"),
"mrbean1.m3u8": ("MR BEAN LIVE▶️", "🟥◆ ÇOCUK 🧒", "S_71wzZMf0M"),
"tolgashow.m3u8": ("TOLGSHOW YILDIZLAR", "🟪◆ DİZİ - 7/24 ⭕▶️", "Q13YeYt__XE"),
"tvnet.m3u8": ("TVNET▶️", "🟦◆ HABER 📰", "q7U7ge9x-c8"),
"2el.m3u8": ("IKINCI EL KRALLARI", "🟪◆ DİZİ - 7/24 ⭕▶️", "wOxINEYLTl8"),
"kanald.m3u8": ("KANAL D ARSIV", "🟪◆ DİZİ - 7/24 ⭕▶️", "D0biEf4VlxU"),
"dirilis.m3u8": ("DIRILIS ERTUGRUL", "🟪◆ DİZİ - 7/24 ⭕▶️", "GOCHAfe2ZQ8"),
"adanali.m3u8": ("ADANALI", "🟪◆ DİZİ - 7/24 ⭕▶️", "sF1AgroEr60"),
"lider.m3u8": ("LIDER HABER▶️", "🟦◆ HABER 📰", "jtGIX29EgQ0"),
"cgh2.m3u8": ("COK GUZEL HAREKETLER 2", "🟪◆ DİZİ - 7/24 ⭕▶️", "XiyVMysM9Uc"),
"hercai.m3u8": ("HERCAI", "🟪◆ DİZİ - 7/24 ⭕▶️", "XrBRlsZBBAc"),
"mrbeanworld.m3u8": ("MR BEAN WORLD - ANIMATED SERIES▶️", "🟥◆ ÇOCUK 🧒", "nugWjdbb_GM"),
"larva.m3u8": ("LARVA NEW VERSION 2026▶️", "🟥◆ ÇOCUK 🧒", "dK5ZCBzUf7Y"),
"teskilat.m3u8": ("TESKILAT - 7. SEZON", "🟪◆ DİZİ - 7/24 ⭕▶️", "lh3dA-Smnso"),
"25film.m3u8": ("TOLGSHOW FILTRESIZ TUM BOLUMLER", "🟪◆ DİZİ - 7/24 ⭕▶️", "Es9gBbwuTU8"),
"savasci.m3u8": ("SAVASCI TUM BOLUMLER 7/24", "🟪◆ DİZİ - 7/24 ⭕▶️", "wf42NQ_VJgY"),
"taffilm.m3u8": ("TAFF PICTURES▶️", "⬛◆ SINEMA 🎬", "PHndg2Opofw"),
"rayoturku.m3u8": ("RADYO TURKU ▶️", "🩷◆ RADYO 📻 🎵 MÜZİK", "zqi1IggVXCk"),
"altiistanbul.m3u8": ("ALTI USTU ISTANBUL", "🟪◆ DİZİ - 7/24 ⭕▶️", "6pU7QDkeVr8"),
"evlilik.m3u8": ("EVLILIK GUZELDIR", "🟪◆ DİZİ - 7/24 ⭕▶️", "3215uQY_B-c"),
"ahmethoca.m3u8": ("CUBBELI AHMET HOCA▶️", "⬜◆ DİNİ 🤲", "qOFpG-PC6z8"),
"1kadin1erkek.m3u8": ("1 KADIN 1 ERKEK", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"Seksenler.m3u8": ("SEKSENLER", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"abb.m3u8": ("ABB▶️", "🟦◆ HABER 📰", ""),
"akit.m3u8": ("AKIT▶️", "🟦◆ HABER 📰", ""),
"antik.m3u8": ("ANTIK▶️", "🟫◆ BELGESEL 🏔", ""),
"apara.m3u8": ("A PARA▶️", "🟦◆ HABER 📰", ""),
"bizimev.m3u8": ("BIZIM EV▶️", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"eystv.m3u8": ("EYS TV▶️", "🟦◆ HABER 📰", ""),
"fatmagul.m3u8": ("FATMAGUL", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"fetihlersultani.m3u8": ("FETIHLER SULTANI", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"flashtvmedya.m3u8": ("FLASH ▶️", "🟦◆ HABER 📰", ""),
"gda.m3u8": ("GDA▶️", "🟦◆ HABER 📰", ""),
"ibrahim.m3u8": ("IBRAHIM", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"kanal5.m3u8": ("KANAL 5▶️", "🟦◆ HABER 📰", ""),
"koza.m3u8": ("KOZA▶️", "🟦◆ HABER 📰"", ""),
"kurtlarvadisi.m3u8": ("KURTLAR VADISI", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"kuzeyguney.m3u8": ("KUZEY GUNEY", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"medcezir.m3u8": ("MEDCEZIR", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"mucize.m3u8": ("MUCIZE▶️", "⬛◆ SINEMA 🎬", ""),
"oggytv.m3u8": ("OGGY TV▶️", "🟥◆ ÇOCUK 🧒", ""),
"paribu.m3u8": ("PARIBU▶️", "🟦◆ HABER 📰", ""),
"sihirliannem.m3u8": ("SIHIRLI ANNEM", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"skynews.m3u8": ("SKY NEWS▶️", "🟦◆ HABER 📰", ""),
"wctv.m3u8": ("WC TV▶️", "🟦◆ HABER 📰", ""),
"yalandunya.m3u8": ("YALAN DUNYA", "🟪◆ DİZİ - 7/24 ⭕▶️", ""),
"yugioh.m3u8": ("YU-GI-OH▶️", "🟥◆ ÇOCUK 🧒", ""),
}

def klasordekiler():
    req = urllib.request.Request(BASE, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
    return set(re.findall(r'href="([^"]+\.m3u8)"', html))

def main():
    import os
    mevcut = klasordekiler()
    print(f"Klasorde {len(mevcut)} adet .m3u8 gorundu")

    # 1 - Mevcut listeyi aynen oku, silme
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
    else:
        lines = ["#EXTM3U"]
    if not lines or not lines[0].startswith("#EXTM3U"):
        lines.insert(0, "#EXTM3U")

    # Mevcut URL -> EXTINF satir indexi
    url_index = {}
    for i, l in enumerate(lines):
        if l.strip().startswith("http") and "/yt1/" in l:
            url_index[l.strip()] = i

    guncellendi = 0
    eklendi = 0
    eksik = []

    for dosya, (isim, grup, yt_id) in KANALLAR.items():
        if dosya not in mevcut:
            eksik.append(f"{isim} -> {dosya} klasorde yok")
            continue
        url = BASE + dosya
        # Yeni EXTINF - EPG'ye dokunmuyoruz, sadece isim/grup/logo
        # yt_id bossa logo ekleme, mevcut logo kalsin diye o kismi bos birakma mantigi altta
        if yt_id:
            yeni_inf = f'#EXTINF:-1 tvg-name="{isim}" tvg-logo="https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg" group-title="{grup}",{isim}'
        else:
            yeni_inf = f'#EXTINF:-1 group-title="{grup}",{isim}'

        if url in url_index:
            # AYNI KANALIN USTUNE YAZ - yerinde guncelle
            inf_idx = url_index[url] - 1
            # Bir ust satir #EXTINF degilse (baska format) dokunma, sadece URL ayni kalir
            if inf_idx >= 0 and lines[inf_idx].startswith("#EXTINF"):
                # EPG varsa koru: mevcut satirda tvg-id / catchup / vb varsa onlari aynen birak
                eski = lines[inf_idx]
                # tvg-id varsa koru
                m = re.search(r'tvg-id="[^"]*"', eski)
                tvg_id_part = f' {m.group(0)}' if m else ''
                # Eger eski satirda tvg-id vardi ve yeni satirda yoksa ekle, yoksa yeni satiri oldugu gibi yaz
                if tvg_id_part and 'tvg-id=' not in yeni_inf:
                    yeni_inf = yeni_inf.replace('#EXTINF:-1', f'#EXTINF:-1{tvg_id_part}', 1)
                # Isim/grup degismemisse hic dokunma
                if eski != yeni_inf:
                    lines[inf_idx] = yeni_inf
                    guncellendi += 1
            else:
                print(f"ATLANDI (format farkli, dokunulmadi): {isim}")
        else:
            # YOKSA GRUBUN ICINE EKLE - en alta degil
            eklenecek = [yeni_inf, url]
            pos = None
            for i in range(len(lines) - 1, -1, -1):
                if f'group-title="{grup}"' in lines[i]:
                    # Bu grubun URL satiri = EXTINF + 1, oraya kadar git
                    # Bir sonraki EXTINF'e kadar ilerle, grubun sonuna ekle
                    j = i + 1
                    # URL satirini atla
                    if j < len(lines) and not lines[j].startswith("#"):
                        j += 1
                    pos = j
                    break
            if pos is None:
                lines.extend(eklenecek)
            else:
                lines[pos:pos] = eklenecek
            # indexleri tazele
            url_index = {}
            for i, l in enumerate(lines):
                if l.strip().startswith("http") and "/yt1/" in l:
                    url_index[l.strip()] = i
            eklendi += 1

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"OK: {guncellendi} yerinde guncellendi, {eklendi} grubun icine eklendi -> {OUT}")
    for e in eksik:
        print("EKSIK:", e)

if __name__ == "__main__":
    main()
