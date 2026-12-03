# ytube.py - MIRTI68 YTUBE GUNCELLEME
# Mantik: canli varsa canli, yoksa yedek_id, yedek de yoksa kanalın EN SON videosu
# Boylece "canli yok yedek yok -> ATLA" kalmaz, 6 kanal da bos kalmaz.
# YAML: ytube.yml  - dikey, tirnakli, kaynak_grup yok, ad/grup/logo/kanal_id/yedek_id var
import subprocess, json, re, os, sys
try:
    import yaml
except Exception:
    print("[HATA] pyyaml yok: pip install pyyaml")
    sys.exit(1)

YAML_DOSYA = "ytube.yml"
HEDEF_DOSYALAR = ["mirti68.m3u", "mirtitv68.m3u", "mirtitv.m3u"]
WORKER_BASE = "https://mirti68.alwaysdata.net/yt1/"
# Eski worker: https://yt.alenkara.workers.dev/YouTube.php?ID=

def yt_dlp_json(url, extra=None):
    cmd = ["yt-dlp", "--skip-download", "--no-warnings", "--no-cache-dir", "--rm-cache-dir", "-J", url]
    if extra:
        cmd += extra
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if out.stdout.strip():
            return json.loads(out.stdout)
    except Exception as e:
        print(f"[yt-dlp hata] {url} -> {e}")
    return None

def canli_bul(kanal_url_veya_id):
    # kanal_url (@handle / channel/...) veya UC... id - ikisi de olur
    base = kanal_url_veya_id
    if base.startswith("UC") and len(base) > 20:
        base = f"https://www.youtube.com/channel/{base}"
    j = yt_dlp_json(f"{base.rstrip('/')}/live")
    if j and j.get("is_live"):
        return j.get("id")
    # Alternatif: /streams
    j = yt_dlp_json(f"{base.rstrip('/')}/streams")
    if j and j.get("entries"):
        for e in j["entries"]:
            if e and e.get("is_live"):
                return e.get("id")
    return None

def son_video_bul(kanal_url_veya_id):
    base = kanal_url_veya_id
    if base.startswith("UC") and len(base) > 20:
        base = f"https://www.youtube.com/channel/{base}"
    j = yt_dlp_json(f"{base.rstrip('/')}/videos", ["--flat-playlist", "--playlist-end", "1"])
    if j and j.get("entries"):
        e = j["entries"][0]
        if e and e.get("id"):
            return e["id"]
    # @handle ile dene
    return None


def video_calisiyor_mu(video_id):
    # yedek ID gercekten aciliyor mu? yt-dlp ile format var mi bak
    if not video_id or len(video_id) != 11:
        return False
    j = yt_dlp_json(f"https://www.youtube.com/watch?v={video_id}")
    if not j:
        return False
    # canli veya normal video, ama format yoksa olu
    if j.get("is_live"):
        return True
    formats = j.get("formats") or []
    if formats:
        return True
    # bazi videolarda formats bos ama title varsa calisiyor say
    if j.get("title"):
        return True
    return False

def m3u_url_yap(video_id):
    return f"{WORKER_BASE}{video_id}.m3u8"

