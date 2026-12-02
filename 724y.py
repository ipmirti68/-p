import re
import requests
import urllib3
from pathlib import Path
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

KAYNAK_URL = "https://ytube-wars.mywire.org/noutube/playlist.m3u"
OUTPUT_FILE = Path("mirti68.m3u")
LOG_FILE = Path("yeni_kanallar.txt")

# Artik tek GROUP yok, her kanal kendi grubuna gidiyor
# Listede olmayan yeni kanal gelirse buraya duser
VARSAYILAN_GRUP = "🎭◆ DİZİ - 7/24  ⭕▶️"

ISIM_DUZELT = {
    # ham_isim : (DUZELTILMIS ISIM, GIDECEGI GRUP)
}
KANAL_AYAR = {
    # --- DIZI ---
    "cicek-taksi": ("CICEK TAKSI", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "bizimkiler": ("BIZIMKILER", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "Emret-komutanim": ("EMRET KOMUTANIM", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "Muhafiz": ("MUHAFIZ", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "cennet-mahallesi": ("CENNET MAHALLESI", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "aski-memnu": ("ASKI MEMNU", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "zengin-kiz": ("ZENGIN KIZ", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "yedi-numara": ("YEDI NUMARA", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "yaprak-dokumu": ("YAPRAK DOKUMU", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "soz-dizi": ("SOZ", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "kurtlar-vadisi-pusu": ("KURTLAR VADISI PUSU", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "dirilis-ertugrul": ("DIRILIS ERTUGRUL", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "sakarya-firat": ("SAKARYA FIRAT", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "leyla-ile-mecnun": ("LEYLA ILE MECNUN", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "behzatc": ("BEHZAT C", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "kuzey-guney": ("KUZEY GUNEY", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "guller-gunahlar": ("GULLER VE GUNAHLAR", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "sihirli-annem": ("SIHIRLI ANNEM", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "yesil-deniz": ("YESIL DENIZ", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "gonul-dagi": ("GONUL DAGI", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "yalan-dunya": ("YALAN DUNYA", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "muhtesem-yuzyil": ("MUHTESEM YUZYIL", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "son-yaz": ("SON YAZ", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "sokagin-cocuklari": ("SOKAGIN COCUKLARI", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "kismetse-olur": ("KISMETSE OLUR", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "tasacak-bu-deniz": ("TASACAK BU DENIZ", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "sifir-bir": ("SIFIR BIR", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "Fatmagul": ("FATMAGUL", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "guldur-guldur": ("GULDUR GULDUR", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "kizilcik-serbeti": ("KIZILCIK SERBETI", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "kiralik-ask": ("KIRALIK ASK", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "Tolgshow": ("TOLGSHOW", "🎭◆ DİZİ - 7/24  ⭕▶️"),
    "Cghb": ("CGHB", "🎭◆ DİZİ - 7/24  ⭕▶️"),

    # --- HABER ---
    "Akit": ("AKIT TV▶️", "🟦◆ HABER 📰"),
    "Cnn": ("CNN TURK▶️", "🟦◆ HABER 📰"),
    "tv100": ("TV 100▶️", "🟦◆ HABER 📰"),
    "Ekoturk": ("EKOTURK▶️", "🟦◆ HABER 📰"),
    "Krt": ("KRT▶️", "🟦◆ HABER 📰"),
    "ahaber": ("A HABER▶️", "🟦◆ HABER 📰"),
    "Ulustv": ("ULUSAL▶️", "🟦◆ HABER 📰"),
    "Hglobal": ("HABER GLOBAL▶️", "🟦◆ HABER 📰"),

    # --- DINI ---
    "Vavtv": ("VAV TV▶️", "⬜◆ DİNİ 🤲"),
    "hzyusuf": ("HZ. YUSUF▶️", "⬜◆ DİNİ 🤲"),

    # --- FILM ---
    "Kemal-sunal-1": ("KEMAL SUNAL 1", "🟪◆ YOUTUBE 7/24 FİLM ⭕▶️"),
    "Kemal-sunal-2": ("KEMAL SUNAL 2", "🟪◆ YOUTUBE 7/24 FİLM ⭕▶️"),
    "Trfilmler": ("TR FILMLER", "🟪◆ YOUTUBE 7/24 FİLM ⭕▶️"),
    "Gulsah-film": ("GULSAH FILM", "🟪◆ YOUTUBE 7/24 FİLM ⭕▶️"),

    # --- COCUK ---
    "Cartoon": ("CARTOON", "🟥◆ ÇOCUK 🧒"),
    "Lolo-kids": ("LOLO KIDS", "🟥◆ ÇOCUK 🧒"),
    "Transformers": ("TRANSFORMERS", "🟥◆ ÇOCUK 🧒"),
    "Ponny": ("MY LITTLE PONY", "🟥◆ ÇOCUK 🧒"),
    "Robocar": ("ROBOCAR POLI", "🟥◆ ÇOCUK 🧒"),
    "Kral-sakir": ("KRAL SAKIR", "🟥◆ ÇOCUK 🧒"),
    "Cartoon-nito": ("CARTOON NITO", "🟥◆ ÇOCUK 🧒"),
    "Kukuli": ("KUKULI", "🟥◆ ÇOCUK 🧒"),
    "Niloya": ("NILOYA", "🟥◆ ÇOCUK 🧒"),
    "Booba": ("BOOBA", "🟥◆ ÇOCUK 🧒"),
    "Furkistv": ("FURKIS TV", "🟥◆ ÇOCUK 🧒"),
    "Rafadan-tayfa": ("RAFADAN TAYFA", "🟥◆ ÇOCUK 🧒"),
}


 def tr_buyuk(text):
    m = {"i": "İ", "ı": "I", "ç": "Ç", "ğ": "Ğ", "ü": "Ü", "ş": "Ş", "ö": "Ö"}
    out = ""
    for c in text:
        if c in m:
            out += m[c]
        else:
            out += c.upper()
    return out

def isim_duzelt(ham):
    # Önce KANAL_AYAR'a bak - gerçek isim orada
    if ham in KANAL_AYAR:
        base = KANAL_AYAR[ham][0]
    elif ham in ISIM_DUZELT:
        base = ISIM_DUZELT[ham]
        if isinstance(base, (list, tuple)):
            base = base[0]
    else:
        base = ham.replace("-", " ").replace("_", " ")
        base = tr_buyuk(base)
    # 2 kere eklenmesin diye temizle, sonra ismin arkasina ekle
    base = base.replace("⭕▶️", "").replace("⭕", "").strip()
    return f"{base} ⭕▶️"

def grup_bul(ham):
    # KANAL_AYAR'da varsa onun grubu, yoksa DİZİ grubu
    if ham in KANAL_AYAR:
        return KANAL_AYAR[ham][1]
    return "🎭◆ DİZİ - 7/24  ⭕▶️"

def logo_bul(url):
    m = re.search(r"/id/([A-Za-z0-9_-]{11})", url)
    if m:
        return f"https://i.ytimg.com/vi/{m.group(1)}/hqdefault.jpg"
    return ""

def fetch_channels():
    r = requests.get(KAYNAK_URL, verify=False, timeout=30)
    r.raise_for_status()
    lines = r.text.strip().split("\n")
    out = []
    for i in range(len(lines)):
        if lines[i].startswith("#EXTINF"):
            m = re.search(r",(.+)$", lines[i])
            if m and i + 1 < len(lines) and not lines[i+1].startswith("#"):
                out.append((m.group(1).strip(), lines[i+1].strip()))
    return out

def main():
    channels = fetch_channels()
    print(f"Kaynak: {len(channels)} kanal")
    kaynak_isimler = set(ham for ham, _ in channels)

    if not OUTPUT_FILE.exists():
        out = ["#EXTM3U", ""]
        for ham, url in channels:
            out.append(f'#EXTINF:-1 tvg-id="{ham}" tvg-logo="{logo_bul(url)}" group-title="{grup_bul(ham)}",{isim_duzelt(ham)}')
            out.append(url)
            out.append("")
        OUTPUT_FILE.write_text("\n".join(out), encoding="utf-8")
        print(f"✅ {OUTPUT_FILE} olusturuldu")
        return

    lines = OUTPUT_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()

    mevcut = {}
    grup_son_index = {}  # grup -> son index, tek sayı değil

    for i, line in enumerate(lines):
        if line.startswith("#EXTINF"):
            gm = re.search(r'group-title="([^"]+)"', line)
            if gm:
                grup_son_index[gm.group(1)] = i + 2
                tm = re.search(r'tvg-id="([^"]+)"', line)
                if tm:
                    mevcut[tm.group(1)] = (i, i+1)

    mevcut_isimler = set(mevcut.keys())
    yeni_gelenler = [ham for ham, _ in channels if ham not in mevcut_isimler]
    kaybolanlar = [ham for ham in mevcut_isimler if ham not in kaynak_isimler]

    print("\n========== DURUM ==========")
    print(f"Kaynakta: {len(kaynak_isimler)} | Bizde: {len(mevcut_isimler)}")
    if yeni_gelenler:
        print(f"🆕 YENI KANAL VAR: {len(yeni_gelenler)} adet")
        for ham in yeni_gelenler:
            print(f"   + {isim_duzelt(ham)}  (tvg-id: {ham})")
    else:
        print("🆕 Yeni kanal yok")
    if kaybolanlar:
        print(f"⚠️ KAYNAKTAN SILINMIS: {len(kaybolanlar)} adet - bizde duruyor, silinmedi")
        for ham in kaybolanlar:
            print(f"   - {ham}")
    else:
        print("⚠️ Silinen yok")
    print("============================\n")

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write(f"Tarih: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Kaynak: {len(kaynak_isimler)} | Bizde: {len(mevcut_isimler)}\n\n")
        if yeni_gelenler:
            f.write(f"YENI KANALLAR ({len(yeni_gelenler)}):\n")
            for ham in yeni_gelenler:
                f.write(f"+ {isim_duzelt(ham)} | tvg-id={ham}\n")
        else:
            f.write("YENI KANAL YOK\n")
        f.write("\n")
        if kaybolanlar:
            f.write(f"KAYNAKTAN SILINENLER ({len(kaybolanlar)}):\n")
            for ham in kaybolanlar:
                f.write(f"- {ham}\n")
        else:
            f.write("SILINEN YOK\n")

    eklenecek = []
    guncellenen = 0
    eklenen = 0

    for ham, url in channels:
        guzel = isim_duzelt(ham)
        logo = logo_bul(url)
        # DÜZELTME: GROUP yerine grup_bul(ham)
        yeni_extinf = f'#EXTINF:-1 tvg-id="{ham}" tvg-logo="{logo}" group-title="{grup_bul(ham)}",{guzel}'
        if ham in mevcut:
            ext_idx, url_idx = mevcut[ham]
            lines[ext_idx] = yeni_extinf
            if url_idx < len(lines):
                lines[url_idx] = url
            guncellenen += 1
        else:
            eklenecek.append((yeni_extinf, url))
            eklenen += 1

    if eklenecek:
        # Yeni kanalları grup grup ayır, her birini kendi grubunun sonuna ekle
        from collections import defaultdict
        gruplu = defaultdict(list)
        for extinf, url in eklenecek:
            gm2 = re.search(r'group-title="([^"]+)"', extinf)
            hedef_grup = gm2.group(1) if gm2 else grup_bul("")
            gruplu[hedef_grup].append(extinf)
            gruplu[hedef_grup].append(url)
            gruplu[hedef_grup].append("")
        # Sondan başa doğru ekle ki indexler kaymasın
        sirali = sorted(gruplu.items(), key=lambda kv: grup_son_index.get(kv[0], -1), reverse=True)
        for hedef_grup, blok in sirali:
            idx = grup_son_index.get(hedef_grup, -1)
            if idx != -1:
                lines[idx:idx] = blok
                print(f"✅ Grubun icine sona eklendi: {hedef_grup} -> {len(blok)//3} yeni")
            else:
                if lines and lines[-1].strip() != "":
                    lines.append("")
                lines.extend(blok)
                print(f"Grup yoktu, dosya sonuna eklendi: {hedef_grup} -> {len(blok)//3} yeni")

    print(f"Guncellenen: {guncellenen} | Eklenen: {eklenen}")
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅ {OUTPUT_FILE} kaydedildi - diger gruplara dokunulmadi")
    print(f"📄 Log: {LOG_FILE}")

if __name__ == "__main__":
    main()
