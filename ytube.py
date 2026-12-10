# MIRTI68 YOUTUBE TEST v7.7 - SADECE TEST, ANA M3U'YA DOKUNMAZ
import subprocess, json, re, os, sys
try:
    import yaml
except ImportError:
    print("[HATA] pip install pyyaml"); sys.exit(1)

YAML_DOSYA = "ytube.yml"
TEST_DOSYA = "ytube_test.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
COOKIES_DOSYA = "/tmp/yt_cookies.txt"
TIMEOUT = 45
CLIENTS = ["web_embedded", "tv_embedded", "android", "web"]

def cookies_hazirla():
    cookies = os.environ.get("YT_COOKIES", "").strip()
    if not cookies:
        print("[COOKIES] Bos - cerezsiz deneniyor"); return None
    print(f"[COOKIES] Geldi, uzunluk={len(cookies)}")
    if len(cookies) < 8000:
        print("[UYARI] Cookies cok kisa! Tam Netscape dosyasini kopyala, yoksa BOT BLOK yersin")
    with open(COOKIES_DOSYA, "w", encoding="utf-8") as f:
        f.write(cookies)
    return COOKIES_DOSYA
COOKIES = cookies_hazirla()

def yt_dlp_json(url, client="web_embedded"):
    cmd = ["yt-dlp", "--ignore-errors", "--no-warnings", "--no-cache-dir", "--skip-download", "--dump-single-json"]
    if COOKIES: cmd += ["--cookies", COOKIES]
    cmd += ["--extractor-args", f"youtube:player_client={client}", url]
    try:
        s = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, encoding="utf-8", errors="replace")
        if s.stdout.strip(): return json.loads(s.stdout)
        print("[YT-DLP HATA]", s.stderr.strip()[-300:])
    except Exception as e: print("[HATA]", e)
    return None

def gecerli_id(v):
    return bool(v and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(v)))

def main():
    print("=== YOUTUBE TEST MODU - ANA M3U'YA DOKUNULMUYOR ===")
    with open(YAML_DOSYA, encoding="utf-8") as f:
        veri = yaml.safe_load(f)
    kaynaklar = veri.get("kaynaklar", [])
    print(f"[OK] Kaynak: {len(kaynaklar)}")

    cikti = ["#EXTM3U"]
    for k in kaynaklar:
        ad = k.get("ad","").strip()
        grup = k.get("grup","TEST").strip()
        logo = k.get("logo","").strip()
        kanal_url = str(k.get("kanal_url","") or "").strip()
        yedek = str(k.get("yedek_id","") or "").strip()
        video_id = None
        mod = ""
        # 1. CANLI DENE
        if kanal_url:
            print(f"\n[CANLI-ARA] {ad} -> {kanal_url}")
            for client in CLIENTS:
                j = yt_dlp_json(kanal_url + "/live", client)
                if j and gecerli_id(j.get("id")) and (j.get("is_live") is True or str(j.get("live_status"))=="is_live"):
                    video_id = j.get("id"); mod = "CANLI"; print(f"[CANLI] {video_id} client={client}"); break
        # 2. YEDEK
        if not video_id and gecerli_id(yedek):
            video_id = yedek; mod = "YEDEK"; print(f"[YEDEK] {ad} -> {video_id}")
        if not video_id:
            print(f"[ATLA] {ad}"); continue
        # TEST dosyasina yaz - GRUP YML'den direkt alinir, M3U ile karsilastirma YOK
        cikti.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} [{mod}]')
        cikti.append(WORKER_BASE + video_id)

    with open(TEST_DOSYA, "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")
    print(f"\n[TAMAM] {TEST_DOSYA} yazildi, toplam: {len(cikti)//2} kanal")
    print("[BILGI] mirtitv68.m3u'ya DOKUNULMADI")

if __name__ == "__main__":
    main()
