
# ============================================================
# MIRTI68 YOUTUBE GUNCELLEME v6
# CANLI > SON VIDEO > YEDEK ID
# MEVCUT M3U GRUPLARINI VE SIRALAMASINI KORUR
# ============================================================

import subprocess
import json
import re
import os
import sys
import time

try:
    import yaml
except ImportError:
    print("[HATA] PyYAML yok: pip install pyyaml")
    sys.exit(1)


YAML_DOSYA = "ytube.yml"

HEDEF_DOSYALAR = [
    "mirti68.m3u",
    "mirtitv68.m3u",
    "mirtitv.m3u"
]

WORKER_BASE = "https://mirti68.alwaysdata.net/yt1/"
COOKIES = "cookies.txt"

TIMEOUT = 45
STREAM_LIMIT = 20


# ============================================================
# YOUTUBE YT-DLP JSON
# ============================================================

def yt_dlp_json(url, extra=None, timeout=TIMEOUT):

    cmd = [
        "yt-dlp",
        "--ignore-errors",
        "--no-warnings",
        "--no-cache-dir",
        "--skip-download",
        "--dump-single-json",
        "--no-simulate"
    ]

    if os.path.exists(COOKIES):
        cmd += ["--cookies", COOKIES]

    cmd += [
        "--extractor-args",
        "youtube:player_client=web"
    ]

    if extra:
        cmd += extra

    cmd.append(url)

    try:

        sonuc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace"
        )

        if sonuc.stdout.strip():

            try:
                return json.loads(sonuc.stdout)
            except json.JSONDecodeError:
                print("[JSON HATA]", url)

        hata = sonuc.stderr.strip()

        if hata:
            print("[YT-DLP]", hata[-700:])

    except subprocess.TimeoutExpired:
        print("[TIMEOUT]", url)

    except Exception as e:
        print("[HATA]", url, str(e))

    return None


# ============================================================
# VIDEO ID KONTROL
# ============================================================

def gecerli_id(video_id):

    if not video_id:
        return False

    return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", str(video_id)))


# ============================================================
# CANLI DURUMU
# ============================================================

def canli_durum(j):

    if not isinstance(j, dict):
        return False

    durum = str(j.get("live_status") or "").lower()

    return (
        j.get("is_live") is True
        or durum == "is_live"
    )


# ============================================================
# CANLI YAYIN BUL
# ============================================================

def canli_bul(kaynak):

    kaynak = kaynak.rstrip("/")

    print("[CANLI-ARA]", kaynak)

    # 1. DOĞRUDAN /LIVE

    j = yt_dlp_json(
        kaynak + "/live",
        timeout=TIMEOUT
    )

    if j:

        video_id = j.get("id")

        if gecerli_id(video_id) and canli_durum(j):

            print("[CANLI BULUNDU]", video_id)

            return video_id

    # 2. STREAMS LISTESI

    print("[STREAMS TARA]", kaynak)

    j = yt_dlp_json(
        kaynak + "/streams",
        [
            "--flat-playlist",
            "--playlist-end",
            str(STREAM_LIMIT)
        ],
        timeout=60
    )

    if not j:
        print("[STREAMS] Liste alinamadi")
        return None

    entries = j.get("entries") or []

    adaylar = []

    for e in entries:

        if not isinstance(e, dict):
            continue

        video_id = e.get("id")

        if not gecerli_id(video_id):
            continue

        durum = str(e.get("live_status") or "").lower()

        if durum in ("is_upcoming", "was_live"):
            continue

        if e.get("is_live") is True or durum == "is_live":
            adaylar.insert(0, video_id)
        else:
            adaylar.append(video_id)

    # 3. ADAYLARI KONTROL ET

    kontrol_edilen = set()

    for video_id in adaylar:

        if video_id in kontrol_edilen:
            continue

        kontrol_edilen.add(video_id)

        print("[CANLI ADAYI KONTROL]", video_id)

        kontrol = yt_dlp_json(
            "https://www.youtube.com/watch?v=" + video_id,
            timeout=35
        )

        if canli_durum(kontrol):

            print("[CANLI KESIN BULUNDU]", video_id)

            return video_id

    print("[CANLI YOK]", kaynak)

    return None


# ============================================================
# SON VIDEO BUL
# ============================================================

def son_video_bul(kaynak):

    if not kaynak:
        return None

    print("[SON VIDEO ARA]", kaynak)

    j = yt_dlp_json(
        kaynak.rstrip("/") + "/videos",
        [
            "--flat-playlist",
            "--playlist-end",
            "1"
        ],
        timeout=40
    )

    if not j:
        return None

    entries = j.get("entries") or []

    for e in entries:

        if not isinstance(e, dict):
            continue

        video_id = e.get("id")

        if gecerli_id(video_id):
            print("[SON VIDEO]", video_id)
            return video_id

    return None


