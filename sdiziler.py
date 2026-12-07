import re
import os
import sys
import requests

YAML_DOSYA = "sdiziler.yaml"
HEDEF_DOSYA = "mirti68.m3u"

GENEL_ADLAR = {"TABII", "TAB", "DIZI", "DIZILER", "TABII DIZILERI", "TABII DIZI", "SERIES"}

def norm(s):
    if not s:
        return ""
    s = s.upper()
    s = s.replace("İ", "I").replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U").replace("Ö", "O").replace("Ç", "C")
    s = re.sub(r"[^A-Z0-9]", "", s)
    return s

def deger_al(satir):
    # group: "xxx"  -> xxx
    # group: ''      -> ""
    # group:         -> ""
    satir = satir.strip()
    if ":" not in satir:
        return ""
    v = satir.split(":", 1)[1].strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1]
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1]
    return v.strip('"').strip("'")

def yaml_oku(yol):
    # Girintiye bakmadan okur: - name: ile başlayan her blok bir kaynak
    kaynaklar = []
    cur = None
    with open(yol, encoding="utf-8") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#"):
                continue
            if satir.startswith("kaynaklar:"):
                continue
            # Yeni kaynak: - name: "XXX"  veya  - name: XXX
            if re.match(r"-\s*name\s*:", satir):
                if cur:
                    kaynaklar.append(cur)
                cur = {"name": "", "group": "", "logo": "", "url": "", "aranacak": ""}
                cur["name"] = deger_al(satir.replace("-", "", 1).strip())
                continue
            if cur is None:
                continue
            for key in ("group", "logo", "url", "aranacak"):
                if re.match(rf"{key}\s*:", satir):
                    cur[key] = deger_al(satir)
                    break
    if cur:
        kaynaklar.append(cur)
    return kaynaklar

def bolum_kodu_bul(isim):
    # S01E01 / S01 E01 / 1x01
    # + TURKCE: "ILK BOLUM" -> S01E01, "2. BOLUM" -> S01E02, "BOLUM 2" -> S01E02,
    #           "1. SEZON 2. BOLUM" -> S01E02, "EP 12" -> S01E12
    # S00E07, S392E08 gibi sahte kodlar atilir: sezon 1-30, bolum 1-300
    t = (isim or "").upper()
    t = t.replace("İ", "I").replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U").replace("Ö", "O").replace("Ç", "C")
    m = re.search(r"S\s*(\d+)\s*E\s*(\d+)", t)
    if m:
        sezon, bolum = int(m.group(1)), int(m.group(2))
        if 1 <= sezon <= 30 and 1 <= bolum <= 300:
            return f"S{sezon:02d}E{bolum:02d}"
        return ""
    m = re.search(r"(\d+)\s*X\s*(\d+)", t)
    if m:
        sezon, bolum = int(m.group(1)), int(m.group(2))
        if 1 <= sezon <= 30 and 1 <= bolum <= 300:
            return f"S{sezon:02d}E{bolum:02d}"
        return ""
    # "1. SEZON 2. BOLUM" / "SEZON 1 BOLUM 2" / "S1 BOLUM 2"
    m = re.search(r"(?:SEZON|S)\s*(\d+)\D{0,10}?BOLUM\s*(\d+)", t)
    if m:
        sezon, bolum = int(m.group(1)), int(m.group(2))
        if 1 <= sezon <= 30 and 1 <= bolum <= 300:
            return f"S{sezon:02d}E{bolum:02d}"
    # "ILK BOLUM" = 1. bolum
    if re.search(r"\bILK\s+BOLUM\b", t):
        return "S01E01"
    # "2. BOLUM" / "2 BOLUM" / "BOLUM 2" / "BOLUM: 2"
    m = re.search(r"\bBOLUM\s*[:\-]?\s*(\d+)\b", t)
    if m:
        bolum = int(m.group(1))
        if 1 <= bolum <= 300:
            return f"S01E{bolum:02d}"
    m = re.search(r"\b(\d{1,3})\s*\.\s*BOLUM\b", t)
    if m:
        bolum = int(m.group(1))
        if 1 <= bolum <= 300:
            return f"S01E{bolum:02d}"
    # "EP 12" / "EPISODE 12"
    m = re.search(r"\bEP(?:ISODE)?\s*(\d+)", t)
    if m:
        bolum = int(m.group(1))
        if 1 <= bolum <= 300:
            return f"S01E{bolum:02d}"
    return ""

