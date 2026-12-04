# ============================================================
# MIRTI68 YOUTUBE GUNCELLEME v7
# CANLI > CANLI KONTROL EDILMIS YEDEK
# SON VIDEO YOK / STREAMS YOK / SADECE /live
# CANLI YOKSA EKLEME / VARSA SILME / MEVCUT SATIRA DOKUNMA
# MEVCUT M3U GRUPLARINI VE SIRALAMASINI KORUR
# ============================================================

import subprocess
import json
import re
import os
import sys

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

# Cerez dosyasi degil, Secret'tan okunur
# Workflow: env YT_COOKIES = ${{ secrets.YT_COOKIES }}
COOKIES_DOSYA = "/tmp/yt_cookies.txt"

TIMEOUT = 45

# Bot dogrulamasini en cok atlatan sira
CLIENTS = ["web_embedded", "tv_embedded", "android", "web"]

# ============================================================
# COOKIES - SADECE SECRET'TAN
# ============================================================

def cookies_hazirla():
    cookies = os.environ.get("YT_COOKIES", "").strip()
    if not cookies:
        # Eski davranis: localde cookies.txt varsa kullan, yoksa cerezsiz devam
        if os.path.exists("cookies.txt"):
            return "cookies.txt"
        return None
    try:
        with open(COOKIES_DOSYA, "w", encoding="utf-8") as f:
            f.write(cookies)
        return COOKIES_DOSYA
    except Exception as e:
        print("[COOKIES HATA]", e)
        return None

COOKIES = cookies_hazirla()

# ============================================================
# YOUTUBE YT-DLP JSON - CLIENT PARAMETRELI
# ============================================================

