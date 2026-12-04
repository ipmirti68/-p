import re
import requests

KAYNAK_URL = "https://raw.githubusercontent.com/lawyer524406/autoplayturk/refs/heads/main/output/yerlikarisik.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
HEDEF_GRUP = "🎬◆ YOUTUBE FİLMLERİ ⭕"
GIRIS_DOSYA = "mirti68.m3u"
TEST_DOSYA = "ytfilm_test.m3u"

def kaynak_filmleri_cek():
    r = requests.get(KAYNAK_URL, timeout=60)
    r.raise_for_status()
    satirlar = r.text.splitlines()
    filmler = []
    gorulen_id = set()
    i = 0
    while i < len(satirlar):
        satir = satirlar[i].strip()
        if satir.startswith("#EXTINF"):
            logo_eslesme = re.search(r'tvg-logo="([^"]+)"', satir)
            logo = logo_eslesme.group(1) if logo_eslesme else ""
            ad = satir.split(",", 1)[1].strip() if "," in satir else ""
            # Bir sonraki dolu satır URL satırıdır
            j = i + 1
            url = ""
            while j < len(satirlar):
                if satirlar[j].strip():
                    url = satirlar[j].strip()
                    break
                j += 1
            id_eslesme = re.search(r'[?&]v=([A-Za-z0-9_-]{11})', url)
            if id_eslesme and ad:
                vid = id_eslesme.group(1)
                if vid not in gorulen_id:
                    gorulen_id.add(vid)
                    # Logo yoksa ID'den üret, varsa kaynaktakini koru
                    if not logo:
                        logo = f"https://img.youtube.com/vi/{vid}/hqdefault.jpg"
                    filmler.append((ad, logo, vid))
            i = j
        i += 1
    return filmler

def mevcut_idleri_bul(icerik):
    return set(re.findall(r'ID=([A-Za-z0-9_-]{11})', icerik))

def main():
    filmler = kaynak_filmleri_cek()
    print(f"[OK] Kaynakta bulunan film: {len(filmler)}")

    with open(GIRIS_DOSYA, "r", encoding="utf-8") as f:
        icerik = f.read()

    mevcut = mevcut_idleri_bul(icerik)
    yeniler = [x for x in filmler if x[2] not in mevcut]
    print(f"[OK] Zaten listede olan: {len(filmler) - len(yeniler)}")
    print(f"[OK] Eklenecek yeni film: {len(yeniler)}")

    if not yeniler:
        print("[BİTTİ] Eklenecek yeni film yok.")
        return

    yeni_blok = ""
    for ad, logo, vid in yeniler:
        temiz_ad = re.sub(r'\s+', ' ', ad).strip()
        yeni_blok += f'#EXTINF:-1 tvg-logo="{logo}" group-title="{HEDEF_GRUP}",{temiz_ad} ⭕▶\n'
        yeni_blok += f'{WORKER_BASE}{vid}\n'

    # Grup varsa içine, yoksa sarı kutu / son kısma değil, dosya sonuna tek blok olarak ekle
    # Mevcut düzeni bozmamak için grup sonunu bul
    grup_satirlari = [m.start() for m in re.finditer(re.escape(f'group-title="{HEDEF_GRUP}"'), icerik)]
    if grup_satirlari:
        # Grubun son kaydını bul: gruptan sonraki ilk farklı grup başlangıcı
        son_grup_pos = grup_satirlari[-1]
        # Son grup kaydından sonra gelen ilk #EXTINF'i bul
        sonraki_extinf = icerik.find("#EXTINF", son_grup_pos + 10)
        # O kaydın URL satırının sonunu bul
        if sonraki_extinf != -1:
            url_sonu = icerik.find("\n", icerik.find("\n", sonraki_extinf) + 1)
            if url_sonu != -1:
                icerik = icerik[:url_sonu + 1] + yeni_blok + icerik[url_sonu + 1:]
            else:
                icerik = icerik.rstrip() + "\n" + yeni_blok
        else:
            icerik = icerik.rstrip() + "\n" + yeni_blok
    else:
        icerik = icerik.rstrip() + "\n" + yeni_blok

    with open(TEST_DOSYA, "w", encoding="utf-8") as f:
        f.write(icerik)

    print(f"[OK] Test dosyası yazıldı: {TEST_DOSYA}")
    print("[NOT] Test dosyasına bak, grup içinde ve posterler doğruysa TEST dosyasını ana dosya yap.")

if __name__ == "__main__":
    main()