def dizi_adi_bul(isim, yaml_name="", kaynak_grup="", stream_url=""):
    # Sira: 1) basliktaki on ek  2) kaynak group-title (genel degilse)  3) URL klasoru  4) YAML name (genel degilse)
    # "TABII DIZILERI S01E01" gibi genel adlar artik dizi adi sayilmiyor.
    a = isimden_dizi_adi(isim)
    if a:
        return a
    if kaynak_grup:
        g = re.sub(r"(?i)^(TABII|DIZI|SERIES)\s*[-|:]+\s*", "", kaynak_grup.strip()).strip()
        if g and norm(g) not in GENEL_ADLAR and len(g) >= 2:
            return g.upper()
    a = urldeki_dizi_adi(stream_url)
    if a:
        return a
    if yaml_name and norm(yaml_name) not in GENEL_ADLAR:
        return yaml_name.strip().upper()
    return ""


def m3u_parse(icerik):
    # Artik kaynak group-title'i da doner: (extinf, url, isim, kaynak_grup)
    # Cunku TABII kaynaginda dizi adi sadece group-title'da yaziyor olabilir.
    out = []
    extinf = None
    for satir in icerik.splitlines():
        satir = satir.strip()
        if satir.startswith("#EXTINF"):
            extinf = satir
        elif satir.startswith("http") and extinf:
            isim = extinf.split(",", 1)[1].strip() if "," in extinf else ""
            m_g = re.search(r'group-title="([^"]+)"', extinf)
            kaynak_grup = m_g.group(1) if m_g else ""
            out.append((extinf, satir, isim, kaynak_grup))
            extinf = None
    return out

def isimden_dizi_adi(isim):
    # "DOKTOR CHA S01E01" -> "DOKTOR CHA" | "S01E01" -> "" | "TABII DIZILERI S01E01" -> ""
    # "KINALI KAR 2. BOLUM" -> "KINALI KAR" | "KINALI KAR ILK BOLUM" -> "KINALI KAR"
    # Not: BOLUM kelimesi O/Ö, U/Ü icerebilir: BÖLÜM, BOLUM, BÖLÜM
    B = r"[B]O?[OÖ]L[UÜ]M"  # BOLUM / BÖLÜM / BÖLUM
    ad = isim or ""
    ad = re.split(r"\s*S\s*\d+\s*E\s*\d+|\s*\d+\s*x\s*\d+|\s*-\s*S\d+", ad, flags=re.I)[0]
    # Sondan at: "2. BOLUM", "BOLUM 2", "ILK BOLUM", "SEZON 1 BOLUM 2"
    ad = re.sub(r"(?i)\s*\d+\s*\.\s*" + B + r"\s*$", "", ad).strip()
    ad = re.sub(r"(?i)\s*" + B + r"\s*[:\-]?\s*\d+\s*$", "", ad).strip()
    ad = re.sub(r"(?i)\s*[Iİ]LK\s*" + B + r"\s*$", "", ad).strip()
    ad = re.sub(r"(?i)\s*SEZON\s*\d+\s*(" + B + r"\s*\d+)?\s*$", "", ad).strip()
    ad = re.sub(r"(?i)\s*\d+\s*\.\s*" + B + r"\s*$", "", ad).strip()
    ad = ad.strip(" -_.,")
    ad = re.sub(r"^TABII\s*[-|:]\s*", "", ad, flags=re.I).strip()
    if not ad or norm(ad) in GENEL_ADLAR:
        return ""
    return ad

