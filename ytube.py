# MIRTI68 YOUTUBE v12.1 - COKLU GRUP + BASA SABITLEME + TVG-ID YOUTUBE
# Kural:
# - Grup varsa -> o grubun SONUNA ekle
# - Grup yoksa -> YENI GRUP olarak dosya sonuna ekle
# - sira: "bas" olan kanal -> o grubun BASINA
# - tvg-id: her YouTube kanalına tvg-id="youtube.xxx" yazılır
#   EPG bunu görünce [YouTube] + uyarı yazar. Grup bakılmaz.
# v12: Kanal adinin sonuna [CANLI]/[YEDEK] YAZILMAZ.
import subprocess, json, re, os, shutil, datetime
from collections import OrderedDict

YAML_DOSYA = "ytube.yml"
ANA_M3U = "mirti68.m3u"
WORKER_BASE = "https://mirti68.alwaysdata.net/ytube/test_hls.php?ID="
COOKIES_DOSYA = "/tmp/yt_cookies.txt"
TIMEOUT = 45
CLIENTS = ["web_embedded", "tv_embedded", "android", "web"]
ESKI_GRUPLAR = {"TEST - YOUTUBE", "⏹ RADYO | YOUTUBE  ▶⭕"}
GRUP_DUZELT = {"🔳◆ DİZİ | YOUTUBE DİZİ ⭕": "🔳◆ DİZİ | YOUTUBE ⭕"}

def cookies_hazirla():
    cookies = os.environ.get("YT_COOKIES", "").strip()
    if not cookies:
        print("[COOKIES] Bos"); return None
    if len(cookies) < 8000: print("[UYARI] Cookies kisa, BOT BLOK yiyebilirsin")
    with open(COOKIES_DOSYA, "w", encoding="utf-8") as f: f.write(cookies)
    return COOKIES_DOSYA
COOKIES = cookies_hazirla()

def yt_dlp_json(url, client="web_embedded"):
    cmd = ["yt-dlp","--ignore-errors","--no-warnings","--no-cache-dir","--skip-download","--dump-single-json"]
    if COOKIES: cmd += ["--cookies", COOKIES]
    cmd += ["--extractor-args", f"youtube:player_client={client}", url]
    try:
        s = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, encoding="utf-8", errors="replace")
        if s.stdout.strip(): return json.loads(s.stdout)
    except Exception as e: print("[HATA]", e)
    return None

def gecerli_id(v): return bool(v and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(v)))

