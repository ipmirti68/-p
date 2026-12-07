import re
import os
import sys
import requests

YAML_DOSYA = "sdiziler.yaml"
HEDEF_DOSYA = "mirti68.m3u"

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
    m = re.search(r"S\s*(\d+)\s*E\s*(\d+)", isim, re.I)
    if m:
        return f"S{int(m.group(1)):02d}E{int(m.group(2)):02d}"
    m = re.search(r"(\d+)x(\d+)", isim, re.I)
    if m:
        return f"S{int(m.group(1)):02d}E{int(m.group(2)):02d}"
    return ""

def dizi_adi_bul(isim, yaml_name=""):
    # DUZELTME 1: Kaynak ismi sadece "S01E01" ise burasi bos donuyordu,
    # o yuzden hepsi [ATLA - DIZI ADI YOK] oluyordu.
    # Artik bos ise YAML'daki name kullanilir, name de yoksa gruptan alinir.
    ad = re.split(r"\s*S\s*\d+\s*E\s*\d+|\s*\d+x\d+|\s*-\s*S\d+", isim, flags=re.I)[0]
    ad = ad.strip(" -_.,")
    ad = re.sub(r"^TABII\s*[-|:]\s*", "", ad, flags=re.I).strip()
    if not ad or norm(ad) in ("TABII", "TAB", "DIZI"):
        # YAML name en guvenilir: ornegin name: "DOKTOR CHA" ise dizi odur
        if yaml_name and norm(yaml_name) not in ("TABII", "TAB", "DIZI"):
            return yaml_name.strip()
        return ""
    return ad

def m3u_parse(icerik):
    out = []
    extinf = None
    for satir in icerik.splitlines():
        satir = satir.strip()
        if satir.startswith("#EXTINF"):
            extinf = satir
        elif satir.startswith("http") and extinf:
            isim = extinf.split(",", 1)[1].strip() if "," in extinf else ""
            out.append((extinf, satir, isim))
            extinf = None
    return out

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
    mevcut_grup_bolum = set()
    mevcut_grup_url = set()
    url_hangi_grupta = {}
    for extinf_h, url_h, isim_h in m3u_parse(hedef_icerik):
        m_grup = re.search(r'group-title="([^"]+)"', extinf_h)
        grup_h = m_grup.group(1) if m_grup else ""
        kod_h = bolum_kodu_bul(isim_h)
        # Isim sadece S01E01 ise kod_h yine bulunur, grup_h ile eslesir
        if grup_h and kod_h:
            mevcut_grup_bolum.add((grup_h, kod_h))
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
        for extinf, stream_url, kaynak_isim in m3u_parse(icerik):
            if not stream_url:
                continue
            # DUZELTME 3: aranacak kontrolu
            # Eski kod sadece extinf + kaynak_isim'e bakiyordu.
            # Kaynak ismi sadece "S01E01" ise aranacak hicbir zaman eslesmiyordu.
            # Simdi YAML name + group + stream_url'e de bakiyoruz.
            # Bu YAML kaynagi zaten o diziye aitse, isim bos bile olsa kabul edilir.
            if aranacak:
                havuz = norm(aranacak)
                hedef = norm(extinf + " " + kaynak_isim + " " + name + " " + grup + " " + stream_url)
                if havuz not in hedef:
                    continue
            kod = bolum_kodu_bul(kaynak_isim)
            # Kod URL'de de olabilir (ornegin .../S01E01.mp4)
            if not kod:
                kod = bolum_kodu_bul(stream_url)
            if not kod:
                continue
            dizi = dizi_adi_bul(kaynak_isim, yaml_name=name)
            if not dizi or norm(dizi) in ("TABII", "TAB", "DIZI"):
                print(f"[ATLA - DIZI ADI YOK] {kaynak_isim} | name={name}")
                continue
            # DUZELTME 2 devam: Var kontrolu artik grup + bolum ile
            if (grup, kod) in mevcut_grup_bolum:
                print(f"[ZATEN VAR] {grup} | {kod} | ayni grupta ayni bolum zaten var")
                continue
            if (grup, stream_url) in mevcut_grup_url:
                print(f"[ZATEN VAR] {grup} | {kod} | ayni grupta ayni URL zaten var")
                continue
            if stream_url in url_hangi_grupta and url_hangi_grupta[stream_url] != grup:
                print(f"[BASKA GRUPTA VAR] {grup} | {kod} | URL '{url_hangi_grupta[stream_url]}' grubunda da var, bu gruba da ekleniyor")
            else:
                print(f"[YENI] {grup} | {kod} | ekleniyor")
            yeni_isim = f"{dizi} {kod}"
            yeni_extinf = extinf_yap(extinf, yeni_isim, grup, logo)
            eklenecekler.append((grup, yeni_extinf, stream_url))
            mevcut_grup_bolum.add((grup, kod))
            mevcut_grup_url.add((grup, stream_url))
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