def urldeki_dizi_adi(url):
    from urllib.parse import unquote, urlparse
    try:
        parcalar = [x for x in unquote(urlparse(url or "").path).split("/") if x]
    except Exception:
        return ""
    for parca in reversed(parcalar):
        ad = parca.strip()
        ad = re.sub(r"\.(mp4|mkv|m3u8|ts)$", "", ad, flags=re.I)
        if re.search(r"S\s*\d+\s*E\s*\d+", ad, re.I):
            continue
        if ad.lower() in ("series", "serie", "dizi", "video", "stream", "play"):
            continue
        if len(ad) >= 2:
            ad = ad.replace("-", " ").replace("_", " ").strip()
            if norm(ad) not in GENEL_ADLAR and len(ad) >= 2:
                return ad.upper()
    return ""

def hedef_grup_yap(grup, dizi):
    # Grupta dizi adi yoksa ekle: "TABII DIZILERI" + GASSAL -> "TABII DIZILERI - GASSAL"
    # Grupta zaten varsa aynen birak: "KINALI KAR" + KINALI KAR -> degismez
    # Sonundaki ⭕ / ⭕▶ suffixinin onune eklenir, sonda kalmaz.
    # Boylece her dizi kendi grubunu alir, (grup, kod) cakismasi biter.
    if not grup or not dizi:
        return grup
    if norm(dizi) in norm(grup):
        return grup
    d = dizi.strip().upper()
    # Suffix ayir: " ... ⭕" / " ... ⭕▶"
    for suf in ("⭕▶", "⭕"):
        if grup.rstrip().endswith(suf):
            govde = grup.rstrip()[: -len(suf)].rstrip()
            return f"{govde} - {d} {suf}"
    return f"{grup} - {d}"

