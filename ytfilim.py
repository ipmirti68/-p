import re
import urllib.request

KAYNAK_URL = "https://raw.githubusercontent.com/lawyer524406/autoplayturk/refs/heads/main/output/yerlikarisik.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
HEDEF_GRUP = "🎬◆ YOUTUBE FİLMLERİ ⭕"
GIRIS_DOSYA = "mirti68.m3u"
TEST_DOSYA = "ytfilm_test.m3u"

# ============================================================
# 1 - KAYNAKTAN FİLMLERİ ÇEK - requests YOK, urllib VAR
# ============================================================
def kaynak_filmleri_cek():
    istek = urllib.request.Request(
        KAYNAK_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(istek, timeout=60) as cevap:
        metin = cevap.read().decode("utf-8", errors="ignore")

    satirlar = metin.splitlines()
    filmler = []
    gorulen = set()
    i = 0
    while i < len(satirlar):
        satir = satirlar[i].strip()
        if satir.startswith("#EXTINF"):
            logo_m = re.search(r'tvg-logo="([^"]+)"', satir)
            logo = logo_m.group(1) if logo_m else ""
            ad = satir.split(",", 1)[1].strip() if "," in satir else ""
            # Sonraki dolu satır URL'dir
            j = i + 1
            url = ""
            while j < len(satirlar):
                if satirlar[j].strip():
                    url = satirlar[j].strip()
                    break
                j += 1
            id_m = re.search(r'[?&]v=([A-Za-z0-9_-]{11})', url)
            if id_m and ad:
                vid = id_m.group(1)
                if vid not in gorulen:
                    gorulen.add(vid)
                    if not logo:
                        logo = f"https://img.youtube.com/vi/{vid}/hqdefault.jpg"
                    ad = re.sub(r'\s+', ' ', ad).strip()
                    if not ad.endswith("⭕▶"):
                        ad = ad + " ⭕▶"
                    filmler.append((ad, logo, vid))
            i = j
        i += 1
    return filmler

# ============================================================
# 2 - MEVCUT LİSTEDE AYNI ID VAR MI BUL
# ============================================================
def mevcut_harita(satirlar):
    harita = {}
    i = 0
    while i < len(satirlar):
        satir = satirlar[i]
        if satir.startswith("#EXTINF") and f'group-title="{HEDEF_GRUP}"' in satir:
            j = i + 1
            while j < len(satirlar) and not satirlar[j].strip():
                j += 1
            if j < len(satirlar):
                id_m = re.search(r'ID=([A-Za-z0-9_-]{11})', satirlar[j])
                if id_m:
                    harita[id_m.group(1)] = (i, j)
            i = j
        i += 1
    return harita

def grubun_son_satiri(satirlar):
    son = None
    i = 0
    while i < len(satirlar):
        if satirlar[i].startswith("#EXTINF") and f'group-title="{HEDEF_GRUP}"' in satirlar[i]:
            j = i + 1
            while j < len(satirlar) and not satirlar[j].strip():
                j += 1
            if j < len(satirlar):
                son = j
            i = j
        i += 1
    return son

# ============================================================
# 3 - ANA İŞLEM: YERİNDE GÜNCELLE + YENİYİ AYNI GRUBA EKLE
# ============================================================
def main():
    filmler = kaynak_filmleri_cek()
    print(f"[OK] Kaynakta film: {len(filmler)}")

    with open(GIRIS_DOSYA, "r", encoding="utf-8") as f:
        icerik = f.read()
    satirlar = icerik.splitlines()

    harita = mevcut_harita(satirlar)
    print(f"[OK] Listede zaten olan film: {len(harita)}")

    guncellenen = 0
    eklenen = 0
    yeni_blok_satirlar = []

    for ad, logo, vid in filmler:
        yeni_extinf = f'#EXTINF:-1 tvg-logo="{logo}" group-title="{HEDEF_GRUP}",{ad}'
        yeni_url = f'{WORKER_BASE}{vid}'

        if vid in harita:
            # AYNI YERDE GÜNCELLE, YERİNİ DEĞİŞTİRME
            extinf_no, url_no = harita[vid]
            if satirlar[extinf_no].strip() != yeni_extinf:
                satirlar[extinf_no] = yeni_extinf
                guncellenen += 1
            if satirlar[url_no].strip() != yeni_url:
                satirlar[url_no] = yeni_url
                guncellenen += 1
        else:
            # YENİYİ TOPLA, GRUBUN İÇİNE EKLENECEK
            yeni_blok_satirlar.append(yeni_extinf)
            yeni_blok_satirlar.append(yeni_url)
            eklenen += 1

    if yeni_blok_satirlar:
        son = grubun_son_satiri(satirlar)
        if son is not None:
            satirlar = satirlar[:son + 1] + yeni_blok_satirlar + satirlar[son + 1:]
        else:
            if satirlar and satirlar[-1].strip() != "":
                satirlar.append("")
            satirlar = satirlar + yeni_blok_satirlar

    with open(TEST_DOSYA, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")

    print(f"[OK] Yerinde güncellenen: {guncellenen}")
    print(f"[OK] Gruba yeni eklenen: {eklenen}")
    print(f"[OK] Silinen: 0 - kaynaktan silinen senin listenden silinmez")
    print(f"[OK] Test dosyası yazıldı: {TEST_DOSYA}")
    print("[NOT] Test dosyasına bak, doğruysa TEST dosyasını ana dosya yap.")

if __name__ == "__main__":
    main()
