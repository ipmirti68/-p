# ytube.py - MIRTI68 YTUBE GUNCELLEME
# Mantik: canli varsa canli, yoksa son video, yoksa yedek_id (testli)
# Ayni ad varsa YERINDE guncelle, yoksa gruba ekle. Duplicate YOK.
import subprocess, json, re, os, sys
try:
    import yaml
except Exception:
    print("[HATA] pyyaml yok: pip install pyyaml")
    sys.exit(1)

YAML_DOSYA = "ytube.yml"
HEDEF_DOSYALAR = ["mirti68.m3u", "mirtitv68.m3u", "mirtitv.m3u"]
WORKER_BASE = "https://mirti68.alwaysdata.net/yt1/"

def yt_dlp_json(url, extra=None):
    cmd = ["yt-dlp", "--skip-download", "--no-warnings", "--no-cache-dir", "-J", url]
    if extra:
        cmd += extra
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if out.stdout.strip():
            return json.loads(out.stdout)
    except Exception as e:
        print(f"[yt-dlp hata] {url} -> {e}")
    return None

def canli_bul(kaynak):
    j = yt_dlp_json(f"{kaynak.rstrip('/')}/live")
    if j and j.get("is_live"):
        return j.get("id")
    j = yt_dlp_json(f"{kaynak.rstrip('/')}/streams")
    if j and j.get("entries"):
        for e in j["entries"]:
            if e and e.get("is_live"):
                return e.get("id")
    return None

def son_video_bul(kaynak):
    j = yt_dlp_json(f"{kaynak.rstrip('/')}/videos", ["--flat-playlist", "--playlist-end", "1"])
    if j and j.get("entries"):
        e = j["entries"][0]
        if e and e.get("id"):
            return e["id"]
    return None

def video_calisiyor_mu(video_id):
    if not video_id or len(video_id) != 11:
        return False
    j = yt_dlp_json(f"https://www.youtube.com/watch?v={video_id}")
    if not j:
        return False
    if j.get("is_live"):
        return True
    if j.get("formats"):
        return True
    if j.get("title"):
        return True
    return False

def m3u_url_yap(video_id):
    return f"{WORKER_BASE}{video_id}.m3u8"

def ad_al(extinf_satiri):
    # #EXTINF:-1 ... ,AD kısmı
    if "," in extinf_satiri:
        return extinf_satiri.rsplit(",", 1)[-1].strip()
    return ""

