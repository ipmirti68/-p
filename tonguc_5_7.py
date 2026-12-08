import subprocess, json, re

WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="
LOGO = "https://yt3.googleusercontent.com/ytc/AIdro_k_example=s176-c-k-c0x00ffffff-no-rj"

# Bunlar listeye girmesin
ATLA = ["SHORTS", "POMODORO", "TONGUCAKADEMI", "SANA ÖZEL DERS PROGRAMI"]

KANALLAR = [
    {
        "kisi": "OMER ADNAN",
        "sinif": "5",
        "kanal": "https://www.youtube.com/@tonguc5/playlists",
        "hedef_test": "tonguc5_omer_test.m3u",
        "hedef": "tonguc5_omer.m3u",
        "grup_on": "🟦◆ TONGUC 5 - OMER ADNAN",
    },
    {
        "kisi": "IKRA NAZLI",
        "sinif": "7",
        "kanal": "https://www.youtube.com/@tonguc7/playlists",
        "hedef_test": "tonguc7_ikra_test.m3u",
        "hedef": "tonguc7_ikra.m3u",
        "grup_on": "🩷◆ TONGUC 7 - IKRA NAZLI",
    },
]

def grup_bul(baslik, grup_on):
    b = baslik.upper()
    if "MAT" in b:
        ders = "MATEMATIK"
    elif "TURK" in b or "TÜRK" in b:
        ders = "TURKCE"
    elif "FEN" in b:
        ders = "FEN"
    elif "SOSYAL" in b:
        ders = "SOSYAL"
    elif "ING" in b or "ENGLISH" in b:
        ders = "INGILIZCE"
    elif "DIN" in b:
        ders = "DIN"
    else:
        ders = "DIGER"
    return f"{grup_on} - {ders} ⭕"

def ad_temizle(ad):
    ad = ad.upper()
    ad = re.sub(r"[^A-Z0-9ÇĞİÖŞÜ ]", " ", ad)
    ad = re.sub(r"\s+", " ", ad).strip()
    if not ad.endswith("⭕▶"):
        ad += " ⭕▶"
    return ad

def yt_dlp_json(url):
    # stderr DEVNULL = WARNING lar ekrana basılmaz, log temiz olur
    cmd = ["yt-dlp", "--flat-playlist", "-J", "--skip-download", "--no-warnings", url]
    out = subprocess.check_output(cmd, text=True, timeout=120, stderr=subprocess.DEVNULL)
    return json.loads(out)

def bir_kanal_yap(cfg):
    print(f"\n=== {cfg['kisi']} - {cfg['sinif']}. SINIF ===")
    data = yt_dlp_json(cfg["kanal"])
    satirlar = ['#EXTM3U x-tvg-url=""', ""]
    gorulen_pl = set()
    gorulen_id = set()
    gorulen_ad = set()
    say = 0
    for pl in data.get("entries", []) or []:
        pl_id = pl.get("id")
        pl_baslik = pl.get("title", "TONGUC")
        if not pl_id or pl_id in gorulen_pl:
            continue
        gorulen_pl.add(pl_id)

        ad_ham = ad_temizle(pl_baslik)
        if any(a in ad_ham for a in ATLA):
            print("ATLANDI, istenmeyen:", ad_ham)
            continue
        if ad_ham in gorulen_ad:
            print("ATLANDI, tekrar ad:", ad_ham)
            continue

        try:
            pl_data = yt_dlp_json(f"https://www.youtube.com/playlist?list={pl_id}")
            ilk = next((v.get("id") for v in pl_data.get("entries", []) or [] if v and v.get("id")), None)
            if not ilk:
                print("ATLANDI, video yok:", pl_baslik)
                continue
        except Exception as e:
            print("ATLANDI:", pl_baslik, e)
            continue

        if ilk in gorulen_id:
            print("ATLANDI, tekrar video:", ad_ham, ilk)
            continue

        gorulen_ad.add(ad_ham)
        gorulen_id.add(ilk)
        grup = grup_bul(pl_baslik, cfg["grup_on"])
        satirlar.append(f'#EXTINF:-1 tvg-logo="{LOGO}" group-title="{grup}",{ad_ham}')
        satirlar.append(f"{WORKER_BASE}{ilk}")
        satirlar.append("")
        say += 1
        print("EKLENDI:", ad_ham)
    open(cfg["hedef_test"], "w", encoding="utf-8").write("\n".join(satirlar))
    open(cfg["hedef"], "w", encoding="utf-8").write("\n".join(satirlar))
    print(f"BITTI: {cfg['hedef']} - {say} konu")

def main():
    for cfg in KANALLAR:
        bir_kanal_yap(cfg)

if __name__ == "__main__":
    main()