def main():
    print("MIRTI68 - YTUBE GUNCELLEME v3 - YEDEK TESTLI - BOS EKLEME YOK")
    print("=" * 55)
    import pathlib as _pl
    _yp = _pl.Path(YAML_DOSYA).resolve()
    print(f"[YAML] Okunan dosya: {_yp}")
    try:
        from datetime import datetime as _dt
        print(f"[YAML] Son degisiklik: {_dt.fromtimestamp(_yp.stat().st_mtime).strftime('%d.%m.%Y %H:%M:%S')}")
    except Exception:
        pass
    with open(YAML_DOSYA, encoding="utf-8") as f:
        veri = yaml.safe_load(f) or {}
    kaynaklar = veri.get("kaynaklar", [])
    print(f"[OK] Okunan kaynak: {len(kaynaklar)}")
    # Hedef dosyayi bul
    hedef = None
    for d in HEDEF_DOSYALAR:
        if os.path.exists(d):
            hedef = d
            break
    if not hedef:
        print(f"[HATA] Hedef bulunamadi: {HEDEF_DOSYALAR}")
        return
    satirlar = open(hedef, encoding="utf-8", errors="ignore").read().splitlines()
    # Mevcut kayitlari koru - sira, EPG, logo bozulmasin
    eski_toplam = sum(1 for s in satirlar if s.startswith("#EXTINF"))
    print(f"[OK] Eski toplam kayit: {eski_toplam}")
    yeni_bloklar = []  # (grup, extinf, url)
    for k in kaynaklar:
        ad = str(k.get("ad", "")).strip()
        grup = str(k.get("grup", "")).strip()
        logo = str(k.get("logo", "") or "").strip()
        kanal_id = str(k.get("kanal_id", "") or "").strip()
        kanal_url = str(k.get("kanal_url", "") or "").strip()
        yedek = str(k.get("yedek_id", "") or "").strip()
        # kanal_id'ye yanlislikla video ID yazilmissa (11 karakter, UC ile baslamiyor) -> yedek say
        if kanal_id and not kanal_id.startswith("UC") and len(kanal_id) == 11 and not yedek:
            yedek = kanal_id
            kanal_id = ""
        if kanal_id.startswith("UCxxx"):
            kanal_id = ""
        # Arama kaynagi: once kanal_url, yoksa kanal_id
        kaynak = kanal_url or (f"https://www.youtube.com/channel/{kanal_id}" if kanal_id else "")
        video_id = None
        mod = ""
        # 1. Canli dene - kanal_url varsa ondan, yoksa kanal_id'den
        if kaynak:
            _canli = canli_bul(kaynak)
            if _canli and video_calisiyor_mu(_canli):
                video_id = _canli
                mod = "CANLI"
            elif _canli:
                print(f"[OLU-CANLI] {ad} -> canli bulundu ama acilmiyor: {_canli}")
        # 2. YENI ONCELIK: Son video - yedek eski kalmissa yeni ID buradan gelir
        # ONEMLI: Yedek ID test edilmeden eklenmeyecek - olu yedek = bos kanal demek
        # Eski mantikta yedek once bakiliyordu, yedek eski ise yeni ID hic aranmiyordu.
        # Simdi once kanalın en son videosuna bakiyoruz, yedek sadece hicbirsey bulunamazsa kullaniliyor.
        son_video = None
        if kaynak:
            son_video = son_video_bul(kaynak)
            if son_video and son_video != yedek:
                if video_calisiyor_mu(son_video):
                    video_id = son_video
                    mod = "YENI"
                    print(f"[YENI] {ad} -> yedek eski ({yedek}) yeni bulundu: {son_video}")
                else:
                    print(f"[OLU-SON] {ad} -> son video olu, yedege bakilacak: {son_video}")
            elif son_video and son_video == yedek:
                video_id = son_video
                mod = "YEDEK"
                print(f"[YEDEK] {ad} -> canli yok, yedek guncel: {yedek}")
        # 3. Son video da yoksa yedek kullan - AMA once yedek saglam mi test et
        if not video_id and yedek:
            if video_calisiyor_mu(yedek):
                video_id = yedek
                mod = "YEDEK"
                print(f"[YEDEK] {ad} -> canli yok son video yok, yedek saglam: {yedek}")
            else:
                print(f"[OLU-YEDEK] {ad} -> yedek olu, eklenmiyor: {yedek} (bos kanal olusmasin diye atlandi)")
                yedek = ""  # olu yedegi sifirla, asagida ATLA'ya dussun
            if video_id:
                mod = "SON-VIDEO"
                print(f"[SON-VIDEO] {ad} -> canli yok yedek yok, son video kullanildi: {video_id}")
        if not video_id:
            print(f"[HATA] {ad} -> canli yok / yedek olu / son video yok - BOS EKLENMEDI")
            print(f"[ATLA] {ad}")
            print(f"  -> Cozum: ytube.yml icinde bu kanalin kanal_id dogru mu kontrol et, veya yedek_id elle yaz")
            continue
        if mod == "CANLI":
            print(f"[CANLI] {ad} -> {video_id} (yedek: {yedek})")
        # Logo bos ise oEmbed ile cekmeye calisma - burada bos birak, mevcut logo korunur
        logo_kisim = f' tvg-logo="{logo}"' if logo else ""
        extinf = f'#EXTINF:-1{logo_kisim} group-title="{grup}",{ad}'
        yeni_bloklar.append((grup, extinf, m3u_url_yap(video_id)))
    # Gruplara ekle - mevcut gruplarin icine, yoksa sona
    # Basit ve guvenli: mevcut dosyayi aynen koru, yeni bloklari grup altina ekle
    # Grup yoksa sona ekle
    cikti = []
    eklendi_gruplar = set()
    # Mevcut satirlari aynen yaz, her grubun sonuna yeni kanallari ekle
    # Bunun icin once grup -> blok haritasi
    from collections import defaultdict
    grup_blok = defaultdict(list)
    for g, extinf, url in yeni_bloklar:
        grup_blok[g].append((extinf, url))
    i = 0
    yerinde = 0
    while i < len(satirlar):
        s = satirlar[i]
        cikti.append(s)
        if s.startswith("#EXTINF"):
            # URL satirini da ekle
            if i + 1 < len(satirlar):
                cikti.append(satirlar[i+1])
                i += 1
            # Bu grubun sonu mu? Bir sonraki EXTINF farkli grupsa buraya ekle
            # Basitlestir: grup sonu tespiti icin bir sonraki EXTINF'e bak
            # Eger bir sonraki satir farkli grup veya dosya sonu ise ekle
            grup_match = re.search(r'group-title="([^"]*)"', s)
            grup = grup_match.group(1) if grup_match else ""
            # Sonraki EXTINF grubunu bul
            sonraki_grup = None
            for j in range(i+1, len(satirlar)):
                if satirlar[j].startswith("#EXTINF"):
                    m2 = re.search(r'group-title="([^"]*)"', satirlar[j])
                    sonraki_grup = m2.group(1) if m2 else ""
                    break
            if grup in grup_blok and grup not in eklendi_gruplar and sonraki_grup != grup:
                for extinf, url in grup_blok[grup]:
                    cikti.append(extinf)
                    cikti.append(url)
                eklendi_gruplar.add(grup)
                print(f"[OK] Gruba eklendi: {grup} -> {len(grup_blok[grup])} kanal")
        i += 1
    # Hic eklenemeyen gruplar sona
    for g, bloklar in grup_blok.items():
        if g not in eklendi_gruplar:
            print(f"[BILGI] Grup yok, sona eklendi: {g}")
            for extinf, url in bloklar:
                cikti.append(extinf)
                cikti.append(url)
    # ONCE TESTE YAZ
    with open("ytube_test.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")
    print("=" * 55)
    print("       YTUBE GUNCELLENDI")
    print("=" * 55)
    print(f"[OK] Yerinde guncellenen: {yerinde}")
    print(f"[OK] Korunan diger kayit: {eski_toplam}")
    print(f"[OK] Toplam yeni blok: {len(yeni_bloklar)}")
    print(f"[OK] EPG basliklari: KORUNDU")
    print(f"[OK] Diger gruplar: KORUNDU")
    print(f"[OK] Worker: mirti68.alwaysdata.net")
    print(f"[OK] Ana dosya: {hedef}")
    print(f"[OK] Test dosyasi: ytube_test.m3u - once bunu dene, sorun yoksa {hedef} ile degistir")

if __name__ == "__main__":
    main()