def main():
    print("MIRTI68 - YTUBE GUNCELLEME v4 - YERINDE GUNCELLEME")
    print("=" * 55)
    with open(YAML_DOSYA, encoding="utf-8") as f:
        veri = yaml.safe_load(f) or {}
    kaynaklar = veri.get("kaynaklar", [])
    print(f"[OK] Okunan kaynak: {len(kaynaklar)}")

    hedef = None
    for d in HEDEF_DOSYALAR:
        if os.path.exists(d):
            hedef = d
            break
    if not hedef:
        print(f"[HATA] Hedef bulunamadi: {HEDEF_DOSYALAR}")
        return

    satirlar = open(hedef, encoding="utf-8", errors="ignore").read().splitlines()
    eski_toplam = sum(1 for s in satirlar if s.startswith("#EXTINF"))
    print(f"[OK] Eski toplam kayit: {eski_toplam}")

    # Yeni bulunacaklar: ad -> (grup, extinf, url)
    yeni_map = {}
    for k in kaynaklar:
        ad = str(k.get("ad", "")).strip()
        grup = str(k.get("grup", "")).strip()
        logo = str(k.get("logo", "") or "").strip()
        kanal_id = str(k.get("kanal_id", "") or "").strip()
        kanal_url = str(k.get("kanal_url", "") or "").strip()
        yedek = str(k.get("yedek_id", "") or "").strip()

        if kanal_id and not kanal_id.startswith("UC") and len(kanal_id) == 11 and not yedek:
            yedek = kanal_id
            kanal_id = ""
        if kanal_id.startswith("UCxxx"):
            kanal_id = ""

        kaynak = kanal_url or (f"https://www.youtube.com/channel/{kanal_id}" if kanal_id else "")
        video_id = None
        mod = ""

        # 1. Canli
        if kaynak:
            _canli = canli_bul(kaynak)
            if _canli and video_calisiyor_mu(_canli):
                video_id = _canli
                mod = "CANLI"
            elif _canli:
                print(f"[OLU-CANLI] {ad} -> canli bulundu ama acilmiyor: {_canli}")

        # 2. Son video - yedek eski ise buradan yeni ID gelir
        if not video_id and kaynak:
            son_video = son_video_bul(kaynak)
            if son_video:
                if son_video == yedek:
                    if video_calisiyor_mu(son_video):
                        video_id = son_video
                        mod = "YEDEK"
                        print(f"[YEDEK] {ad} -> canli yok, yedek guncel: {yedek}")
                else:
                    if video_calisiyor_mu(son_video):
                        video_id = son_video
                        mod = "YENI"
                        print(f"[YENI] {ad} -> yedek eski ({yedek}) yeni bulundu: {son_video}")
                    else:
                        print(f"[OLU-SON] {ad} -> son video olu, yedege bakilacak: {son_video}")

        # 3. Yedek - sadece hicbirsey bulunamazsa, testli
        if not video_id and yedek:
            if video_calisiyor_mu(yedek):
                video_id = yedek
                mod = "YEDEK"
                print(f"[YEDEK] {ad} -> canli yok son video yok, yedek saglam: {yedek}")
            else:
                print(f"[OLU-YEDEK] {ad} -> yedek olu, eklenmiyor: {yedek}")

        if not video_id:
            print(f"[HATA] {ad} -> canli yok / yedek olu / son video yok - BOS EKLENMEDI")
            print(f"[ATLA] {ad}")
            continue

        print(f"[{mod}] {ad} -> {video_id} (yedek: {yedek})")
        logo_kisim = f' tvg-logo="{logo}"' if logo else ""
        extinf = f'#EXTINF:-1{logo_kisim} group-title="{grup}",{ad}'
        yeni_map[ad] = (grup, extinf, m3u_url_yap(video_id))

    # --- YERINDE GUNCELLE + YENI EKLE ---
    # Mevcut adlari bul
    mevcut_adlar = set()
    for s in satirlar:
        if s.startswith("#EXTINF"):
            mevcut_adlar.add(ad_al(s))

    cikti = []
    yerinde = 0
    eklenecek = {ad: v for ad, v in yeni_map.items() if ad not in mevcut_adlar}

    i = 0
    while i < len(satirlar):
        s = satirlar[i]
        # EXTINF + URL ikilisi
        if s.startswith("#EXTINF") and i + 1 < len(satirlar):
            ad = ad_al(s)
            url_satiri = satirlar[i + 1]
            if ad in yeni_map:
                grup, yeni_extinf, yeni_url = yeni_map[ad]
                # Grup degisti ise extinf'i de guncelle, logo bos ise eski logoyu koru
                if 'tvg-logo=""' in yeni_extinf or 'tvg-logo' not in yeni_extinf:
                    # Eski logoyu koru
                    m_logo = re.search(r'tvg-logo="([^"]*)"', s)
                    if m_logo and m_logo.group(1):
                        yeni_extinf = yeni_extinf.replace(' group-title=', f' tvg-logo="{m_logo.group(1)}" group-title=')
                cikti.append(yeni_extinf)
                cikti.append(yeni_url)
                yerinde += 1
                # Bu grubun sonu ise, bu gruba ait yeni kanallari buraya ekle
                # Sonraki EXTINF grubunu bul
                sonraki_grup = None
                for j in range(i + 2, len(satirlar)):
                    if satirlar[j].startswith("#EXTINF"):
                        m2 = re.search(r'group-title="([^"]*)"', satirlar[j])
                        sonraki_grup = m2.group(1) if m2 else ""
                        break
                grup_match = re.search(r'group-title="([^"]*)"', s)
                bu_grup = grup_match.group(1) if grup_match else ""
                if sonraki_grup != bu_grup:
                    # Bu gruba eklenecek yeni kanal var mi?
                    for e_ad in list(eklenecek.keys()):
                        e_grup, e_extinf, e_url = eklenecek[e_ad]
                        if e_grup == bu_grup:
                            cikti.append(e_extinf)
                            cikti.append(e_url)
                            print(f"[YENI-EKLE] {e_ad} -> {bu_grup} icine eklendi")
                            del eklenecek[e_ad]
            else:
                # Diger kanallara dokunma
                cikti.append(s)
                cikti.append(url_satiri)
            i += 2
            continue
        else:
            cikti.append(s)
            i += 1

    # Hicbir grubu bulunamayan yeni kanallar sona
    for e_ad, (e_grup, e_extinf, e_url) in eklenecek.items():
        print(f"[BILGI] Grup yok, sona eklendi: {e_grup} - {e_ad}")
        cikti.append(e_extinf)
        cikti.append(e_url)

    # ONCE TESTE YAZ, SONRA ANA DOSYAYA YAZ
    with open("ytube_test.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")
    with open(hedef, "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")

    print("=" * 55)
    print("       YTUBE GUNCELLENDI")
    print("=" * 55)
    print(f"[OK] Yerinde guncellenen: {yerinde}")
    print(f"[OK] Yeni eklenen: {len(yeni_map) - yerinde}")
    print(f"[OK] Korunan diger kayit: {eski_toplam - yerinde}")
    print(f"[OK] Ana dosya: {hedef}")
    print(f"[OK] Test dosyasi: ytube_test.m3u")

if __name__ == "__main__":
    main()
