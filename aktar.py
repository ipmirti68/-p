# MIRTI68 - TEK AKTARICI - TAM DUZELTILMIS HALI
import re, os, shutil, urllib.request, urllib.error, socket
HEDEF_DOSYA = "mirti68.m3u"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
TIMEOUT = 30

AKTARIMLAR = [  


    {
        "kaynak_url": "https://raw.githubusercontent.com/GitLatte/patr0n/refs/heads/site/lists/power-sinema.m3u",
        "kaynak_gruplar": ["IMDb Top Rated","YERLI FILM","KEMAL SUNAL","KORKU","WESTERN","YeniEklenenler","2026","2025","2023 2024","2021 2022","2019 2020","2017 2018","2015 2016","2013 2014","2011 2012","2001 2010"],
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": False, "sinema_modu": True,
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/kimbumuratyavuz/capcanli/refs/heads/main/dizi.m3u",
        "kaynak_gruplar": ["Squid Game", "Hotel Del Luna", "Vincenzo", "Itaewon Class", "Queen Of Tears", "The Glory", "All Of Us Sre Dead", "Lovely Runner", "Weak Hero", "Bloodhounds", "Reply 1988", "Crash Landing On You", "My Mister", "its okay to not be okay"],
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": False, "sinema_modu": True,
    },

    {
        "kaynak_url": "https://raw.githubusercontent.com/k33n26/iptv/refs/heads/master/Bizimkiler.m3u",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - BİZİMKİLER ⭕",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSOdXZq_Nhr9o2T0jCuAVUFTe0RSywkjW0Anq8sCZjM9A&s=10",
        "ek_kod": "⭕",
        "grup_onek": False,
    },
    {
        "kaynak_url": "http://mekantv56.win/get.php?username=akifalioglu33&password=33akifalioglu&type=m3u_plus&output=ts",
        "kaynak_grup": "TR | DISNEY+",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - DİSNEY ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": False,
    },

    {
        "kaynak_url": "",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": True,
    },

   {
        "kaynak_url": "http://190502.tomtv.eu/get.php?username=GokmenS947&password=5rr53m3b8c&type=m3u_plus&output=ts",
        "kaynak_grup": "GUNCEL DiZiLER SON BOLUM",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - GÜNCEL  ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },


 {
        "kaynak_url": "http://mekantv56.win/get.php?username=akifalioglu33&password=33akifalioglu&type=m3u_plus&output=ts",
        "kaynak_grup": "TR | TOD",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - TOD ⭕",
        "hedef_logo": "",
        "ek_kod": "",
    }, 
     {
        "kaynak_url": "https://raw.githubusercontent.com/ipmirti68/-ptv-/refs/heads/main/tum_icerikler.m3u",
        "kaynak_grup": "TOOD",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - TOD  ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
{
        "kaynak_url": "https://raw.githubusercontent.com/ipmirti68/-ptv-/refs/heads/main/tum_icerikler.m3u",
        "kaynak_grup": "YERLİ DİJİTAL",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - NETFLİX  ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    
    {
        "kaynak_url": "http://190502.tomtv.eu:80/get.php?username=MustafaozdemR7808&password=z189b8mv2r&type=m3u_plus&output=ts",
        "kaynak_grup": "SONVIZYON FILMLER",
        "aranacak": "",
        "hedef_grup": "🟪◆ FİLİM - GÜNCEL ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "http://mekantv56.win/get.php?username=akifalioglu33&password=33akifalioglu&type=m3u_plus&output=ts",
        "kaynak_grup": "TR | 7/24 DIZI",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - 7/24  ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕ᴴᴰ",
    },
 {
        "kaynak_url": "https://raw.githubusercontent.com/ipmirti68/-ptv-/refs/heads/main/tum_icerikler.m3u",
        "kaynak_grup": "TABII",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - TABİİ  ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },

   {
        "kaynak_url": "http://mekantv56.win/get.php?username=akifalioglu33&password=33akifalioglu&type=m3u_plus&output=ts",
        "kaynak_grup": "TR | TABii",
        "aranacak": "",
        "hedef_grup": "🟪◆ DİZİ - TABİİ  ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },



     {
        "kaynak_url": "https://raw.githubusercontent.com/kadirsener1/livetv/cbb795920a991c5d694b5ba9740336e30d29604b/tv247tr.m3u",
        "kaynak_grup": "Belgesel",
        "aranacak": "",
        "hedef_grup": "🟫◆  BELGESEL 🏔️",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/BELGESEL-final-temiz.png",
        "ek_kod": "⭕",
        "grup_onek": False,
    },

       {
        "kaynak_url": "https://raw.githubusercontent.com/ipmirti68/-ptv-/refs/heads/main/tum_icerikler.m3u",
        "kaynak_grup": "",
        "aranacak": "BeIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRyOjSNmGvHsSqb0bZRlvwpCjP_27zhV32BvpzprXe8Pg&s=10",
        "ek_kod": "t⭕",
    },
    
      {
        "kaynak_url": "https://raw.githubusercontent.com/smtv62/kralbozguncu/refs/heads/main/kral.m3u",
        "kaynak_grup": "",
        "aranacak": "BeIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 🖥",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRyOjSNmGvHsSqb0bZRlvwpCjP_27zhV32BvpzprXe8Pg&s=10",
        "ek_kod": "1️⃣⭕",
    },
  {
        "kaynak_url": "https://raw.githubusercontent.com/panorea744/stawerlo/refs/heads/main/DeaTHLesS-Botiptv.m3u",
        "kaynak_grup": "renconnect",
        "aranacak": "beIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 🖥",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "2️⃣⭕",
    },

  {
        "kaynak_url": "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/mahsun.m3u",
        "kaynak_grup": "",
        "aranacak": "beIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 🖥",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "3️⃣⭕",
    },
   
    {
        "kaynak_url": "http://1066.7382164.xyz/get.php?username=MusabeY.Sunx&password=Bx8Pq@Sd.y4z&type=m3u_plus&output=ts",
        "kaynak_grup": "TR ☀️ BEIN SPORTS",
        "aranacak": "beIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "0️⃣⭕",
    },
    {
        "kaynak_url": "http://31.43.191.142:8880/get.php?username=191703089055131&password=01703089055686&type=m3u_plus&output=ts",
        "kaynak_grup": "TR | SPORT",
        "aranacak": "beIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "1️⃣⭕",
    },
    {
        "kaynak_url": "http://ruzgarplayer.site:8080/get.php?username=KH6Rn39q4WpL&password=bnzSVts6Lner&type=m3u_plus&output=ts",
        "kaynak_grup": "⫸TR SUPER LİG 1⫷",
        "aranacak": "beIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "2️⃣⭕",
    },
    {
        "kaynak_url": "http://190502.tomtv.eu/get.php?username=GokmenS947&password=5rr53m3b8c&type=m3u_plus&output=ts",
        "kaynak_grup": "TR-SPOR",
        "aranacak": "beIN SPORTS",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "3️⃣⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/kadirsener1/livetv/dc73a3a52d0d5be4ba926d7b40a759fb9d5777a3/tv247tr.m3u",
        "kaynak_grup": "Spor Vavoo",
        "aranacak": "beIN SPORTS",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "4️⃣⭕",
    },
    {
        "kaynak_url": "https://ekmek82.shop/get.php?username=adnan678&password=uBjabktvQP&type=m3u_plus&output=ts",
        "kaynak_grup": "TR • BeIN SPORTS",
        "aranacak": "beIN SPORTS",
        "hedef_grup": "🟩◆  beIN SPORTS 📡⭕",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "5️⃣⭕",
    },

        {
        "kaynak_url": "https://raw.githubusercontent.com/abdcev/lists/refs/heads/main/ad.m3u",
        "kaynak_grup": "",
        "aranacak": "beIN SPORTS",
        "hedef_grup": "🟩◆  beIN SPORTS 🖥",
        "hedef_logo": "",
        "ek_kod": "4️⃣⭕",
    },
{
        "kaynak_url": "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/Atv1.m3u",
        "kaynak_grup": "Ulusal",
        "aranacak": "",
        "hedef_grup": "🟨◆ ULUSALᴾᴿᴱᴹᴵᵁᴹ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "kaynak_epg": "http://epg.one/epg2.xml.gz"

    },
    
        {
        "kaynak_url": "https://raw.githubusercontent.com/abdcev/lists/refs/heads/main/ad.m3u",
        "kaynak_grup": "",
        "aranacak": "trt1, star tv, kanal d, show tv, atv, now, kanal 7, tv 8",
        "hedef_grup": "🟨◆ ULUSALᵁᴴᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },

     {
        "kaynak_url": "http://1066.7382164.xyz/get.php?username=MusabeY.Sunx&password=Bx8Pq@Sd.y4z&type=m3u_plus&output=ts",
        "kaynak_grup": "TR ☀️ ULUSAL",
        "aranacak": "trt1, star tv, kanal d, show tv, atv, now, kanal 7, tv 8",
        "hedef_grup": "🟨◆ ULUSAL⁺ᴴᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
  
    {
        "kaynak_url": "http://mekantv56.win/get.php?username=akifalioglu33&password=33akifalioglu&type=m3u_plus&output=ts",
        "kaynak_grup": "TR | UHD",
        "aranacak": "trt1, star tv, kanal d, show tv, atv, now, beyaz tv, fx, kanal 7, tv 8",
        "hedef_grup": "🟨◆ ULUSALᴴᴰ⁺⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
  
    {
        "kaynak_url": "https://raw.githubusercontent.com/smtv62/smtv/refs/heads/main/turkce.m3u",
        "kaynak_grup": "",
        "aranacak": "trt 1, atv, show tv, kanal d, star, now, kanal 7, tv 8, trt1",
        "hedef_grup": "🟨◆ ULUSALᴴᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/Kral-Turk/Kral-Turk-TV/refs/heads/main/TURK_TV.m3u_plus",
        "kaynak_grup": "TR ULUSAL-UHD",
        "aranacak": "trt1, atv, show tv,kanal d, star tv, now, kanal 7, tv8",
        "hedef_grup": "🟨◆ ULUSALᶠᴴᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
{
        "kaynak_url": "https://raw.githubusercontent.com/kadirsener1/livetv/cbb795920a991c5d694b5ba9740336e30d29604b/tv247tr.m3u",
        "kaynak_grup": "Ulusal",
        "aranacak": "trt 1, atv, show tv, kanal d, star, now, kanal 7, tv 8, trt1",
        "hedef_grup": "🟨◆ ULUSALˢᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": False,
    },

    
    {
        "kaynak_url": "https://raw.githubusercontent.com/mzabidin80/OTT_Navigator_Indonesia_Korea_China_Movies.m3u/refs/heads/main/OTT_Navigator_V2_Indonesia_Korea_China_Movies_Knowledge.m3u",
        "kaynak_gruplar": ["🇰🇷 Korea | Drama","🇰🇷 Korea | Education","🇰🇷 Korea | Knowledge","🇰🇷 Korea | Movies","🇰🇷 Korea | Music"],
        "aranacak": "",
        "hedef_grup": "🟨◆ YABANCI 🇰🇷⭕",
        "hedef_logo": "https://upload.wikimedia.org/wikipedia/commons/0/09/Flag_of_South_Korea.svg",
        "ek_kod": "⭕",
    },
  
 
    {
        "kaynak_url": "https://raw.githubusercontent.com/PRoDi79/Deneme/refs/heads/main/ibb_cams.m3u",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🟥🔹 CANLI KAMERA 📹",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
]

def normalize(s):
    s = (s or "").lower().strip()
    cevir = {"ı":"i","İ":"i","i":"i","ö":"o","Ö":"o","ü":"u","Ü":"u","ç":"c","Ç":"c","ğ":"g","Ğ":"g","ş":"s","Ş":"s"}
    s = "".join(cevir.get(c,c) for c in s)
    s = s.replace("|"," ").replace("-"," ").replace("_"," ")
    s = re.sub(r"\s+"," ",s).strip()
    return s

SINEMA_WANTED_RAW = ["IMDb Top Rated","YERLI FILM","KEMAL SUNAL","KORKU","WESTERN","YeniEklenenler","2026","2025","2023 2024","2021 2022","2019 2020","2017 2018","2015 2016","2013 2014","2011 2012","2001 2010"]
def norm_sinema(s):
    return re.sub(r'[^a-z0-9çğıöşü]+','',(s or "").lower())
SINEMA_WANTED = {norm_sinema(x): x for x in SINEMA_WANTED_RAW}
SINEMA_EXCLUDED = ["adam sandler","clint eastwood","sylvester stallone","jackie chan","nicolas cage","steven seagal","jason statham","seri","dizi","series","sezon","season","episode","bölüm","bolum","s01e","s02e","s03e"]
def sinema_excluded(text):
    t = " " + re.sub(r'[^a-z0-9çğıöşü]+',' ',(text or "").lower()) + " "
    compact = (text or "").lower().replace(" ","")
    for w in SINEMA_EXCLUDED:
        if w in ("s01e","s02e","s03e"):
            if w in compact: return True
        else:
            nw = re.sub(r'[^a-z0-9çğıöşü]+',' ',w.lower()).strip()
            if f" {nw} " in t: return True
    return False
def sinema_fix_url(url):
    url = (url or "").strip().replace("?.mp4","").replace("?ext=.mp4","")
    if "vixolity.com/vs/" in url and url.endswith(".mp4"): url = url[:-4]
    return url

def grup_bul(rec):
    for l in rec:
        if l.startswith("#EXTINF:"):
            m = re.search(r'group-title="([^"]*)"', l)
            return m.group(1) if m else ""
    return ""
def kanal_adi(rec):
    for l in rec:
        if l.startswith("#EXTINF:"):
            ad = l.rsplit(",",1)[-1].strip()
            if 'tvg-name="' in ad or 'group-title="' in ad or ('"' in ad and 'tvg-' in ad):
                m = re.search(r'tvg-name="([^"]*)"', ad)
                if m: return m.group(1).strip()
                ad = re.sub(r'.*group-title="[^"]*",','',ad).strip()
                ad = ad.split('"')[-1].strip()
            return ad
    return ""
def temiz_isim(ad):
    ad = (ad or "").lower().strip()
    for e in ["⭕ atom","⭕","atom"]:
        if ad.endswith(e): ad = ad[:-len(e)].strip()
    ad = re.split(r'\s*-\s*\d+\.?\s*bölüm', ad)[0]
    ad = re.split(r'\s*-\s*\d+\.?\s*bolum', ad)[0]
    ad = re.split(r'\s*-\s*\d{4}-\d{2}-\d{2}', ad)[0]
    return ad.strip().rstrip("-").strip()
def grup_baslangici(g):
    g = (g or "").strip()
    if not g: return ""
    if "◆" in g: return g[:g.find("◆")+1].strip()
    return g.split()[0] if g.split() else ""
def grup_eslesiyor_mu(a,b):
    if not b: return True
    if not normalize(a): return False
    return normalize(a)==normalize(b)

def oku_m3u(p):
    if p.startswith("http"):
        req = urllib.request.Request(p, headers={"User-Agent":USER_AGENT,"Accept":"*/*","Connection":"close"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r: metin = r.read().decode("utf-8-sig", errors="ignore")
    else:
        if not os.path.exists(p): raise FileNotFoundError(p)
        with open(p,"rb") as f: metin = f.read().decode("utf-8-sig", errors="ignore")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()
    birlesik = []
    for line in satirlar:
        s = line.strip()
        if not s:
            continue
        if birlesik and birlesik[-1].startswith("#EXTINF:") and not s.startswith("#EXTINF:") and not s.startswith("http") and not s.startswith("#"):
            birlesik[-1] += " " + s
            continue
        birlesik.append(s)
    satirlar = birlesik
    ilk = next((i for i,s in enumerate(satirlar) if s.startswith("#EXTINF:")), len(satirlar))
    baslik, govde = satirlar[:ilk], satirlar[ilk:]
    records, cur = [], []
    for line in govde:
        if line.startswith("#EXTINF:") and cur: records.append(cur); cur=[]
        cur.append(line)
    if cur: records.append(cur)
    return baslik, records, newline, "utf-8"

def hedefe_uyarla(rec,cfg):
    yeni_rec = list(rec)
    idx = next((i for i,x in enumerate(yeni_rec) if x.startswith("#EXTINF:")), None)
    if idx is None: return yeni_rec
    extinf = yeni_rec[idx]
    m = re.match(r"#EXTINF:(-?\d+)", extinf); sure = m.group(1) if m else "-1"
    ad = extinf.rsplit(",",1)[-1].strip() if "," in extinf else ""
    if 'tvg-name="' in ad:
        mm = re.search(r'tvg-name="([^"]*)"', ad)
        if mm: ad = mm.group(1).strip()
    oz = {}
    for k,v in re.findall(r'([a-zA-Z0-9_\-]+)="([^"]*)"', extinf): oz[k]=v
    if cfg.get("sinema_modu"):
        _g = grup_bul(rec).strip()
        _clean = SINEMA_WANTED.get(norm_sinema(_g), _g)
        _clean = re.sub(r"\s+"," ",_clean).strip()
        if "FILM" not in _clean.upper(): _clean = f"FILM - {_clean}"
        cfg = dict(cfg); cfg["hedef_grup"] = f"🟪◆ {_clean} ⭕"; cfg["_sinema_tvg_type"]=True
    if cfg.get("grup_onek"):
        _g = grup_bul(rec).strip()
        if _g and not ad.lower().startswith(_g.lower()): ad = f"{_g} - {ad}"
    if cfg.get("hedef_grup"): oz["group-title"]=cfg["hedef_grup"]
    logo = cfg.get("hedef_logo","")
    if logo: oz["tvg-logo"]=logo
    ek = (cfg.get("ek_kod") or "").strip()
    if ek and "=" not in ek and not ad.endswith(ek) and ek not in ad: ad = f"{ad} {ek}"
    if "tvg-name" in oz: oz["tvg-name"]=ad
    if cfg.get("_sinema_tvg_type"): oz["tvg-type"]="movie"
    oz_str = " ".join(f'{k}="{v}"' for k,v in oz.items())
    yeni_rec[idx] = f"#EXTINF:{sure} {oz_str},{ad}"
    if cfg.get("sinema_modu"):
        for i,l in enumerate(yeni_rec):
            if l.strip().startswith(("http://","https://")): yeni_rec[i]=sinema_fix_url(l.strip())
    return yeni_rec

# --- FINAL: aranacak_parcala ---
def aranacak_parcala(raw):
    s = (raw or "").strip()
    if not s: return []
    s_low = s.lower()
    # TR: on eki varsa at, Mahsun tarafinda "TR:beIN Sports" -> "beIN Sports"
    s_low = re.sub(r"\btr\s*:\s*", "", s_low)
    # kanal 7. tv 8 -> kanal 7, tv 8
    s_low = s_low.replace("kanal 7. tv", "kanal 7, tv")
    s_low = s_low.replace("kanal 7.tv", "kanal 7, tv")
    for ik in ["kanal d","kanal 7","show tv","star tv","beyaz tv","tv 8","tv 8.5","a2 tv","trt 1","bein sports","bein sport","s sport"]:
        if ik in s_low: s_low = s_low.replace(ik, ik.replace(" ","_"))
    if any(x in s_low for x in [",",";","|","\n"]):
        par = re.split(r"[,;|\n]+", s_low)
    else:
        par = [s_low]
    out = []
    for p in par:
        p = normalize(p.strip().replace("_"," "))
        if p:
            p = p.replace("sports","sport")
            # aranacak tarafinda da tr: kalmissa temizle
            p = re.sub(r"^tr[:\s]+","",p).strip()
            if p: out.append(p)
    return out

# --- FINAL: kanal_kok ---
def kanal_kok(ad_n):
    a = (ad_n or "").strip()
    a = re.sub(r"^tr[:\s\-]+","",a)
    a = re.sub(r"^tr\s+","",a)
    a = a.replace("sports","sport")
    a = re.sub(r"\s*-\s*mahsun.*$","",a)
    a = re.sub(r"\s+mahsun.*$","",a)
    a = re.sub(r"\s*-\s*atom.*$","",a)
    a = re.sub(r"\s+atom.*$","",a)
    a = re.sub(r"\s+(hd|hq|fhd|uhd|4k)\b.*$","",a)
    a = re.sub(r"\s+\[yedek\].*$","",a)
    a = re.sub(r"\s+yedek$","",a)
    return a.strip()

# --- FINAL: kaynak_sec - kelime bazli, hepsi icin tek mantik ---
def kaynak_sec(records,cfg):
    liste = aranacak_parcala(cfg.get("aranacak",""))
    kg = (cfg.get("kaynak_grup","") or "").strip()
    kgs = cfg.get("kaynak_gruplar",[]) or []
    if cfg.get("sinema_modu"): kgs_n=[norm_sinema(g) for g in kgs if g.strip()]
    else: kgs_n=[normalize(g) for g in kgs if g.strip()]
    out=[]
    for r in records:
        g=grup_bul(r)
        if kgs_n:
            _n = norm_sinema(g) if cfg.get("sinema_modu") else normalize(g)
            if _n not in kgs_n: continue
        elif kg and not grup_eslesiyor_mu(g,kg): continue
        if cfg.get("sinema_modu") and (sinema_excluded(g) or sinema_excluded(kanal_adi(r))): continue
        if liste:
            kok = kanal_kok(normalize(kanal_adi(r)))
            kok_nospace = kok.replace(" ","")
            ok=False
            for ana in liste:
                ana_nospace = ana.replace(" ","")
                if kok == ana or kok_nospace == ana_nospace:
                    ok=True; break
                # Kelime bazli: " star " in " star tv ", " bein sport " in " bein sport 1 "
                # " bein sport " in " s sport 1 " YOK -> S Sport giremez
                if f" {ana} " in f" {kok} ":
                    ok=True; break
            if not ok: continue
        if "bilgilendirme" in kanal_adi(r).lower(): continue
        out.append(hedefe_uyarla(r,cfg))
    return out

def grubu_birlestir(hedef_records, secilen, hedef_grup):
    gelen={}
    for r in secilen:
        isim=temiz_isim(kanal_adi(r))
        if isim: gelen[isim]=r
    yeni=[]; gor=set(); son=None
    for r in hedef_records:
        if grup_bul(r)!=hedef_grup: yeni.append(r); continue
        isim=temiz_isim(kanal_adi(r))
        if isim in gelen: yeni.append(gelen[isim]); gor.add(isim); print(f"    [REVİZE] {kanal_adi(r)}")
        else: yeni.append(r); print(f"    [KORUNDU] {kanal_adi(r)}")
        son=len(yeni)
    ek=[]
    for isim,rec in gelen.items():
        if isim not in gor: ek.append(rec); print(f"    [EKLENDİ] {kanal_adi(rec)}")
    if ek:
        if son is not None: yeni[son:son]=ek
        else: yeni.extend(ek)
    return yeni
def benzer_bitis(hedef_records, bas):
    idx=[i for i,r in enumerate(hedef_records) if grup_baslangici(grup_bul(r))==bas and grup_bul(r)]
    return max(idx) if idx else None

def sari_bitis(hedef_records):
    idx = [i for i, r in enumerate(hedef_records) if grup_bul(r).startswith("🟨")]
    return max(idx) if idx else None

def sari_bitis(hedef_records):
    idx = [i for i, r in enumerate(hedef_records) if grup_bul(r).startswith("🟨")]
    return max(idx) if idx else None

def sari_bitis(hedef_records):
    idx = []
    for i, r in enumerate(hedef_records):
        g = grup_bul(r).upper()
        if "🟨" in g or "ULUSAL" in g:
            idx.append(i)
    return max(idx) if idx else None

def main():
    if not os.path.exists(HEDEF_DOSYA):
        print(f"[HATA] {HEDEF_DOSYA} bulunamadı!"); return
    print("\n====================================\n MIRTI68 - TEK AKTARICI BAŞLADI\n HATALI URL ATLANACAK\n====================================")
    try: baslik, hedef_records, newline, enc = oku_m3u(HEDEF_DOSYA)
    except Exception as e: print(f"[HATA] Hedef dosya okunamadı: {e}"); return
    basarili = hatali = eklenen_toplam = 0
    hatali_list = []
    def hata_ekle(cfg, sebep):
        hatali_list.append({"hedef_grup": cfg.get("hedef_grup", "?"), "kaynak_grup": cfg.get("kaynak_grup", ""), "url": cfg.get("kaynak_url", "").split("?")[0], "sebep": str(sebep)})
    for sira, cfg in enumerate(AKTARIMLAR, 1):
        url = cfg["kaynak_url"]
        print(f"\n[{sira}/{len(AKTARIMLAR)}] KAYNAK:\n{url.split('?')[0]}\nHEDEF GRUP: {cfg['hedef_grup']}")
        if cfg.get("kaynak_grup"): print(f"ARANAN KAYNAK GRUP: {cfg['kaynak_grup']}")
        try: _, kaynak_records, _, _ = oku_m3u(url)
        except urllib.error.HTTPError as e: hatali += 1; hata_ekle(cfg, f"HTTP {e.code} - {e.reason}"); print(f"  [ATLANDI] HTTP {e.code}"); continue
        except urllib.error.URLError as e: hatali += 1; hata_ekle(cfg, f"Bağlantı hatası: {e.reason}"); print(f"  [ATLANDI] Bağlantı {e.reason}"); continue
        except (TimeoutError, socket.timeout) as e: hatali += 1; hata_ekle(cfg, f"Zaman aşımı: {e}"); print(f"  [ATLANDI] Zaman aşımı"); continue
        except Exception as e: hatali += 1; hata_ekle(cfg, f"{type(e).__name__}: {e}"); print(f"  [ATLANDI] {e}"); continue
        if not kaynak_records: hatali += 1; hata_ekle(cfg, "Kaynakta M3U kaydı bulunamadı"); print("  [ATLANDI] Boş kaynak"); continue
        if cfg.get("kaynak_grup"):
            gruplar = sorted(set(grup_bul(r) for r in kaynak_records if grup_bul(r)))
            print(f"  [DEBUG] Kaynakta {len(gruplar)} grup var")
            es = [g for g in gruplar if grup_eslesiyor_mu(g, cfg["kaynak_grup"])]
            print(f"  [DEBUG] Eşleşen: {es}" if es else f"  [UYARI] '{cfg['kaynak_grup']}' eşleşmedi!")
        try: secilen = kaynak_sec(kaynak_records, cfg)
        except Exception as e: hatali += 1; hata_ekle(cfg, f"Filtreleme: {e}"); print(f"  [ATLANDI] Filtreleme {e}"); continue
        if not secilen:
            print("  [BOŞ] Uygun kanal bulunamadı.")
            _g = sorted(set(grup_bul(r) for r in kaynak_records if grup_bul(r)))
            print(f"  [DEBUG] Kaynakta {len(_g)} grup var, ilk 30:")
            for gg in _g[:30]: print(f"    - '{gg}'")
            basarili += 1; continue
        print(f"  [OKUNDU] {len(secilen)} kanal bulundu.")
        hedef_grup = cfg["hedef_grup"]
            if any(grup_bul(r) == hedef_grup for r in hedef_records) and hedef_grup:
            once = len(hedef_records)
            hedef_records = grubu_birlestir(
                hedef_records, secilen, hedef_grup
            )
            eklenen_toplam += max(0, len(hedef_records) - once)
            print(f"  [YAZILDI] Grup birleştirildi: {hedef_grup}")
            basarili += 1
            continue

        if not hedef_grup:
            def _url(r):
                for l in r:
                    if l.strip().startswith(("http://", "https://")):
                        return l.strip()
                return ""

            mevcut = {_url(r) for r in hedef_records if _url(r)}
            yeni = [r for r in secilen if _url(r) not in mevcut]

            print(
                f"  [BİLGİ] Sinema: {len(secilen)} bulundu, "
                f"{len(yeni)} yeni, "
                f"{len(secilen) - len(yeni)} zaten var"
            )

            hedef_records.extend(yeni)
            eklenen_toplam += len(yeni)

            print(
                f"  [YAZILDI] Kaynak grupları aynen eklendi: "
                f"{len(yeni)} kanal"
            )

            basarili += 1
            continue

                baslangic = grup_baslangici(hedef_grup)
        print(f"  [DEBUG] Hedef başlangıç: '{baslangic}'")

        if "ULUSAL" in hedef_grup.upper() or "🟨" in hedef_grup:
            son = sari_bitis(hedef_records)
        else:
            son = benzer_bitis(hedef_records, baslangic)

        if son is not None:
            hedef_records[son + 1:son + 1] = secilen
            eklenen_toplam += len(secilen)

            print(
                f"  [YAZILDI] {len(secilen)} kanal "
                f"mevcut grubun altına eklendi."
            )

            basarili += 1
            continue

        print("  [ATLANDI] Benzer grup bulunamadı.")
        print("  [KORUMA] Listenin sonuna ekleme yapılmadı.")
        basarili += 1
        continue


# --- FINAL: kanal_kok ---

def kanal_kok(ad_n):
    a = (ad_n or "").strip()
    a = re.sub(r"^tr[:\s\-]+", "", a)
    a = re.sub(r"^tr\s+", "", a)
    a = a.replace("sports", "sport")
    a = re.sub(r"\s*-\s*mahsun.*$", "", a)
    a = re.sub(r"\s+mahsun.*$", "", a)
    a = re.sub(r"\s*-\s*atom.*$", "", a)
    a = re.sub(r"\s+atom.*$", "", a)
    a = re.sub(r"\s+(hd|hq|fhd|uhd|4k)\b.*$", "", a)
    a = re.sub(r"\s+\[yedek\].*$", "", a)
    a = re.sub(r"\s+yedek$", "", a)
    return a.strip()


# --- FINAL: kaynak_sec ---

def kaynak_sec(records, cfg):
    liste = aranacak_parcala(cfg.get("aranacak", ""))
    kg = (cfg.get("kaynak_grup", "") or "").strip()
    kgs = cfg.get("kaynak_gruplar", []) or []

    kgs_n = [
        norm_sinema(g) if cfg.get("sinema_modu") else normalize(g)
        for g in kgs
        if isinstance(g, str) and g.strip()
    ]

    out = []

    for r in records:
        g = grup_bul(r)

        if kgs_n:
            _n = norm_sinema(g) if cfg.get("sinema_modu") else normalize(g)
            if _n not in kgs_n:
                continue
        elif kg and not grup_eslesiyor_mu(g, kg):
            continue

        if cfg.get("sinema_modu"):
            if sinema_excluded(g) or sinema_excluded(kanal_adi(r)):
                continue

        if liste:
            kok = kanal_kok(normalize(kanal_adi(r)))
            kok_nospace = kok.replace(" ", "")
            ok = False

            for ana in liste:
                ana_nospace = ana.replace(" ", "")

                if kok == ana or kok_nospace == ana_nospace:
                    ok = True
                    break

                if f" {ana} " in f" {kok} ":
                    ok = True
                    break

            if not ok:
                continue

        if "bilgilendirme" in kanal_adi(r).lower():
            continue

        out.append(hedefe_uyarla(r, cfg))

    return out


# --- HEDEF GRUPTA KANAL BİRLEŞTİRME ---

def grubu_birlestir(hedef_records, secilen, hedef_grup):
    gelen = {}

    for r in secilen:
        isim = normalize(temiz_isim(kanal_adi(r)))

        if isim:
            gelen[isim] = r

    yeni = []
    gor = set()
    hedef_son = None

    for r in hedef_records:
        if grup_bul(r) != hedef_grup:
            yeni.append(r)
            continue

        isim = normalize(temiz_isim(kanal_adi(r)))

        if isim in gelen:
            yeni.append(gelen[isim])
            gor.add(isim)
            print(f"    [REVİZE] {kanal_adi(r)}")
        else:
            yeni.append(r)
            print(f"    [KORUNDU] {kanal_adi(r)}")

        hedef_son = len(yeni)

    ek = []

    for isim, rec in gelen.items():
        if isim not in gor:
            ek.append(rec)
            print(f"    [EKLENDİ] {kanal_adi(rec)}")

    if ek and hedef_son is not None:
        yeni[hedef_son:hedef_son] = ek

    return yeni


# --- BENZER GRUP BULMA ---

def grup_baslangici(g):
    g = (g or "").strip()

    if not g:
        return ""

    if "◆" in g:
        return normalize(g[:g.find("◆") + 1])

    return normalize(g)


def benzer_bitis(hedef_records, bas):
    bas = normalize(bas)

    if not bas:
        return None

    indexes = []

    for i, rec in enumerate(hedef_records):
        grup = grup_bul(rec)

        if grup and grup_baslangici(grup) == bas:
            indexes.append(i)

    return max(indexes) if indexes else None


def sari_bitis(hedef_records):
    return benzer_bitis(hedef_records, "🟨◆")


# --- ANA İŞLEM ---

def main():

    if not os.path.exists(HEDEF_DOSYA):
        print(f"[HATA] {HEDEF_DOSYA} bulunamadı!")
        return

    print(
        "\n====================================\n"
        " MIRTI68 - TEK AKTARICI BAŞLADI\n"
        " HATALI URL ATLANACAK\n"
        "===================================="
    )

    try:
        baslik, hedef_records, newline, enc = oku_m3u(HEDEF_DOSYA)

    except Exception as e:
        print(f"[HATA] Hedef dosya okunamadı: {e}")
        return

    basarili = 0
    hatali = 0
    eklenen_toplam = 0
    hatali_list = []

    def hata_ekle(cfg, sebep):
        hatali_list.append({
            "hedef_grup": cfg.get("hedef_grup", "?"),
            "kaynak_grup": cfg.get("kaynak_grup", ""),
            "url": cfg.get("kaynak_url", "").split("?")[0],
            "sebep": str(sebep)
        })

    for sira, cfg in enumerate(AKTARIMLAR, 1):

        url = cfg["kaynak_url"]
        hedef_grup = cfg.get("hedef_grup", "")

        print(
            f"\n[{sira}/{len(AKTARIMLAR)}] KAYNAK:\n"
            f"{url.split('?')[0]}\n"
            f"HEDEF GRUP: {hedef_grup}"
        )

        if cfg.get("kaynak_grup"):
            print(f"ARANAN KAYNAK GRUP: {cfg['kaynak_grup']}")

        # Kaynak M3U oku
        try:
            _, kaynak_records, _, _ = oku_m3u(url)

        except urllib.error.HTTPError as e:
            hatali += 1
            hata_ekle(cfg, f"HTTP {e.code} - {e.reason}")
            print(f"  [ATLANDI] HTTP {e.code}")
            continue

        except urllib.error.URLError as e:
            hatali += 1
            hata_ekle(cfg, f"Bağlantı hatası: {e.reason}")
            print(f"  [ATLANDI] Bağlantı {e.reason}")
            continue

        except (TimeoutError, socket.timeout) as e:
            hatali += 1
            hata_ekle(cfg, f"Zaman aşımı: {e}")
            print("  [ATLANDI] Zaman aşımı")
            continue

        except Exception as e:
            hatali += 1
            hata_ekle(cfg, f"{type(e).__name__}: {e}")
            print(f"  [ATLANDI] {e}")
            continue

        if not kaynak_records:
            hatali += 1
            hata_ekle(cfg, "Kaynakta M3U kaydı bulunamadı")
            print("  [ATLANDI] Boş kaynak")
            continue

        # Kaynak grup kontrolü
        if cfg.get("kaynak_grup"):
            gruplar = sorted(set(
                grup_bul(r)
                for r in kaynak_records
                if grup_bul(r)
            ))

            print(f"  [DEBUG] Kaynakta {len(gruplar)} grup var")

            es = [
                g for g in gruplar
                if grup_eslesiyor_mu(g, cfg["kaynak_grup"])
            ]

            if es:
                print(f"  [DEBUG] Eşleşen: {es}")
            else:
                print(f"  [UYARI] '{cfg['kaynak_grup']}' eşleşmedi!")

        # Kanal seçimi
        try:
            secilen = kaynak_sec(kaynak_records, cfg)

        except Exception as e:
            hatali += 1
            hata_ekle(cfg, f"Filtreleme: {e}")
            print(f"  [ATLANDI] Filtreleme {e}")
            continue

        if not secilen:
            print("  [BOŞ] Uygun kanal bulunamadı.")

            _g = sorted(set(
                grup_bul(r)
                for r in kaynak_records
                if grup_bul(r)
            ))

            print(f"  [DEBUG] Kaynakta {len(_g)} grup var, ilk 30:")

            for gg in _g[:30]:
                print(f"    - '{gg}'")

            basarili += 1
            continue

        print(f"  [OKUNDU] {len(secilen)} kanal bulundu.")

        # Hedef grup zaten varsa mevcut grubu koruyarak birleştir
        if hedef_grup and any(
            grup_bul(r) == hedef_grup
            for r in hedef_records
        ):

            once = len(hedef_records)

            hedef_records = grubu_birlestir(
                hedef_records,
                secilen,
                hedef_grup
            )

            eklenen_toplam += max(
                0,
                len(hedef_records) - once
            )

            print(f"  [YAZILDI] Grup birleştirildi: {hedef_grup}")
            basarili += 1
            continue

        # Hedef grup boşsa kaynak gruplarını koruyarak ekle
        if not hedef_grup:

            def _url(r):
                for l in r:
                    if l.strip().startswith(("http://", "https://")):
                        return l.strip()
                return ""

            mevcut = {
                _url(r)
                for r in hedef_records
                if _url(r)
            }

            yeni = [
                r for r in secilen
                if _url(r) and _url(r) not in mevcut
            ]

            print(
                f"  [BİLGİ] Sinema: {len(secilen)} bulundu, "
                f"{len(yeni)} yeni, "
                f"{len(secilen) - len(yeni)} zaten var"
            )

            hedef_records.extend(yeni)

            eklenen_toplam += len(yeni)

            print(
                f"  [YAZILDI] Kaynak grupları aynen eklendi: "
                f"{len(yeni)} kanal"
            )

            basarili += 1
            continue

        # Yeni hedef grubu benzer grubun altına yerleştir
        baslangic = grup_baslangici(hedef_grup)

        print(f"  [DEBUG] Hedef grup: {hedef_grup}")
        print(f"  [DEBUG] Grup başlangıcı: {baslangic}")

        son = benzer_bitis(
            hedef_records,
            baslangic
        )

        if son is None:
            print("  [ATLANDI] Benzer grup bulunamadı.")
            print("  [KORUMA] Listenin sonuna ekleme yapılmadı.")
            basarili += 1
            continue

        hedef_records[son + 1:son + 1] = secilen

        print(
            f"  [YAZILDI] Benzer grubun altına "
            f"{len(secilen)} kayıt eklendi."
        )

        eklenen_toplam += len(secilen)
        basarili += 1

    # Dosyayı kaydet
    print(
            # Dosyayı kaydet
    print(
        "\n====================================\n"
        " MIRTI68 - DOSYA KAYDEDİLİYOR\n"
        "===================================="
    )

    sonuc = list(baslik)

    for r in hedef_records:
        sonuc.extend(r)

    try:
        with open(
            HEDEF_DOSYA,
            "w",
            encoding="utf-8",
            newline=""
        ) as f:

            f.write("\n".join(sonuc))

        print(
            f"[KAYDEDİLDİ] {HEDEF_DOSYA} - "
            f"Toplam {len(hedef_records)} kayıt, "
            f"{eklenen_toplam} yeni/revize"
        )

    except Exception as e:
        print(f"[HATA] Kaydetme: {e}")
        return

    print(f"\nÖZET: Başarılı {basarili} / Hatalı {hatali}")

    for h in hatali_list:
        print(
            f"  - {h['hedef_grup']} | "
            f"{h['url']} | {h['sebep']}"
        )


if __name__ == "__main__":
    main()
