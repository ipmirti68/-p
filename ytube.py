# ============================================================
# MIRTI68 YOUTUBE GUNCELLEME v7.4
# CANLI > YEDEK
# YEDEK: yt-dlp blok yerse ATLA MA, YEDEGE GUVEN
# GRUP ADINA DOKUNMA - M3U'DEKI GRUP KORUNUR
# YAML GIRINTI BOZUKSA BILE MANUEL OKUR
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
HEDEF_DOSYALAR = ["mirti68.m3u", "mirtitv68.m3u", "mirtitv.m3u"]
WORKER_BASE = "https://mirti68.alwaysdata.net/yt1/"
COOKIES_DOSYA = "/tmp/yt_cookies.txt"
TIMEOUT = 45
CLIENTS = ["web_embedded", "tv_embedded", "android", "web"]

# False = yt-dlp blok yerse yedeği yine kullan (TAVSIYE EDILEN)
# True = yt-dlp onaylamazsa atla
YEDEK_DOGRULA = False

def cookies_hazirla():
    cookies = os.environ.get("YT_COOKIES", "").strip()
    if not cookies:
        print("[COOKIES] Secret bos - cerezsiz deneniyor")
        if os.path.exists("cookies.txt"):
            return "cookies.txt"
        return None
    print(f"[COOKIES] Secret geldi, uzunluk={len(cookies)}")
    try:
        with open(COOKIES_DOSYA, "w", encoding="utf-8") as f:
            f.write(cookies)
        return COOKIES_DOSYA
    except Exception as e:
        print("[COOKIES HATA]", e)
        return None

COOKIES = cookies_hazirla()

def grup_norm(s):
    s = str(s or "").lower()
    s = re.sub(r"[^a-z0-9çğıöşü]", "", s)
    return s

def deger_temizle(v):
    v = str(v or "").strip()
    if v.startswith("- "):
        v = v[2:].strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        v = v[1:-1]
    elif len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        v = v[1:-1]
    return v.strip()

def yaml_manuel_oku(path):
    kaynaklar = []
    mevcut = None
    with open(path, encoding="utf-8") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#"):
                continue
            if satir.startswith("kaynaklar:"):
                continue
            m_yeni = re.match(r"^-+\s*ad\s*:\s*(.*)$", satir)
            if m_yeni:
                if mevcut:
                    kaynaklar.append(mevcut)
                mevcut = {"ad": "", "grup": "", "logo": "", "kanal_id": "", "yedek_id": "", "kanal_url": ""}
                mevcut["ad"] = deger_temizle(m_yeni.group(1))
                continue
            m = re.match(r"^([a-z_]+)\s*:\s*(.*)$", satir)
            if m and mevcut is not None:
                anahtar = m.group(1).strip()
                if anahtar in mevcut:
                    mevcut[anahtar] = deger_temizle(m.group(2))
    if mevcut:
        kaynaklar.append(mevcut)
    return {"kaynaklar": kaynaklar}

def yaml_oku(path):
    try:
        with open(path, encoding="utf-8") as f:
            veri = yaml.safe_load(f) or {}
        if isinstance(veri, dict) and isinstance(veri.get("kaynaklar"), list) and veri.get("kaynaklar"):
            print("[YAML OK] normal okundu:", len(veri["kaynaklar"]))
            return veri
        raise ValueError("bos / hatali yapi")
    except Exception as e:
        print("[YAML UYARI] normal okuma basarisiz, manuel okunuyor:", str(e)[:120])
        veri = yaml_manuel_oku(path)
        print("[YAML OK] manuel okundu:", len(veri["kaynaklar"]))
        return veri

def yt_dlp_json(url, client="web_embedded", extra=None, timeout=TIMEOUT):
    cmd = ["yt-dlp", "--ignore-errors", "--no-warnings", "--no-cache-dir", "--skip-download", "--dump-single-json", "--no-simulate"]
    if COOKIES and os.path.exists(COOKIES):
        cmd += ["--cookies", COOKIES]
    cmd += ["--extractor-args", f"youtube:player_client={client}"]
    if extra:
        cmd += extra
    cmd.append(url)
    try:
        sonuc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        if sonuc.stdout.strip():
            try:
                return json.loads(sonuc.stdout)
            except json.JSONDecodeError:
                print("[JSON HATA]", url)
        hata = sonuc.stderr.strip()
        if hata:
            if "Sign in to confirm" in hata or "bot" in hata.lower():
                print(f"[BOT KONTROL] client={client} url={url}")
            else:
                print("[YT-DLP]", hata[-400:])
        else:
            print(f"[YT-DLP BOS CEVAP] client={client} url={url}")
    except subprocess.TimeoutExpired:
        print("[TIMEOUT]", url, client)
    except Exception as e:
        print("[HATA]", url, str(e))
    return None