def extinf_yap(kaynak_extinf, yeni_isim, hedef_grup, hedef_logo):
    m_logo = re.search(r'tvg-logo="([^"]*)"', kaynak_extinf)
    logo = m_logo.group(1) if m_logo and m_logo.group(1) else hedef_logo
    return f'#EXTINF:-1 tvg-name="{yeni_isim}" tvg-logo="{logo}" group-title="{hedef_grup}",{yeni_isim} ⭕▶'

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"[HATA] {YAML_DOSYA} yok!")
        print(f"Klasor: {os.getcwd()}")
        print("Dosyalar:", sorted(os.listdir(".")))
        sys.exit(1)

    kaynaklar = yaml_oku(YAML_DOSYA)
    print(f"[BILGI] YAML: {YAML_DOSYA} | Hedef: {HEDEF_DOSYA} | Kaynak: {len(kaynaklar)}")

    if not kaynaklar:
        print("[HATA] YAML bos okundu, icini kontrol et")
        sys.exit(1)

    if not os.path.exists(HEDEF_DOSYA):
        print(f"[HATA] {HEDEF_DOSYA} yok!")
        sys.exit(1)

    with open(HEDEF_DOSYA, encoding="utf-8", errors="ignore") as f:
        hedef_icerik = f.read()

    # DUZELTME 2: ESKI HATA BURADAYDI
    # Eski kod: mevcut_url = dosyadaki TUM URL'ler
    # Yani bolum BASKA grupta bile olsa "var" deyip geciyordu,
    # sen de kendi grubunda bakinca yok goruyordun.
    # YENI KURAL: Var saymak icin AYNI GRUPTA AYNI BOLUM olmasi lazim.
    # Mevcutlari (grup, bolum) ve (grup, url) olarak tut.
    # DUZELTME 4 - ASIL HATA BURADAYDI:
    # Eski kod (grup, kod) ile kontrol ediyordu. TABII DIZILERI gibi genel grupta
    # 10 farkli dizi ayni grubu paylasinca, bir dizinin S01E01'i var diye
    # diger dizinin S01E01'i de "var" sayiliyordu.
    # YENI: (dizi_adi, kod) ile kontrol edilir. Grup genel olsa bile dizi farkliysa eklenir.
    mevcut_dizi_bolum = set()  # (DIZI_ADI, S01E01)
    mevcut_grup_dizi_bolum = set()  # (grup, DIZI_ADI, kod)
    mevcut_grup_url = set()
    url_hangi_grupta = {}
    for extinf_h, url_h, isim_h, kaynak_grup_h in m3u_parse(hedef_icerik):
        m_grup = re.search(r'group-title="([^"]+)"', extinf_h)
        grup_h = m_grup.group(1) if m_grup else ""
        kod_h = bolum_kodu_bul(isim_h)
        if not kod_h:
            kod_h = bolum_kodu_bul(url_h)
        dizi_h = isimden_dizi_adi(isim_h)
        if not dizi_h:
            dizi_h = urldeki_dizi_adi(url_h)
        if not dizi_h:
            dizi_h = grup_h  # son care: grup adi
        if dizi_h and kod_h:
            mevcut_dizi_bolum.add((dizi_h.upper(), kod_h))
            mevcut_grup_dizi_bolum.add((grup_h, dizi_h.upper(), kod_h))
        if grup_h and url_h:
            mevcut_grup_url.add((grup_h, url_h))
            url_hangi_grupta.setdefault(url_h, grup_h)

    eklenecekler = []

    for k in kaynaklar:
        name = (k.get("name") or "").strip()
        grup = (k.get("group") or "").strip()
        logo = (k.get("logo") or "").strip()
        url = (k.get("url") or "").strip()
        aranacak = (k.get("aranacak") or "").strip()
        if not url or not grup:
            print(f"[ATLA] {name} eksik")
            continue
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            icerik = r.text
        except Exception as e:
            print(f"[HATA] {name} cekilemedi: {e}")
            continue

        say = 0
        for extinf, stream_url, kaynak_isim, kaynak_grup in m3u_parse(icerik):
            if not stream_url:
                continue
            # DUZELTME 3: aranacak kontrolu
            # Eski kod sadece extinf + kaynak_isim'e bakiyordu.
            # Kaynak ismi sadece "S01E01" ise aranacak hicbir zaman eslesmiyordu.
            # Simdi YAML name + group + stream_url'e de bakiyoruz.
            # Bu YAML kaynagi zaten o diziye aitse, isim bos bile olsa kabul edilir.
            if aranacak:
                # SADECE kaynağa bak: isim + kaynak group-title + URL
                # YAML name/grup eklenmez, yoksa TABII icin hep "gecer" olur ve
                # tum_icerikler.m3u'daki ANIME vb. hepsi TABII grubuna dolar.
                # Kaynak ismi sadece S01E01 ise ve kaynak grup da o diziye aitse,
                # aranacak grupta da yoksa bu kaynak zaten o diziye aittir, gecir.
                havuz = norm(aranacak)
                hedef = norm(extinf + " " + kaynak_isim + " " + kaynak_grup + " " + stream_url)
                if havuz not in hedef:
                    # Kendi dosyasi olan kaynaklar: Konusanlar.m3u gibi tek dizilik dosyada
                    # isim S01E01, grup "K Konusanlar" olabilir - aranacak bos degilse bile
                    # dosya zaten o diziye aitse atlama: bunu YAML name ile karsilastirarak anla
                    # Ama coklu kaynaklarda (tum_icerikler, arsiv) bu gecerli degil.
                    # Coklu kaynak oldugunu URL'den anla: tum_icerikler / arsiv iceriyorsa atla.
                    coklu = ("tum_icerikler" in (url or "").lower() or "arsiv" in (url or "").lower()
                             or "arsiv-diziler" in (url or "").lower())
                    if coklu:
                        continue
                    # Tek dizilik dosyada YAML name kaynak grupta / dosya adinda geciyorsa gecir
                    dosya = norm(url or "")
                    if havuz not in dosya and havuz not in norm(kaynak_grup):
                        # Ornegin aranacak=KINALI, dosya=kinali_kar.m3u -> gecer, gecir
                        # aranacak ile dosya uyusmuyorsa gercekten atla
                        if havuz not in norm(name):
                            continue
            kod = bolum_kodu_bul(kaynak_isim)
            # Kod URL'de de olabilir (ornegin .../S01E01.mp4)
            if not kod:
                kod = bolum_kodu_bul(stream_url)
            if not kod:
                # S00E07 / S392E08 gibi sahte kodlar buraya duser
                if re.search(r"S\s*\d+\s*E\s*\d+", kaynak_isim or "", re.I) or re.search(r"S\s*\d+\s*E\s*\d+", stream_url or "", re.I):
                    print(f"[ATLA - SAHTE KOD] {kaynak_isim} | url={stream_url[:90]}")
                elif re.search(r"BOLUM|BÖLÜM", kaynak_isim or "", re.I):
                    print(f"[ATLA - BOLUM KODU COZULEMEDI] {kaynak_isim}")
                continue
            dizi = dizi_adi_bul(kaynak_isim, yaml_name=name, kaynak_grup=kaynak_grup, stream_url=stream_url)
            if not dizi or norm(dizi) in GENEL_ADLAR:
                print(f"[ATLA - DIZI ADI YOK] {kaynak_isim} | name={name} | kaynak_grup={kaynak_grup} | url={stream_url[:90]}")
                continue
            # Var kontrolu: SADECE AYNI URL ise var.
            # (dizi, kod) ayni ama URL farkliysa FARKLI LINKtir, eklenir.
            # Ornegin Gassal S04E01'in 2 farkli ruzgarplayer linki varsa ikisi de kalir.
            if (dizi.upper(), kod) in mevcut_dizi_bolum and stream_url in url_hangi_grupta:
                print(f"[ZATEN VAR] {grup} | {dizi} | {kod} | ayni URL zaten var")
                continue
            # Hedef grup: TABII ise "TABII DIZILERI - GASSAL", KINALI KAR ise aynen kalir
            hedef_grup = hedef_grup_yap(grup, dizi)
            if stream_url in url_hangi_grupta:
                # Ayni URL eski TABII grubunda da olsa, yeni GASSAL grubunda da olsa ayni videodur, kopya yapma
                print(f"[ZATEN VAR] {hedef_grup} | {dizi} | {kod} | ayni URL zaten var ({url_hangi_grupta[stream_url]} grubunda)")
                continue
            if (dizi.upper(), kod) in mevcut_dizi_bolum:
                print(f"[YENI - FARKLI URL] {hedef_grup} | {dizi} | {kod} | ayni bolum var ama URL farkli, farkli link olarak ekleniyor")
            else:
                print(f"[YENI] {hedef_grup} | {dizi} | {kod} | ekleniyor")
            yeni_isim = f"{dizi} {kod}"
            yeni_extinf = extinf_yap(extinf, yeni_isim, hedef_grup, logo)
            eklenecekler.append((hedef_grup, yeni_extinf, stream_url))
            mevcut_dizi_bolum.add((dizi.upper(), kod))
            mevcut_grup_dizi_bolum.add((hedef_grup, dizi.upper(), kod))
            mevcut_grup_url.add((hedef_grup, stream_url))
            url_hangi_grupta.setdefault(stream_url, hedef_grup)
            say += 1
        print(f"[OK] {name} -> {say} yeni")

    if not eklenecekler:
        print("[BOS] Eklenecek yok")
        return

    for grup, yeni_extinf, stream_url in eklenecekler:
        pattern = re.compile(rf'group-title="{re.escape(grup)}"')
        matches = list(pattern.finditer(hedef_icerik))
        if matches:
            son = matches[-1].start()
            m_url = re.search(r"^http.*$", hedef_icerik[son:], re.M)
            if m_url:
                insert_pos = son + m_url.end()
                hedef_icerik = hedef_icerik[:insert_pos] + f"\n{yeni_extinf}\n{stream_url}" + hedef_icerik[insert_pos:]
                continue
        hedef_icerik = hedef_icerik.rstrip() + f"\n{yeni_extinf}\n{stream_url}\n"

    with open(HEDEF_DOSYA, "w", encoding="utf-8") as f:
        f.write(hedef_icerik)

    print(f"TOPLAM {len(eklenecekler)} eklendi -> {HEDEF_DOSYA}")
    # DOGRULAMA: Yazdigimizi tekrar say
    for grup in sorted({g for g, _, _ in eklenecekler}):
        say = hedef_icerik.count(f'group-title="{grup}"')
        print(f"[DOGRULA] {grup} grubunda simdi toplam {say} kayit var (dosyada)")

if __name__ == "__main__":
    main()
