# PLAYLIST -> ytube.yml  |  v4 - COKLU DIZI - HER DIZI KENDI TEK GRUBUNDA + BOLUM BOLUM + LOGO OTOMATIK
# Mantik:
# - Playlist linki verilir, liste basligi = GRUP ADI olur (elle yazmana gerek yok)
# - Butun bolumler TEK GRUBUN icine, liste sirasina gore BÖLÜM 01, 02, 03... diye eklenir
# - Logo: her bolumun KENDI kapak fotosundan otomatik cekilir (elle logo yazilmez)
# - Tekrar calistirirsan ayni bolum 2 kere eklenmez (yedek_id ile kontrol)
# - ytube.yml'ye dogrudan ekler, sonra normal ytube.py calisir
import subprocess, json, os, re, sys

# ============ TEK YERDEN AYAR - BIRDEN FAZLA DIZI OLUR ============
# Her dizi = 1 satir. Her dizi kendi TEK grubuna gider, birbirine karismaz.
# GRUP bos birakirsan otomatik olur: "🔳◆ DİZİ | <DIZI ADI> ⭕"
# Ornek 2. dizi eklemek icin: alttaki listeye bir satir daha ekle.
PLAYLISTLER = [
    {"url": "https://www.youtube.com/watch?v=uFjQb2OBsvc&list=PLKWWdfdhCEVudzXQuKEpXfB_V4AQP51vs", "dizi": "BEŞİNCİ BOYUT", "grup": ""},
    # 2. DIZI
    {"url": "https://www.youtube.com/watch?v=ozf8dcwvruk&list=PLXp3WQMCTRzIkmWCTg1QNNVxO05QWNIjF", "dizi": "SIRLAR DÜNYASI", "grup": ""},
    {"url": "https://www.youtube.com/watch?v=bK66pfIMG9I&list=PLzHJBUqPjm-12Vg4xGa9uLerEh7Lvh6M1", "dizi": "KALP GÖZÜ", "grup": ""},
    # {"url": "https://www.youtube.com/playlist?list=XXXX", "dizi": "UCUNCU DIZI", "grup": "🔳◆ DİZİ | YOUTUBE ⭕"},
]
# Eski tekli ayarlar (geriye uyum icin duruyor, PLAYLISTLER bossa kullanilir):
PLAYLIST_URL = "https://www.youtube.com/watch?v=uFjQb2OBsvc&list=PLKWWdfdhCEVudzXQuKEpXfB_V4AQP51vs"
DIZI_ADI = "BEŞİNCİ BOYUT"
GRUP = ""
YTUBE_YML = "ytube.yml"
COOKIES_DOSYA = "/tmp/yt_cookies.txt"
# ===========================================

def cookies():
    c = os.environ.get("YT_COOKIES", "").strip()
    if not c: return None
    open(COOKIES_DOSYA, "w", encoding="utf-8").write(c)
    return COOKIES_DOSYA

def logo_sec(e, vid):
    # 1) yt-dlp'nin verdigi kapak (en buyuk)  2) yoksa videonun kendi hqdefault'u
    for t in (e.get("thumbnails") or []):
        u = t.get("url", "")
        if u and ("hqdefault" in u or "maxres" in u): return u
    thumbs = e.get("thumbnails") or []
    if thumbs: return thumbs[-1].get("url", "") or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

