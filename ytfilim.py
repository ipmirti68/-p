import re
import urllib.request
import urllib.error
import concurrent.futures

KAYNAK_URL = "https://raw.githubusercontent.com/lawyer524406/autoplayturk/refs/heads/main/output/yerlikarisik.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
HEDEF_GRUP = "🎬◆ YOUTUBE FİLMLERİ ⭕"
GIRIS_DOSYA = "mirti68.m3u"
TEST_DOSYA = "ytfilm_test.m3u"
OLU_DOSYA = "ytfilm_olu.txt"

# Ölü olanı listeden silmek istersen True yap
# False = silme, sadece ölü listesine yaz
OLULERI_SIL = False

# ============================================================
# 1 - KAYNAKTAN FİLMLERİ ÇEK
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
# 2 - ÇALIŞIYOR MU KONTROLÜ
# ============================================================
def url_durumu(url, timeout=15):
    """200-399 dönerse çalışıyor say"""
    try:
        istek = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            method="HEAD"
        )
        with urllib.request.urlopen(istek, timeout=timeout) as cevap:
            return 200 <= cevap.status < 400
    except urllib.error.HTTPError as e:
        # HEAD yasaksa GET ile tekrar dene
        if e.code in (403, 405):
            try:
                istek = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(istek, timeout=timeout) as cevap:
                    # İlk 1KB oku, akışı kapat
                    cevap.read(1024)
                    return True
            except Exception:
                return False
        return False
    except Exception:
        return False

def film_calisiyor_mu(film):
    ad, logo, vid = film
    # 1 - YouTube'da video duruyor mu? oEmbed 404 verirse silinmiş / gizli
    oembed = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"
    if not url_durumu(oembed, timeout=15):
        return (film, False, "YOUTUBE YOK / GİZLİ / SİLİNMİŞ")
    # 2 - Senin worker cevap veriyor mu?
    worker_url = f"{WORKER_BASE}{vid}"
    if not url_durumu(worker_url, timeout=20):
        return (film, False, "WORKER CEVAP VERMİYOR")
    return (film, True, "OK")

def calisanlari_suz(filmler):
    print(f"[KONTROL] {len(filmler)} film kontrol ediliyor...")
    calisan = []
    olu = []
    # 10'lu paralel kontrol - yoksa 1000 film saatlerce sürer
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as havuz:
        sonuclar = list(havuz.map(film_calisiyor_mu, filmler))
    for film, durum, neden in sonuclar:
        if durum:
            calisan.append(film)
        else:
            olu.append((film, neden))
    print(f"[KONTROL] Çalışan: {len(calisan)} | Ölü: {len(olu)}")
    return calisan, olu

# ============================================================
# 3 - MEVCUT LİSTE HARİTASI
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
# 4 - ANA İŞLEM
# ============================================================
def main():
    filmler = kaynak_filmleri_cek()
    print(f"[OK] Kaynakta film: {len(filmler)}")

    calisan_filmler, olu_filmler = calisanlari_suz(filmler)

    # Ölü listesini dosyaya yaz
    with open(OLU_DOSYA, "w", encoding="utf-8") as f:
        f.write("# YTFILIM - ÇALIŞMAYAN FİLMLER\n")
        f.write(f"# Toplam ölü: {len(olu_filmler)}\n\n")
        for (ad, logo, vid), neden in olu_filmler:
            f.write(f"{ad} | ID={vid} | NEDEN={neden}\n")
    print(f"[OK] Ölü listesi yazıldı: {OLU_DOSYA}")

    with open(GIRIS_DOSYA, "r", encoding="utf-8") as f:
        icerik = f.read()
    satirlar = icerik.splitlines()

    harita = mevcut_harita(satirlar)

    # Ölü olanı listeden silme ayarı
    silinecek_satirlar = set()
    if OLULERI_SIL:
        olu_idler = set(vid for (_, _, vid), _ in olu_filmler)
        for vid, (extinf_no, url_no) in harita.items():
            if vid in olu_idler:
                silinecek_satirlar.add(extinf_no)
                silinecek_satirlar.add(url_no)
        if silinecek_satirlar:
            satirlar = [s for idx, s in enumerate(satirlar) if idx not in silinecek_satirlar]
            harita = mevcut_harita(satirlar)
            print(f"[OK] Ölü olduğu için listeden silinen: {len(silinecek_satirlar) // 2}")
    else:
        print("[NOT] Ölü olanlar listeden silinmedi, sadece ölü listesine yazıldı")

    guncellenen = 0
    eklenen = 0
    atlanan_olu = 0
    yeni_blok_satirlar = []

    # Sadece çalışanlar eklenir / güncellenir
    for ad, logo, vid in calisan_filmler:
        yeni_extinf = f'#EXTINF:-1 tvg-logo="{logo}" group-title="{HEDEF_GRUP}",{ad}'
        yeni_url = f'{WORKER_BASE}{vid}'
        if vid in harita:
            extinf_no, url_no = harita[vid]
            if satirlar[extinf_no].strip() != yeni_extinf:
                satirlar[extinf_no] = yeni_extinf
                guncellenen += 1
            if satirlar[url_no].strip() != yeni_url:
                satirlar[url_no] = yeni_url
                guncellenen += 1
        else:
            yeni_blok_satirlar.append(yeni_extinf)
            yeni_blok_satirlar.append(yeni_url)
            eklenen += 1

    atlanan_olu = len(olu_filmler)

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
    print(f"[OK] Gruba yeni eklenen (çalışan): {eklenen}")
    print(f"[OK] Ölü olduğu için eklenmeyen: {atlanan_olu}")
    print(f"[OK] Test dosyası yazıldı: {TEST_DOSYA}")

if __name__ == "__main__":
    main()
