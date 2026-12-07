import re
import os
import sys
import requests

YAML_DOSYA = "sdiziler.yaml"
HEDEF_DOSYA = "mirti68.m3u"

GENEL_ADLAR = {"【entity-TABII¦canonical_name=TABII】", "TAB", "DIZI", "DIZILER", "【entity-TABII¦canonical_name=TABII】 DIZILERI", "【entity-TABII¦canonical_name=TABII】 DIZI", "SERIES"}

def norm(s):
    if not s:
        return ""
    s = s.upper()
    s = s.replace("İ", "I").replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U").replace("Ö", "O").replace("Ç", "C")
    s = re.sub(r"[^A-Z0-9]", "", s)
    return s

def deger_al(satir):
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
    kaynaklar = []
    cur = None
    with open(yol, encoding="utf-8") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#"):
                continue
            if satir.startswith("kaynaklar:"):
                continue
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
    m = re.search(r"(?:SEZON|S)\s*(\d+)\D{0,10}?BOLUM\s*(\d+)", t)
    if m:
        sezon, bolum = int(m.group(1)), int(m.group(2))
        if 1 <= sezon <= 30 and 1 <= bolum <= 300:
            return f"S{sezon:02d}E{bolum:02d}"
    if re.search(r"\bILK\s+BOLUM\b", t):
        return "S01E01"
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
    m = re.search(r"\bEP(?:ISODE)?\s*(\d+)", t)
    if m:
        bolum = int(m.group(1))
        if 1 <= bolum <= 300:
            return f"S01E{bolum:02d}"
    return ""

def dizi_adi_bul(isim, yaml_name="", kaynak_grup="", stream_url=""):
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
    B = r"[B]O?[OÖ]L[UÜ]M"
    ad = isim or ""
    ad = re.split(r"\s*S\s*\d+\s*E\s*\d+|\s*\d+\s*x\s*\d+|\s*-\s*S\d+", ad, flags=re.I)[0]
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
    # Hepsi TABII icinde kalsin, dizi adi gruba eklenmesin
    if grup and "TABII" in norm(grup):
        return "TABII"
    return grup

def bolunmus_gruplari_birlestir(icerik):
    # Eski "TABII DIZILERI - GASSAL" vb. hepsini TABII yap
    def _degistir(m):
        suf = m.group(1) or ""
        if suf:
            return f'group-title="TABII {suf}"'
        return 'group-title="TABII"'
    icerik = re.sub(r'group-title="[^"]*TABII[^"]*?(⭕▶|⭕)?"', _degistir, icerik, flags=re.I)
    return icerik

def extinf_yap(kaynak_extinf, yeni_isim, hedef_grup, hedef_logo):
    m_logo = re.search(r'tvg-logo="([^"]*)"', kaynak_extinf)
    logo = m_logo.group(1) if m_logo and m_logo.group(1) else hedef_logo
    # Yaninda adi yazsin yeter: "GASSAL S01E01 ⭕▶"
    return f'#EXTINF:-1 tvg-name="{yeni_isim}" tvg-logo="{logo}" group-title="{hedef_grup}",{yeni_isim} ⭕▶'

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"[HATA] {YAML_DOSYA} yok!")
        sys.exit(1)
    kaynaklar = yaml_oku(YAML_DOSYA)
    print(f"[BILGI] YAML: {YAML_DOSYA} | Hedef: {HEDEF_DOSYA} | Kaynak: {len(kaynaklar)}")
    if not kaynaklar:
        print("[HATA] YAML bos okundu")
        sys.exit(1)
    if not os.path.exists(HEDEF_DOSYA):
        print(f"[HATA] {HEDEF_DOSYA} yok!")
        sys.exit(1)
    with open(HEDEF_DOSYA, encoding="utf-8", errors="ignore") as f:
        hedef_icerik = f.read()
    hedef_icerik = bolunmus_gruplari_birlestir(hedef_icerik)

    mevcut_dizi_bolum = set()
    url_hangi_grupta = {}
    for extinf_h, url_h, isim_h, kaynak_grup_h in m3u_parse(hedef_icerik):
        m_grup = re.search(r'group-title="([^"]+)"', extinf_h)
        grup_h = m_grup.group(1) if m_grup else ""
        kod_h = bolum_kodu_bul(isim_h) or bolum_kodu_bul(url_h)
        dizi_h = isimden_dizi_adi(isim_h) or urldeki_dizi_adi(url_h) or grup_h
        if dizi_h and kod_h:
            mevcut_dizi_bolum.add((dizi_h.upper(), kod_h))
        if url_h:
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
            if aranacak:
                havuz = norm(aranacak)
                hedef = norm(extinf + " " + kaynak_isim + " " + kaynak_grup + " " + stream_url)
                if havuz not in hedef:
                    coklu = ("tum_icerikler" in (url or "").lower() or "arsiv" in (url or "").lower() or "arsiv-diziler" in (url or "").lower())
                    if coklu:
                        continue
                    dosya = norm(url or "")
                    if havuz not in dosya and havuz not in norm(kaynak_grup):
                        if havuz not in norm(name):
                            continue
            kod = bolum_kodu_bul(kaynak_isim) or bolum_kodu_bul(stream_url)
            if not kod:
                continue
            dizi = dizi_adi_bul(kaynak_isim, yaml_name=name, kaynak_grup=kaynak_grup, stream_url=stream_url)
            if not dizi or norm(dizi) in GENEL_ADLAR:
                print(f"[ATLA - DIZI ADI YOK] {kaynak_isim}")
                continue
            hedef_grup = hedef_grup_yap(grup, dizi)
            if stream_url in url_hangi_grupta:
                print(f"[ZATEN VAR] {hedef_grup} | {dizi} | {kod}")
                continue
            print(f"[YENI] {hedef_grup} | {dizi} | {kod}")
            yeni_isim = f"{dizi} {kod}"
            yeni_extinf = extinf_yap(extinf, yeni_isim, hedef_grup, logo)
            eklenecekler.append((hedef_grup, yeni_extinf, stream_url))
            mevcut_dizi_bolum.add((dizi.upper(), kod))
            url_hangi_grupta.setdefault(stream_url, hedef_grup)
            say += 1
        print(f"[OK] {name} -> {say} yeni")

    if not eklenecekler:
        with open(HEDEF_DOSYA, "w", encoding="utf-8") as f:
            f.write(hedef_icerik)
        print("[BOS] Eklenecek yok, eski TABII gruplari birlestirildi")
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

if __name__ == "__main__":
    main()