def gecerli_id(video_id):
    if not video_id:
        return False
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", str(video_id)))

def canli_durum(j):
    if not isinstance(j, dict):
        return False
    durum = str(j.get("live_status") or "").lower()
    return j.get("is_live") is True or durum == "is_live"

def video_var_mi(video_id):
    if not YEDEK_DOGRULA:
        print(f"[YEDEK GUVEN MODU] {video_id} - yt-dlp dogrulamasi atlandi, direkt kullaniliyor")
        return True
    if not gecerli_id(video_id):
        return False
    hic_cevap = False
    for client in CLIENTS:
        j = yt_dlp_json("https://www.youtube.com/watch?v=" + video_id, client=client, timeout=35)
        if j:
            hic_cevap = True
            if j.get("id") == video_id:
                print(f"[YEDEK VAR] {video_id} client={client} live_status={j.get('live_status')}")
                return True
    if not hic_cevap:
        print(f"[BOT BLOK - YEDEGE GUVENILIYOR] {video_id}")
        return True
    print(f"[YEDEK YOK / SILINMIS] {video_id}")
    return False

def canli_bul(kaynak):
    kaynak = kaynak.rstrip("/")
    print("[CANLI-ARA]", kaynak)
    for client in CLIENTS:
        print(f"[CANLI DENE] client={client}")
        j = yt_dlp_json(kaynak + "/live", client=client, timeout=TIMEOUT)
        if not j:
            continue
        video_id = j.get("id")
        if gecerli_id(video_id) and canli_durum(j):
            print("[CANLI BULUNDU]", video_id, f"client={client}")
            return video_id
        else:
            print(f"[CANLI DEGIL] client={client} id={video_id} live_status={j.get('live_status')}")
    print("[CANLI YOK / BOT BLOK]", kaynak)
    return None

def m3u_url_yap(video_id):
    return WORKER_BASE.rstrip("/") + "/" + video_id + ".m3u8"

def ad_al(extinf_satiri):
    if "," in extinf_satiri:
        return extinf_satiri.rsplit(",", 1)[-1].strip()
    return ""

def kaynak_hazirla(kanal_url, kanal_id):
    if kanal_url:
        return kanal_url.rstrip("/")
    if kanal_id.startswith("UC") and len(kanal_id) == 24:
        return "https://www.youtube.com/channel/" + kanal_id
    return ""

def kanal_isle(k):
    ad = str(k.get("ad", "")).strip()
    grup = str(k.get("grup", "")).strip()
    logo = str(k.get("logo", "") or "").strip()
    kanal_id = str(k.get("kanal_id", "") or "").strip()
    kanal_url = str(k.get("kanal_url", "") or "").strip()
    yedek = str(k.get("yedek_id", "") or "").strip()
    if gecerli_id(kanal_id) and not kanal_id.startswith("UC"):
        if not yedek:
            yedek = kanal_id
        kanal_id = ""
    if kanal_id.startswith("UCxxx"):
        kanal_id = ""
    kaynak = kaynak_hazirla(kanal_url, kanal_id)
    video_id = None
    mod = ""
    if kaynak:
        video_id = canli_bul(kaynak)
        if video_id:
            mod = "CANLI"
    if not video_id and gecerli_id(yedek):
        print(f"[YEDEK KONTROL] {ad} -> {yedek}")
        if video_var_mi(yedek):
            video_id = yedek
            mod = "YEDEK"
    if not video_id:
        print(f"[ATLA - CANLI / YEDEK YOK] {ad} - eklenmedi, mevcut satir degistirilmedi")
        return None
    print(f"[{mod}] {ad} -> {video_id} (yedek: {yedek or '-'})")
    return ad, grup, logo, m3u_url_yap(video_id)

