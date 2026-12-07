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

def extinf_yap(kaynak_extinf, hedef_grup, hedef_logo):
    # Isim aynen kalsin, sadece group-title YAML'daki grup olsun
    # Logo: kaynakta varsa o, yoksa YAML'daki logo
    isim = kaynak_extinf.split(",", 1)[1].strip() if "," in kaynak_extinf else ""
    m_logo = re.search(r'tvg-logo="([^"]*)"', kaynak_extinf)
    logo = m_logo.group(1) if m_logo and m_logo.group(1) else hedef_logo
    m_name = re.search(r'tvg-name="([^"]*)"', kaynak_extinf)
    tvg_name = m_name.group(1) if m_name and m_name.group(1) else isim
    return f'#EXTINF:-1 tvg-name="{tvg_name}" tvg-logo="{logo}" group-title="{hedef_grup}",{isim}'

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"[HATA] {YAML_DOSYA} yok!")
        sys.exit(1)
    kaynaklar = yaml_oku(YAML_DOSYA)
    print(f"[BILGI] Kaynak: {len(kaynaklar)} | Hedef: {HEDEF_DOSYA}")
    if not kaynaklar:
        print("[HATA] YAML bos")
        sys.exit(1)
    if not os.path.exists(HEDEF_DOSYA):
        print(f"[HATA] {HEDEF_DOSYA} yok!")
        sys.exit(1)

    with open(HEDEF_DOSYA, encoding="utf-8", errors="ignore") as f:
        hedef_icerik = f.read()

    # Var kontrolu sadece URL'ye bak: ayni URL varsa ekleme, yoksa ekle
    mevcut_url = set()
    for _, url_h, _ in m3u_parse(hedef_icerik):
        if url_h:
            mevcut_url.add(url_h)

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
            # aranacak varsa sadece icinde gecenleri al
            if aranacak:
                havuz = norm(aranacak)
                hedef = norm(extinf + " " + kaynak_isim + " " + stream_url)
                if havuz not in hedef:
                    continue
            # Ayni URL varsa atla
            if stream_url in mevcut_url:
                continue
            yeni_extinf = extinf_yap(extinf, grup, logo)
            eklenecekler.append((grup, yeni_extinf, stream_url))
            mevcut_url.add(stream_url)
            say += 1
        print(f"[OK] {name} -> {say} yeni | grup: {grup}")

    if not eklenecekler:
        print("[BOS] Eklenecek yok")
        return

    # Her gruba kendi altına art arda ekle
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
        # Grup hic yoksa en sona ekle
        hedef_icerik = hedef_icerik.rstrip() + f"\n{yeni_extinf}\n{stream_url}\n"

    with open(HEDEF_DOSYA, "w", encoding="utf-8") as f:
        f.write(hedef_icerik)

    print(f"TOPLAM {len(eklenecekler)} eklendi -> {HEDEF_DOSYA}")

if __name__ == "__main__":
    main()