def temiz_ad(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s

def bir_playlisti_isle(playlist_url, dizi_adi_cfg, grup_cfg):
    PLAYLIST_URL = playlist_url
    DIZI_ADI = dizi_adi_cfg
    GRUP = grup_cfg
    cmd = ["yt-dlp", "--ignore-errors", "--no-warnings", "--flat-playlist", "--dump-single-json"]
    ck = cookies()
    if ck: cmd += ["--cookies", ck]
    cmd += [PLAYLIST_URL]
    print(f"[LISTE] {PLAYLIST_URL}")
    s = subprocess.run(cmd, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    if not s.stdout.strip():
        print("[HATA] Liste bos geldi. Gizli liste mi / YT_COOKIES gerekli mi?"); print(s.stderr[-2000:]); sys.exit(1)
    j = json.loads(s.stdout)
    entries = j.get("entries") or []
    liste_adi = temiz_ad(DIZI_ADI or j.get("title") or "YOUTUBE LISTESI")
    grup = temiz_ad(GRUP or f"🔳◆ DİZİ | {liste_adi} ⭕")  # v3: GRUP bos ise bu format
    print(f"[GRUP] {grup}  |  [BULUNDU] {len(entries)} video")

    # Mevcut ytube.yml'deki yedek_id'ler -> tekrar ekleme
    mevcut_idler = set()
    if os.path.exists(YTUBE_YML):
        mevcut_idler = set(re.findall(r'yedek_id:\s*"?([A-Za-z0-9_-]{11})"?', open(YTUBE_YML, encoding="utf-8", errors="ignore").read()))
    print(f"[MEVCUT] ytube.yml'de {len(mevcut_idler)} video var")

    # Numara: bu dizinin yml'de zaten olan en yuksek BOLUM numarasindan devam et
    # Yoksa BOLUM 01 tekrar yazilip ayni isimli cift kanal olusurdu
    no = 0
    if os.path.exists(YTUBE_YML):
        icerik = open(YTUBE_YML, encoding="utf-8", errors="ignore").read()
        nums = [int(x) for x in re.findall(re.escape(liste_adi) + r"\s+BOLUM\s+(\d+)", icerik)]
        if nums: no = max(nums)
        print(f"[NUMARA] {liste_adi} icin mevcut en yuksek: BOLUM {no:02d}, devam: BOLUM {no+1:02d}")
    yeni = []
    for e in entries:
        if not e: continue
        vid = str(e.get("id") or "")
        baslik = temiz_ad(e.get("title") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid): continue
        if baslik in ("[Private video]", "[Deleted video]", ""): 
            print(f"[ATLA] {vid} gizli/silinmis"); continue
        if vid in mevcut_idler:
            print(f"[VAR] {vid} zaten ekli, atlaniyor"); continue
        no += 1
        mevcut_idler.add(vid)
        ad = f"{liste_adi} BOLUM {no:02d}"
        logo = logo_sec(e, vid)
        yeni.append((ad, logo, vid))
        print(f"[EKLE] {ad} -> {vid} | logo: {logo[:60]}...")

    if not yeni:
        print("[TAMAM] Eklenecek yeni bolum yok."); return 0

    # ytube.yml'nin SONUNA, ayni grubun altina blok halinde ekle
    with open(YTUBE_YML, "a", encoding="utf-8") as f:
        f.write(f"\n    # --- {liste_adi} - PLAYLIST (otomatik) ---\n")
        for ad, logo, vid in yeni:
            f.write(f'    - ad: "{ad}"\n')
            f.write(f'      grup: "{grup}"\n')
            f.write(f'      logo: "{logo}"\n')
            f.write(f'      kanal_id: ""\n')
            f.write(f'      yedek_id: "{vid}"\n')
            f.write(f'      kanal_url: ""\n')
    print(f"[TAMAM] {YTUBE_YML} -> {len(yeni)} bolum eklendi, hepsi TEK GRUP: {grup}")
    return len(yeni)

def main():
    liste = PLAYLISTLER or [{"url": PLAYLIST_URL, "dizi": DIZI_ADI, "grup": GRUP}]
    toplam = 0
    for i, p in enumerate(liste, 1):
        print(f"\n========== DIZI {i}/{len(liste)}: {p.get('dizi') or 'playlist adi'} ==========")
        toplam += bir_playlisti_isle(p.get("url", ""), p.get("dizi", ""), p.get("grup", ""))
    print(f"\n[TAMAM] TOPLAM {toplam} bolum eklendi, {len(liste)} dizi islemi bitti.")


if __name__ == "__main__":
    main()