def yt_dlp_json(url, client="web_embedded", extra=None, timeout=TIMEOUT):
    cmd = [
        "yt-dlp",
        "--ignore-errors",
        "--no-warnings",
        "--no-cache-dir",
        "--skip-download",
        "--dump-single-json",
        "--no-simulate"
    ]

    if COOKIES and os.path.exists(COOKIES):
        cmd += ["--cookies", COOKIES]

    cmd += [
        "--extractor-args",
        f"youtube:player_client={client}"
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
            # Bot hatasini kisa goster
            if "Sign in to confirm" in hata or "bot" in hata.lower():
                print(f"[BOT KONTROL] client={client} url={url}")
            else:
                print("[YT-DLP]", hata[-400:])
    except subprocess.TimeoutExpired:
        print("[TIMEOUT]", url, client)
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
# TEK VIDEO CANLI MI? - YEDEK ICIN
# ============================================================

def video_canli_mi(video_id):
    if not gecerli_id(video_id):
        return False
    for client in CLIENTS:
        j = yt_dlp_json(
            "https://www.youtube.com/watch?v=" + video_id,
            client=client,
            timeout=35
        )
        if canli_durum(j):
            print(f"[YEDEK CANLI ONAYLANDI] {video_id} client={client}")
            return True
    print(f"[YEDEK CANLI DEGIL] {video_id} - kullanilmiyor")
    return False

# ============================================================
# CANLI YAYIN BUL - SADECE /live
# ============================================================

def canli_bul(kaynak):
    kaynak = kaynak.rstrip("/")
    print("[CANLI-ARA]", kaynak)

    # SADECE /live, /streams YOK
    for client in CLIENTS:
        print(f"[CANLI DENE] client={client}")
        j = yt_dlp_json(
            kaynak + "/live",
            client=client,
            timeout=TIMEOUT
        )
        if not j:
            continue
        video_id = j.get("id")
        if gecerli_id(video_id) and canli_durum(j):
            print("[CANLI BULUNDU]", video_id, f"client={client}")
            return video_id
        else:
            print(f"[CANLI DEGIL] client={client} id={video_id} live_status={j.get('live_status')}")

    print("[CANLI YOK]", kaynak)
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
# KANAL ISLE - v7 MANTIGI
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

    # 1. CANLI - SADECE /live
    if kaynak:
        video_id = canli_bul(kaynak)
        if video_id:
            mod = "CANLI"

    # 2. YEDEK - SADECE CANLIYSA KULLAN
    if not video_id and gecerli_id(yedek):
        print(f"[YEDEK KONTROL] {ad} -> {yedek}")
        if video_canli_mi(yedek):
            video_id = yedek
            mod = "YEDEK"

    # 3. CANLI YOKSA EKLEME / GUNCELLEME
    if not video_id:
        print(f"[ATLA - CANLI YOK] {ad} - eklenmedi, mevcut satir degistirilmedi")
        return None

    print(f"[{mod}] {ad} -> {video_id} (yedek: {yedek or '-'})")

    logo_kisim = f' tvg-logo="{logo}"' if logo else ""
    extinf = f'#EXTINF:-1{logo_kisim} group-title="{grup}",{ad}'
    return ad, grup, extinf, m3u_url_yap(video_id)

# ============================================================
# M3U GUNCELLEME - YERINDE, SONA EKLEME YOK
# ============================================================

def m3u_guncelle(satirlar, yeni_map):
    mevcut_adlar = set()
    mevcut_gruplar = set()
    for s in satirlar:
        if s.startswith("#EXTINF"):
            mevcut_adlar.add(ad_al(s))
            m = re.search(r'group-title="([^"]*)"', s)
            if m:
                mevcut_gruplar.add(m.group(1))

    cikti = []
    yerinde = 0
    atlanan_yeni = []

    # Sadece mevcut grupta olan yeni kanallar eklenecek
    # Grubu dosyada olmayan yeni kanal sona eklenmeyecek, atlanacak
    eklenecek = {}
    for ad, v in yeni_map.items():
        if ad not in mevcut_adlar:
            grup = v[0]
            if grup in mevcut_gruplar:
                eklenecek[ad] = v
            else:
                print(f"[ATLA - GRUP YOK] {ad} grup={grup} - sona eklenmedi")
                atlanan_yeni.append(ad)

    i = 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF"):
            ad = ad_al(s)
            url_index = i + 1
            while url_index < len(satirlar) and satirlar[url_index].startswith("#"):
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
                    m_logo = re.search(r'tvg-logo="([^"]*)"', s)
                    if m_logo and m_logo.group(1):
                        yeni_extinf = yeni_extinf.replace(
                            " group-title=",
                            f' tvg-logo="{m_logo.group(1)}" group-title='
                        )
                cikti.append(yeni_extinf)
                cikti.append(yeni_url)
                yerinde += 1

                # Grup sonuna yeni kayit ekle - sadece grup dosyada varsa
                sonraki_extinf = None
                for j in range(url_index + 1, len(satirlar)):
                    if satirlar[j].startswith("#EXTINF"):
                        sonraki_extinf = satirlar[j]
                        break
                mevcut_grup = re.search(r'group-title="([^"]*)"', s)
                sonraki_grup = re.search(r'group-title="([^"]*)"', sonraki_extinf or "")
                bu_grup = mevcut_grup.group(1) if mevcut_grup else ""
                diger_grup = sonraki_grup.group(1) if sonraki_grup else ""
                if diger_grup != bu_grup:
                    for e_ad in list(eklenecek.keys()):
                        e_grup, e_extinf, e_url = eklenecek[e_ad]
                        if e_grup == bu_grup:
                            cikti.extend([e_extinf, e_url])
                            print("[YENI EKLENDI]", e_ad, f"grup={e_grup}")
                            del eklenecek[e_ad]
            else:
                # Canli bulunamayan mevcut kanal - ESKI SATIRI KORU
                cikti.append(s)
                for ara in satirlar[i + 1:url_index]:
                    cikti.append(ara)
                cikti.append(eski_url)

            i = url_index + 1
        else:
            cikti.append(s)
            i += 1

    # SONA EKLENDI KALDIRILDI - kalan eklenecek varsa atla
    if eklenecek:
        for e_ad in list(eklenecek.keys()):
            print(f"[ATLA - GRUP SONU BULUNAMADI] {e_ad} - sona eklenmedi")

    return cikti, yerinde

# ============================================================
# ANA PROGRAM
# ============================================================

def main():
    print("=" * 60)
    print("MIRTI68 YOUTUBE GUNCELLEME v7")
    print("CANLI > CANLI KONTROL EDILMIS YEDEK")
    print("SON VIDEO YOK / STREAMS YOK")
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

    with open(hedef, encoding="utf-8", errors="replace") as f:
        satirlar = f.read().splitlines()

    eski_toplam = sum(1 for s in satirlar if s.startswith("#EXTINF"))
    print("[OK] M3U:", hedef)
    print("[OK] Eski kanal:", eski_toplam)

    yeni_map = {}
    hata_sayisi = 0

    for sira, k in enumerate(kaynaklar, 1):
        print("\n" + "-" * 55)
        print(f"[KANAL {sira}/{len(kaynaklar)}] {k.get('ad','')}")
        sonuc = kanal_isle(k)
        if not sonuc:
            hata_sayisi += 1
            continue
        ad, grup, extinf, url = sonuc
        yeni_map[ad] = (grup, extinf, url)

    cikti, yerinde = m3u_guncelle(satirlar, yeni_map)

    test_dosya = "ytube_test.m3u"
    with open(test_dosya, "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")
    print("\n[OK] Test dosyasi olusturuldu:", test_dosya)

    yedek_dosya = hedef + ".bak"
    if not os.path.exists(yedek_dosya):
        with open(yedek_dosya, "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + "\n")

    with open(hedef, "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")

    print("\n" + "=" * 60)
    print("MIRTI68 YOUTUBE GUNCELLEME TAMAMLANDI v7")
    print("=" * 60)
    print("[OK] Canli bulunan:", len(yeni_map))
    print("[OK] Yerinde guncellenen:", yerinde)
    print("[OK] Yeni eklenen:", max(0, len(yeni_map) - yerinde))
    print("[OK] Atlanan (canli yok):", hata_sayisi)
    print("[OK] Eski toplam:", eski_toplam)
    print("[OK] Ana dosya:", hedef)
    print("[OK] Yedek:", yedek_dosya)
    print("[OK] Test:", test_dosya)
    print("=" * 60)

    # Secret cookies dosyasini temizle
    if COOKIES == COOKIES_DOSYA and os.path.exists(COOKIES_DOSYA):
        try:
            os.remove(COOKIES_DOSYA)
        except:
            pass

if __name__ == "__main__":
    main()