# YENI - tvg-id üret: " 【entity-TRT SPOR¦canonical_name=TRT SPOR】" -> "youtube.trtspor"
def youtube_tvg_id(ad):
    s = str(ad or "").strip().lower()
    ceviri = {"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "i̇": "i"}
    for eski, yeni in ceviri.items():
        s = s.replace(eski, yeni)
    s = re.sub(r"[^a-z0-9]", "", s)
    if not s:
        s = "kanal"
    return f"youtube.{s}"

def yaml_oku():
    try:
        import yaml
        with open(YAML_DOSYA, encoding="utf-8") as f: veri = yaml.safe_load(f)
        if veri and veri.get("kaynaklar"):
            print(f"[YAML OK] PyYAML: {len(veri['kaynaklar'])}"); return veri["kaynaklar"]
    except Exception as e: print(f"[YAML UYARI] Manuel okunuyor: {e}")
    kaynaklar, mevcut = [], None
    with open(YAML_DOSYA, encoding="utf-8", errors="ignore") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#") or satir.startswith("kaynaklar:"): continue
            if satir.startswith("- ad:"):
                if mevcut: kaynaklar.append(mevcut)
                mevcut = {"ad":"","grup":"","logo":"","kanal_id":"","yedek_id":"","kanal_url":"","sira":""}
                mevcut["ad"] = satir.split(":",1)[1].strip().strip('"').strip("'"); continue
            if mevcut and ":" in satir:
                k,v = satir.split(":",1); k=k.strip()
                if k in mevcut: mevcut[k]=v.strip().strip('"').strip("'")
    if mevcut: kaynaklar.append(mevcut)
    print(f"[YAML OK] Manuel: {len(kaynaklar)}"); return kaynaklar

def grup_norm(g):
    return re.sub(r"\s+", " ", str(g or "")).strip()

def grup_adi(s):
    m=re.search(r'group-title="([^"]*)"', s); return m.group(1) if m else ""
def kanal_adi(s):
    ad=s.rsplit(",",1)[-1].strip(); return re.sub(r"\s*\[(CANLI|YEDEK)\]\s*$","",ad).strip()

def main():
    print("=== YOUTUBE v12.1 - ANA M3U KORUNUYOR + TVG-ID YOUTUBE ===")
    if not os.path.exists(ANA_M3U):
        print(f"[HATA] {ANA_M3U} bulunamadi!"); return
    yedek_ad=f"{ANA_M3U}.bak.{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy2(ANA_M3U, yedek_ad); print(f"[YEDEK] {yedek_ad}")
    kaynaklar=yaml_oku()

    # 1) Canli/Yedek coz, AD -> (grup, extinf, url, sira)
    yeni_map=OrderedDict()
    for k in kaynaklar:
        ad=str(k.get("ad","")).strip()
        grup=grup_norm(k.get("grup","") or "") or "⏹ RADYO | YOUTUBE  ▶⭕"
        logo=str(k.get("logo","") or "").strip()
        kanal_url=str(k.get("kanal_url","") or "").strip()
        yedek=str(k.get("yedek_id","") or "").strip()
        sira=str(k.get("sira","") or "").strip().lower()
        video_id,mod=None,""
        if kanal_url:
            print(f"\n[CANLI-ARA] {ad} [{grup}] sira={sira or 'son'}")
            for client in CLIENTS:
                j=yt_dlp_json(kanal_url+"/live", client)
                if j and gecerli_id(j.get("id")) and (j.get("is_live") is True or str(j.get("live_status"))=="is_live"):
                    video_id,mod=j.get("id"),"CANLI"; print(f"[CANLI] {video_id}"); break
        if not video_id and gecerli_id(yedek):
            video_id,mod=yedek,"YEDEK"; print(f"[YEDEK] {ad} -> {video_id}")
        if not video_id: print(f"[ATLA] {ad}"); continue
        # YENI: tvg-id="youtube.xxx" eklendi
        tvg_id = youtube_tvg_id(ad)
        extinf=f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-logo="{logo}" group-title="{grup}",{ad}'
        print(f"[TVG-ID] {ad} -> {tvg_id}")
        yeni_map[ad.upper()]=(grup,extinf,WORKER_BASE+video_id+"&type=master",sira)

    with open(ANA_M3U, encoding="utf-8", errors="ignore") as f:
        satirlar=[s.rstrip("\n") for s in f]

    # 0) ESKI [YEDEK]/[CANLI] yazilarini temizle
    for i,ss in enumerate(satirlar):
        if ss.startswith("#EXTINF"):
            yeni=re.sub(r"\s*\[(CANLI|YEDEK)\]\s*$", "", ss)
            if yeni!=ss:
                satirlar[i]=yeni
                print(f"[AD TEMIZLE] {ss.rsplit(',',1)[-1]} -> {yeni.rsplit(',',1)[-1]}")

    # 0b) ESKI YouTube kanallarına tvg-id yoksa ekle - EPG uyarısı için lazım
    # Bu kısım ytube.yml'de olmayan ama listede olan eski YouTube kanallarını da düzeltir
    # Sadece grupta YOUTUBE yazan veya ⭕ olan satırlara bakar, normal kanala dokunmaz
    for i,ss in enumerate(satirlar):
        if ss.startswith("#EXTINF") and 'tvg-id=' not in ss:
            g = grup_adi(ss)
            if "YOUTUBE" in g.upper() or "⭕" in ss:
                ad = kanal_adi(ss)
                tvg_id = youtube_tvg_id(ad)
                satirlar[i] = ss.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-id="{tvg_id}"', 1)
                print(f"[TVG-ID EKLE] {ad} -> {tvg_id}")

    # 1a) Ana listedeki grup isimlerini normalize et
    for i,ss in enumerate(satirlar):
        m=re.search(r'group-title="([^"]*)"', ss)
        if m and grup_norm(m.group(1)) != m.group(1):
            satirlar[i]=ss.replace(f'group-title="{m.group(1)}"', f'group-title="{grup_norm(m.group(1))}"')
            print(f"[GRUP DUZELT] '{m.group(1)}' -> '{grup_norm(m.group(1))}'")

    # 1b) Ana listede kalmis ESKI grup ismini yeni isme cevir
    for i,ss in enumerate(satirlar):
        for eski,yeni in GRUP_DUZELT.items():
            if eski in ss: satirlar[i]=ss.replace(eski,yeni)

    # 2) MEVCUT kanallar: once guncelle, sonra sira=bas olanlari grubun basina TASI
    mevcut_adlar=set()
    for i,s in enumerate(satirlar):
        if s.startswith("#EXTINF"):
            ad=kanal_adi(s).upper()
            if ad in yeni_map:
                mevcut_adlar.add(ad)
                grup,extinf,url,sira=yeni_map[ad]
                satirlar[i]=extinf
                if i+1 < len(satirlar) and not satirlar[i+1].startswith("#"): satirlar[i+1]=url
    print(f"[GUNCELLE] {len(mevcut_adlar)} kanal guncellendi")

    # Basa tasi
    for ad,(grup,extinf,url,sira) in reversed(list(yeni_map.items())):
        if sira!="bas" or ad not in mevcut_adlar: continue
        idx=None
        for i,s in enumerate(satirlar):
            if s.startswith("#EXTINF") and kanal_adi(s).upper()==ad: idx=i; break
        if idx is None: continue
        ilk=None
        for j,x in enumerate(satirlar):
            if x.startswith("#EXTINF") and grup_norm(grup_adi(x))==grup_norm(grup): ilk=j; break
        if ilk is None or ilk==idx: continue
        blok=[satirlar[idx]]
        if idx+1 < len(satirlar) and not satirlar[idx+1].startswith("#"): blok.append(satirlar[idx+1])
        del satirlar[idx:idx+len(blok)]
        ilk=None
        for j,x in enumerate(satirlar):
            if x.startswith("#EXTINF") and grup_norm(grup_adi(x))==grup_norm(grup): ilk=j; break
        satirlar[ilk:ilk]=blok
        print(f"[BASA TASI] {ad} -> {grup} grubunun basi")

    # 3) YENI kanallar
    gruplu=OrderedDict()
    for ad,(grup,extinf,url,sira) in yeni_map.items():
        if ad not in mevcut_adlar:
            d=gruplu.setdefault(grup,{"bas":[],"son":[]})
            d["bas" if sira=="bas" else "son"].append((extinf,url))

    for grup, d in reversed(list(gruplu.items())):
        if d["son"]:
            eklenecek=[]
            for extinf,url in d["son"]: eklenecek.extend([extinf,url])
            son_index=None
            for i,s in enumerate(satirlar):
                if s.startswith("#EXTINF") and grup_norm(grup_adi(s))==grup_norm(grup):
                    if i+1 < len(satirlar) and not satirlar[i+1].startswith("#"): son_index=i+1
            if son_index is not None:
                satirlar[son_index+1:son_index+1]=eklenecek
                print(f"[EKLE] {grup} -> sonuna {len(d['son'])} kanal")
            else:
                if satirlar and satirlar[-1].strip()!="": satirlar.append("")
                satirlar.extend(eklenecek)
                print(f"[YENI GRUP] {grup} -> sonuna {len(d['son'])} kanal ile acildi")
        if d["bas"]:
            eklenecek=[]
            for extinf,url in d["bas"]: eklenecek.extend([extinf,url])
            ilk=None
            for i,s in enumerate(satirlar):
                if s.startswith("#EXTINF") and grup_norm(grup_adi(s))==grup_norm(grup): ilk=i; break
            if ilk is not None:
                satirlar[ilk:ilk]=eklenecek
                print(f"[EKLE] {grup} -> BASINA {len(d['bas'])} kanal")
            else:
                if satirlar and satirlar[-1].strip()!="": satirlar.append("")
                satirlar.extend(eklenecek)
                print(f"[YENI GRUP] {grup} -> basina {len(d['bas'])} kanal ile acildi")

    with open(ANA_M3U,"w",encoding="utf-8") as f: f.write("\n".join(satirlar)+"\n")
    print(f"\n[TAMAM] {ANA_M3U} | guncellenen: {len(mevcut_adlar)} | eklenen: {sum(len(v['bas'])+len(v['son']) for v in gruplu.values())}")

if __name__=="__main__": main()
