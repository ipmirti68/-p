import re
import os
import requests
import yaml

YAML_DOSYA = "aktardizi.yml"
HEDEF_DOSYALAR = ["mirtitv68.m3u", "mirtitv.m3u"]

def norm(s):
    if not s:
        return ""
    s = s.upper()
    s = s.replace("İ", "I").replace("I", "I")
    s = s.replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U").replace("Ö", "O").replace("Ç", "C")
    s = re.sub(r"[^A-Z0-9]", "", s)
    return s

def bolum_kodu_bul(isim):
    # S01 E01 / S01E01 / 1x01 -> S01E01
    m = re.search(r"S\s*(\d+)\s*E\s*(\d+)", isim, re.I)
    if m:
        return f"S{int(m.group(1)):02d}E{int(m.group(2)):02d}"
    m = re.search(r"(\d+)x(\d+)", isim, re.I)
    if m:
        return f"S{int(m.group(1)):02d}E{int(m.group(2)):02d}"
    return ""

def dizi_adi_bul(isim):
    # Adalett S01 E01 -> Adalett
    # Adalett - S01E01 -> Adalett
    ad = re.split(r"\s*S\s*\d+\s*E\s*\d+|\s*\d+x\d+|\s*-\s*S\d+", isim, flags=re.I)[0]
    ad = ad.strip(" -_.,")
    # Kaynakta bazen "TABII - Adalett S01E01" gibi gelirse TABII kısmını at
    ad = re.sub(r"^TABII\s*[-|:]\s*", "", ad, flags=re.I).strip()
    return ad

def m3u_parse(icerik):
    # returns list of (extinf_line, url, isim)
    satirlar = icerik.splitlines()
    out = []
    extinf = None
    for satir in satirlar:
        satir = satir.strip()
        if satir.startswith("#EXTINF"):
            extinf = satir
        elif satir.startswith("http") and extinf:
            isim = extinf.split(",", 1)[1].strip() if "," in extinf else ""
            out.append((extinf, satir, isim))
            extinf = None
    return out

def extinf_yap(kaynak_extinf, yeni_isim, hedef_grup, hedef_logo):
    # Kaynak logoyu koru, yoksa yaml logosu
    m_logo = re.search(r'tvg-logo="([^"]*)"', kaynak_extinf)
    logo = m_logo.group(1) if m_logo and m_logo.group(1) else hedef_logo
    # tvg-name ve group-title ve görünen ismi düzelt, diğerlerini bozma
    satir = f'#EXTINF:-1 tvg-name="{yeni_isim}" tvg-logo="{logo}" group-title="{hedef_grup}",{yeni_isim} ⭕▶'
    return satir

def main():
    with open(YAML_DOSYA, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    kaynaklar = cfg.get("kaynaklar", []) or cfg.get("series", []) or []

    # Hedef dosyayı oku
    hedef_yol = None
    for aday in HEDEF_DOSYALAR:
        if os.path.exists(aday):
            hedef_yol = aday
            break
    if not hedef_yol:
        hedef_yol = HEDEF_DOSYALAR[0]

    with open(hedef_yol, encoding="utf-8", errors="ignore") as f:
        hedef_icerik = f.read()

    # Mevcut URL'ler - duplicate engelle
    mevcut_url = set(re.findall(r"^http.*$", hedef_icerik, re.M))
    mevcut_isim_url = set()
    for m in re.finditer(r",([^\n]+)\n(http[^\n]+)", hedef_icerik):
        mevcut_isim_url.add((m.group(1).strip(), m.group(2).strip()))

    eklenecekler = []

    for k in kaynaklar:
        name = (k.get("name") or "").strip()
        grup = (k.get("group") or "").strip()
        logo = (k.get("logo") or "").strip()
        url = (k.get("url") or "").strip()
        aranacak = (k.get("aranacak") or "").strip()
        if not url or not grup:
            continue

        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            icerik = r.text
        except Exception as e:
            print(f"[HATA] {name} çekilemedi: {e}")
            continue

        for extinf, stream_url, kaynak_isim in m3u_parse(icerik):
            if not stream_url or stream_url in mevcut_url:
                continue

            # Aranacak filtre - varsa uygula
            if aranacak:
                if norm(aranacak) not in norm(extinf + " " + kaynak_isim):
                    continue

            kod = bolum_kodu_bul(kaynak_isim)
            if not kod:
                continue

            dizi = dizi_adi_bul(kaynak_isim)

            # KRİTİK DÜZELTME:
            # Eğer kaynak toplu TABII ise ve dizi adı TABII / TABİİ / boş ise
            # o satırı TABİİ diye yazma, kaynak ismini olduğu gibi koru
            if not dizi or norm(dizi) in ("TABII", "TAB", "DIZI"):
                print(f"[ATLA - DİZİ ADI YOK] {kaynak_isim} -> {stream_url}")
                continue

            # Yeni isim: DiziAdı + Kod, örn: Adalett S01E01
            # Kaynakta isim zaten büyük/küçük karışıksa aynen koru, sadece S01 E01 -> S01E01 yap
            yeni_isim = f"{dizi} {kod}"

            # TABII için grup sabit kalsın ama isim dizi adı olsun
            # Diğer dizilerde de aynı mantık: isim kaynaktan gelsin
            yeni_extinf = extinf_yap(extinf, yeni_isim, grup, logo)

            if (yeni_isim + " ⭕▶", stream_url) in mevcut_isim_url:
                continue

            eklenecekler.append((grup, yeni_extinf, stream_url))
            mevcut_url.add(stream_url)

    if not eklenecekler:
        print("[BOŞ] Eklenecek yeni bölüm yok")
        return

    # Her grubu kendi grubunun altına ekle
    for grup, yeni_extinf, stream_url in eklenecekler:
        # Grubun sonunu bul
        pattern = re.compile(rf'group-title="{re.escape(grup)}"')
        matches = list(pattern.finditer(hedef_icerik))
        if matches:
            # Bu gruptaki son URL satırının sonuna ekle
            # Basit yöntem: grubun son geçtiği yerden sonraki ilk URL sonu
            son = matches[-1].start()
            # Sonrasındaki ilk URL'yi bul
            m_url = re.search(r"^http.*$", hedef_icerik[son:], re.M)
            if m_url:
                insert_pos = son + m_url.end()
                hedef_icerik = hedef_icerik[:insert_pos] + f"\n{yeni_extinf}\n{stream_url}" + hedef_icerik[insert_pos:]
                print(f"[EKLE] {grup} altına -> {yeni_extinf.split(',')[-1]}")
                continue
        # Grup yoksa en sona ekle
        hedef_icerik = hedef_icerik.rstrip() + f"\n{yeni_extinf}\n{stream_url}\n"
        print(f"[EKLE SONA] {grup} -> {yeni_extinf.split(',')[-1]}")

    with open(hedef_yol, "w", encoding="utf-8") as f:
        f.write(hedef_icerik)

    print(f"TOPLAM {len(eklenecekler)} bölüm eklendi -> {hedef_yol}")

if __name__ == "__main__":
    main()