# ============================================================
# M3U URL
# ============================================================

def m3u_url_yap(video_id):

    return WORKER_BASE.rstrip("/") + "/" + video_id + ".m3u8"


# ============================================================
# M3U KANAL ADI
# ============================================================

def ad_al(extinf_satiri):

    if "," in extinf_satiri:
        return extinf_satiri.rsplit(",", 1)[-1].strip()

    return ""


# ============================================================
# KANAL KAYNAGI
# ============================================================

def kaynak_hazirla(kanal_url, kanal_id):

    if kanal_url:
        return kanal_url.rstrip("/")

    if kanal_id.startswith("UC") and len(kanal_id) == 24:
        return "https://www.youtube.com/channel/" + kanal_id

    return ""


# ============================================================
# KANAL ID BULMA
# ============================================================

def kanal_isle(k):

    ad = str(k.get("ad", "")).strip()
    grup = str(k.get("grup", "")).strip()
    logo = str(k.get("logo", "") or "").strip()

    kanal_id = str(k.get("kanal_id", "") or "").strip()
    kanal_url = str(k.get("kanal_url", "") or "").strip()
    yedek = str(k.get("yedek_id", "") or "").strip()

    # Video ID yanlislikla kanal_id alanina yazilmissa
    if gecerli_id(kanal_id) and not kanal_id.startswith("UC"):

        if not yedek:
            yedek = kanal_id

        kanal_id = ""

    if kanal_id.startswith("UCxxx"):
        kanal_id = ""

    kaynak = kaynak_hazirla(kanal_url, kanal_id)

    video_id = None
    mod = ""

    # 1. CANLI

    if kaynak:

        video_id = canli_bul(kaynak)

        if video_id:
            mod = "CANLI"

    # 2. SON VIDEO

    if not video_id and kaynak:

        son_video = son_video_bul(kaynak)

        if son_video:

            video_id = son_video

            if son_video == yedek:
                mod = "YEDEK"
            else:
                mod = "YENI"

    # 3. YEDEK

    if not video_id and gecerli_id(yedek):

        video_id = yedek
        mod = "YEDEK"

    if not video_id:

        print("[ATLA]", ad, "ID bulunamadi")

        return None

    print(
        "[{}] {} -> {} (yedek: {})".format(
            mod,
            ad,
            video_id,
            yedek or "-"
        )
    )

    logo_kisim = ' tvg-logo="{}"'.format(logo) if logo else ""

    extinf = (
        '#EXTINF:-1{} group-title="{}",{}'.format(
            logo_kisim,
            grup,
            ad
        )
    )

    return ad, grup, extinf, m3u_url_yap(video_id)


# ============================================================
# M3U GUNCELLEME
# ============================================================

def m3u_guncelle(satirlar, yeni_map):

    mevcut_adlar = set()

    for s in satirlar:

        if s.startswith("#EXTINF"):
            mevcut_adlar.add(ad_al(s))

    cikti = []
    yerinde = 0

    eklenecek = {
        ad: v
        for ad, v in yeni_map.items()
        if ad not in mevcut_adlar
    }

    i = 0

    while i < len(satirlar):

        s = satirlar[i]

        if s.startswith("#EXTINF"):

            ad = ad_al(s)

            # URL satirini bul
            url_index = i + 1

            while (
                url_index < len(satirlar)
                and satirlar[url_index].startswith("#")
            ):
                url_index += 1

            if url_index >= len(satirlar):
                cikti.append(s)
                i += 1
                continue

            eski_url = satirlar[url_index]

            if ad in yeni_map:

                grup, yeni_extinf, yeni_url = yeni_map[ad]

                # Eski logoyu koru, YAML'de logo yoksa
                if "tvg-logo=" not in yeni_extinf:

                    m_logo = re.search(
                        r'tvg-logo="([^"]*)"',
                        s
                    )

                    if m_logo and m_logo.group(1):

                        yeni_extinf = yeni_extinf.replace(
                            " group-title=",
                            ' tvg-logo="{}" group-title='.format(
                                m_logo.group(1)
                            )
                        )

                cikti.append(yeni_extinf)
                cikti.append(yeni_url)

                yerinde += 1

                # Grup sonuna yeni kayıt ekle
                sonraki_extinf = None

                for j in range(url_index + 1, len(satirlar)):

                    if satirlar[j].startswith("#EXTINF"):

                        sonraki_extinf = satirlar[j]
                        break

                mevcut_grup = re.search(
                    r'group-title="([^"]*)"',
                    s
                )

                sonraki_grup = re.search(
                    r'group-title="([^"]*)"',
                    sonraki_extinf or ""
                )

                bu_grup = mevcut_grup.group(1) if mevcut_grup else ""
                diger_grup = sonraki_grup.group(1) if sonraki_grup else ""

                if diger_grup != bu_grup:

                    for e_ad in list(eklenecek.keys()):

                        e_grup, e_extinf, e_url = eklenecek[e_ad]

                        if e_grup == bu_grup:

                            cikti.extend([e_extinf, e_url])

                            print("[YENI EKLENDI]", e_ad)

                            del eklenecek[e_ad]

            else:

                cikti.append(s)

                for ara in satirlar[i + 1:url_index]:
                    cikti.append(ara)

                cikti.append(eski_url)

            i = url_index + 1

        else:

            cikti.append(s)
            i += 1

    # Mevcut grupta bulunmayan kanallar
    for e_ad, (e_grup, e_extinf, e_url) in eklenecek.items():

        print("[SONA EKLENDI]", e_ad, e_grup)

        cikti.extend([e_extinf, e_url])

    return cikti, yerinde


