# PLAYLIST -> ytube.yml  |  v5 - COKLU DIZI - HER DIZI KENDI TEK GRUBUNDA + BOLUM BOLUM + LOGO OTOMATIK
# v4'teki hatalar duzeltildi:
#  1) watch?v=...&list=... linki yt-dlp'ye tek video gibi gidiyordu -> list= parametresi
#     cekilip https://www.youtube.com/playlist?list=... haline cevriliyor
#  2) Bos URL'li dizi yt-dlp'yi bos argumanla cagirip scripti olduruyordu -> atlaniyor
#  3) Bos liste / hata durumunda sys.exit(1) tum dizileri durduruyordu -> artik
#     o dizi atlanip digerlerine devam ediliyor
#  4) yt-dlp --ignore-errors ile bos entries dondurebiliyor, stdout bos degil ama
#     entries yok -> artik acikca [HATA] yazip stderr'in sonunu gosteriyor
import subprocess, json, os, re, sys
from urllib.parse import urlparse, parse_qs

PLAYLISTLER = [
    {"url": "https://www.youtube.com/watch?v=tH5ynzcNmX8&list=PLbatCnCb-Hze_weXBnf6vz1Dl7T_dXkxo", "dizi": "SUMMER STRİKE 🇰🇷", "grup": ""},
    {"url": https://www.youtube.com/watch?v=uFjQb2OBsvc&list=PLKWWdfdhCEVudzXQuKEpXfB_V4AQP51vs"", "dizi": "BEŞİNCİ BOYUT", "grup": ""},
    {"url": "https://www.youtube.com/watch?v=tE7noRjWE8M&list=PLXp3WQMCTRzKNfZjNnwW-APFDr7TgJrlI", "dizi": "SIRLAR DÜNYASI", "grup": ""},
]
PLAYLIST_URL = ""
DIZI_ADI = ""
GRUP = ""
YTUBE_YML = "ytube.yml"
COOKIES_DOSYA = "/tmp/yt_cookies.txt"

def cookies():
    c = os.environ.get("YT_COOKIES", "").strip()
    if not c: return None
    open(COOKIES_DOSYA, "w", encoding="utf-8").write(c)
    return COOKIES_DOSYA

def normalize_playlist_url(url):
    """watch?v=X&list=PL... -> playlist?list=PL... ; playlist linki aynen kalir."""
    url = (url or "").strip()
    if not url: return ""
    try:
        q = parse_qs(urlparse(url).query)
        lst = q.get("list", [""])[0]
        if lst:
            return f"https://www.youtube.com/playlist?list={lst}"
    except Exception:
        pass
    return url

def logo_sec(e, vid):
    for t in (e.get("thumbnails") or []):
        u = t.get("url", "")
        if u and ("hqdefault" in u or "maxres" in u): return u
    thumbs = e.get("thumbnails") or []
    if thumbs: return thumbs[-1].get("url", "") or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

def temiz_ad(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()

def bir_playlisti_isle(playlist_url_raw, dizi_adi_cfg, grup_cfg):
    playlist_url = normalize_playlist_url(playlist_url_raw)
    if not playlist_url:
        print(f"[ATLA] {dizi_adi_cfg or '?'}: URL bos, atlaniyor. PLAYLISTLER'e playlist linki ekle.")
        return 0
    liste_adi = temiz_ad(dizi_adi_cfg)
    grup = temiz_ad(grup_cfg or f"🔳◆ DİZİ | {liste_adi} ⭕")
    cmd = ["yt-dlp", "--ignore-errors", "--no-warnings", "--flat-playlist", "--dump-single-json"]
    ck = cookies()
    if ck: cmd += ["--cookies", ck]
    cmd += [playlist_url]
    print(f"[LISTE] {playlist_url}")
    try:
        s = subprocess.run(cmd, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        print("[HATA] yt-dlp zaman asimi (600s)"); return 0
    if not s.stdout.strip():
        print("[HATA] Liste bos geldi. Gizli liste mi / YT_COOKIES gerekli mi?")
        print((s.stderr or "")[-2000:])
        print("[IPUCU] Once elle dene: yt-dlp --flat-playlist -J '<playlist-url>' | head -c 500")
        return 0  # v4'teki sys.exit(1) yerine: diger dizilere devam et
    try:
        j = json.loads(s.stdout)
    except json.JSONDecodeError:
        print("[HATA] yt-dlp JSON dondurmedi:"); print(s.stdout[:1000]); print((s.stderr or "")[-2000:]); return 0
    entries = (j or {}).get("entries") or []
    # yt-dlp bazen tek videoyu playlist gibi dondurur (entries yok, _type video)
    if not entries and j.get("_type") == "video" and j.get("id"):
        entries = [j]
        print("[UYARI] Link tek video gibi algilandi, tek entry olarak isleniyor. list= parametresini kontrol et.")
    if not liste_adi:
        liste_adi = temiz_ad(j.get("title") or "YOUTUBE LISTESI")
        grup = temiz_ad(grup_cfg or f"🔳◆ DİZİ | {liste_adi} ⭕")
    print(f"[GRUP] {grup}  |  [BULUNDU] {len(entries)} video")
    if not entries:
        print("[HATA] entries bos. Sebepler: gizli/ozel liste, yas/kisisel cookie istiyor, yt-dlp guncel degil, veya list= yanlis.")
        print((s.stderr or "")[-2000:])
        return 0

    mevcut_idler = set()
    icerik = ""
    if os.path.exists(YTUBE_YML):
        icerik = open(YTUBE_YML, encoding="utf-8", errors="ignore").read()
        mevcut_idler = set(re.findall(r'yedek_id:\s*"?([A-Za-z0-9_-]{11})"?', icerik))
    print(f"[MEVCUT] ytube.yml'de {len(mevcut_idler)} yedek_id var (NOT: kanallarin temsilci videosu da buna dahil)")
    no = 0
    if icerik:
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
