import re
import requests

KAYNAK_URL = "https://raw.githubusercontent.com/lawyer524406/autoplayturk/refs/heads/main/output/yerlikarisik.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
HEDEF_GRUP = "🎬◆ YOUTUBE FİLMLERİ ⭕"
GIRIS_DOSYA = "mirti68.m3u"
TEST_DOSYA = "ytfilm_test.m3u"

# ============================================================
# 1 - KAYNAKTAN FİLMLERİ ÇEK
# ============================================================
def kaynak_filmleri_cek():
    r = requests.get(KAYNAK_URL, timeout=60)
    r.raise_for_status()
    satirlar = r.text.splitlines()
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
                    # Adı aynen koru, sadece çift boşlukları temizle
                    ad = re.sub(r'\s+', ' ', ad).strip()
                    # Zaten ⭕▶ varsa tekrar ekleme, yoksa ekle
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
    """
    Döner: { video_id : (extinf_satir_no, url_satir_no) }
    Sadece HEDEF_GRUP içindeki kayıtlara bakar, diğer gruplara dokunmaz.
    """
    harita = {}
    i = 0
    while i < len(satirlar):
        satir = satirlar[i]
        if satir.startswith("#EXTINF") and f'group-title="{HEDEF_GRUP}"' in satir:
            # Sonraki dolu satır URL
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
    """HEDEF_GRUP'un son kaydının URL satır numarasını döner, yoksa None"""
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
            # --- AYNI YERDE GÜNCELLE, YERİNİ DEĞİŞTİRME ---
            extinf_no, url_no = harita[vid]
            if satirlar[extinf_no].strip() != yeni_extinf:
                satirlar[extinf_no] = yeni_extinf
                guncellenen += 1
            if satirlar[url_no].strip() != yeni_url:
                satirlar[url_no] = yeni_url
                guncellenen += 1
        else:
            # --- YENİYİ TOPLA, GRUBUN İÇİNE EKLENECEK ---
            yeni_blok_satirlar.append(yeni_extinf)
            yeni_blok_satirlar.append(yeni_url)
            eklenen += 1

    if yeni_blok_satirlar:
        son = grubun_son_satiri(satirlar)
        if son is not None:
            # Grubun son kaydından hemen sonra ekle, grubun dışına taşma
            satirlar = satirlar[:son + 1] + yeni_blok_satirlar + satirlar[son + 1:]
        else:
            # Grup hiç yoksa dosya sonuna tek blok olarak ekle
            # Başlığa ve diğer gruplara dokunulmaz
            if satirlar and satirlar[-1].strip() != "":
                satirlar.append("")
            satirlar = satirlar + yeni_blok_satirlar

    # Dosyayı aynen geri yaz, satır sonlarını koru
    with open(TEST_DOSYA, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")

    print(f"[OK] Yerinde güncellenen: {guncellenen}")
    print(f"[OK] Gruba yeni eklenen: {eklenen}")
    print(f"[OK] Silinen: 0 - kaynaktan silinen senin listenden silinmez")
    print(f"[OK] Test dosyası yazıldı: {TEST_DOSYA}")
    print("[NOT] Test dosyasına bak, grup içinde doğru yerdeyse TEST dosyasını ana dosya yap.")

if __name__ == "__main__":
    main()