# ============================================================
# ANA PROGRAM
# ============================================================

def main():

    print("=" * 60)
    print("MIRTI68 YOUTUBE GUNCELLEME v6")
    print("CANLI > SON VIDEO > YEDEK")
    print("=" * 60)

    if not os.path.exists(YAML_DOSYA):

        print("[HATA] ytube.yml bulunamadi")
        return

    with open(YAML_DOSYA, encoding="utf-8") as f:

        veri = yaml.safe_load(f) or {}

    kaynaklar = veri.get("kaynaklar", [])

    print("[OK] Kaynak sayisi:", len(kaynaklar))

    hedef = None

    for dosya in HEDEF_DOSYALAR:

        if os.path.exists(dosya):

            hedef = dosya
            break

    if not hedef:

        print("[HATA] M3U dosyasi bulunamadi")
        return

    with open(
        hedef,
        encoding="utf-8",
        errors="replace"
    ) as f:

        satirlar = f.read().splitlines()

    eski_toplam = sum(
        1 for s in satirlar
        if s.startswith("#EXTINF")
    )

    print("[OK] M3U:", hedef)
    print("[OK] Eski kanal:", eski_toplam)

    yeni_map = {}

    canli_sayisi = 0
    yeni_sayisi = 0
    yedek_sayisi = 0
    hata_sayisi = 0

    for sira, k in enumerate(kaynaklar, 1):

        print("\n" + "-" * 55)
        print("[KANAL {}/{}]".format(sira, len(kaynaklar)))

        sonuc = kanal_isle(k)

        if not sonuc:

            hata_sayisi += 1
            continue

        ad, grup, extinf, url = sonuc

        yeni_map[ad] = (grup, extinf, url)

        # İstatistik
        if url:
            if "CANLI" in str(extinf):
                pass

        # Konsol çıktısı mod bilgisi kanal_isle içinde gösterilir

    cikti, yerinde = m3u_guncelle(
        satirlar,
        yeni_map
    )

    # Önce test dosyasına yaz
    test_dosya = "ytube_test.m3u"

    with open(
        test_dosya,
        "w",
        encoding="utf-8"
    ) as f:

        f.write("\n".join(cikti) + "\n")

    print("\n[OK] Test dosyasi olusturuldu:", test_dosya)

    # Ana dosyanın yedeğini al
    yedek_dosya = hedef + ".bak"

    if not os.path.exists(yedek_dosya):

        with open(yedek_dosya, "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + "\n")

    # Ana dosyayı güncelle
    with open(
        hedef,
        "w",
        encoding="utf-8"
    ) as f:

        f.write("\n".join(cikti) + "\n")

    print("\n" + "=" * 60)
    print("MIRTI68 YOUTUBE GUNCELLEME TAMAMLANDI")
    print("=" * 60)

    print("[OK] Bulunan kaynak:", len(yeni_map))
    print("[OK] Yerinde guncellenen:", yerinde)
    print("[OK] Yeni eklenen:", max(0, len(yeni_map) - yerinde))
    print("[OK] Atlanan:", hata_sayisi)
    print("[OK] Eski toplam:", eski_toplam)
    print("[OK] Ana dosya:", hedef)
    print("[OK] Yedek:", yedek_dosya)
    print("[OK] Test:", test_dosya)

    print("=" * 60)


if __name__ == "__main__":
    main()