def m3u_guncelle(satirlar, yeni_map):
    mevcut_adlar = set()
    norm_grup_map = {}
    for s in satirlar:
        if s.startswith("#EXTINF"):
            mevcut_adlar.add(ad_al(s))
            m = re.search(r'group-title="([^"]*)"', s)
            if m:
                norm_grup_map.setdefault(grup_norm(m.group(1)), m.group(1))
    cikti = []
    yerinde = 0
    eklenecek = {}
    for ad, v in yeni_map.items():
        if ad not in mevcut_adlar:
            yaml_grup = v[0]
            gercek_grup = norm_grup_map.get(grup_norm(yaml_grup))
            if gercek_grup:
                eklenecek[ad] = (gercek_grup, v[1], v[2])
            else:
                print(f"[ATLA - GRUP YOK] {ad} grup={yaml_grup} - sona eklenmedi")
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
                yaml_grup, yaml_logo, yeni_url = yeni_map[ad]
                m_grup = re.search(r'group-title="([^"]*)"', s)
                mevcut_grup = m_grup.group(1) if m_grup else yaml_grup
                if yaml_logo:
                    logo_kisim = f' tvg-logo="{yaml_logo}"'
                else:
                    m_logo = re.search(r'tvg-logo="([^"]*)"', s)
                    logo_kisim = f' tvg-logo="{m_logo.group(1)}"' if m_logo and m_logo.group(1) else ""
                yeni_extinf = f'#EXTINF:-1{logo_kisim} group-title="{mevcut_grup}",{ad}'
                cikti.append(yeni_extinf)
                cikti.append(yeni_url)
                yerinde += 1
                sonraki_extinf = None
                for j in range(url_index + 1, len(satirlar)):
                    if satirlar[j].startswith("#EXTINF"):
                        sonraki_extinf = satirlar[j]
                        break
                sonraki_grup_m = re.search(r'group-title="([^"]*)"', sonraki_extinf or "")
                diger_grup = sonraki_grup_m.group(1) if sonraki_grup_m else ""
                if diger_grup != mevcut_grup:
                    for e_ad in list(eklenecek.keys()):
                        e_grup, e_logo, e_url = eklenecek[e_ad]
                        if e_grup == mevcut_grup:
                            e_logo_kisim = f' tvg-logo="{e_logo}"' if e_logo else ""
                            e_extinf = f'#EXTINF:-1{e_logo_kisim} group-title="{e_grup}",{e_ad}'
                            cikti.extend([e_extinf, e_url])
                            print("[YENI EKLENDI]", e_ad, f"grup={e_grup}")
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
    if eklenecek:
        for e_ad in list(eklenecek.keys()):
            print(f"[ATLA - GRUP SONU BULUNAMADI] {e_ad} - sona eklenmedi")
    return cikti, yerinde

def main():
    print("=" * 60)
    print("MIRTI68 YOUTUBE GUNCELLEME v7.4")
    print("CANLI > YEDEK (YEDEK GUVEN MODU)")
    print("GRUP ADINA DOKUNMA - M3U GRUBU KORUNUR")
    print("=" * 60)
    if not os.path.exists(YAML_DOSYA):
        print("[HATA] ytube.yml bulunamadi")
        return
    veri = yaml_oku(YAML_DOSYA)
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
        ad, grup, logo, url = sonuc
        yeni_map[ad] = (grup, logo, url)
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
    print("MIRTI68 YOUTUBE GUNCELLEME TAMAMLANDI v7.4")
    print("=" * 60)
    print("[OK] Canli / Yedek bulunan:", len(yeni_map))
    print("[OK] Yerinde guncellenen:", yerinde)
    print("[OK] Yeni eklenen:", max(0, len(yeni_map) - yerinde))
    print("[OK] Atlanan:", hata_sayisi)
    print("[OK] Eski toplam:", eski_toplam)
    print("[OK] Ana dosya:", hedef)
    print("[OK] Yedek:", yedek_dosya)
    print("[OK] Test:", test_dosya)
    print("=" * 60)
    if COOKIES == COOKIES_DOSYA and os.path.exists(COOKIES_DOSYA):
        try:
            os.remove(COOKIES_DOSYA)
        except:
            pass

if __name__ == "__main__":
    main()
