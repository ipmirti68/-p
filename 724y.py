import re
import requests
import urllib3
from pathlib import Path
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

KAYNAK_URL = "https://ytube-wars.mywire.org/noutube/playlist.m3u"
OUTPUT_FILE = Path("mirti68.m3u")
GROUP = "🎭◆ DİZİ - 7/24  ⭕▶️"
LOG_FILE = Path("yeni_kanallar.txt")

ISIM_DUZELT = {
    "cicek-taksi": "CICEK TAKSI",
    "bizimkiler": "BIZIMKILER",
    "Kemal-sunal-1": "KEMAL SUNAL 1",
    "Kemal-sunal-2": "KEMAL SUNAL 2",
    "Trfilmler": "TR FILMLER",
    "Vavtv": "VAV TV",
    "Akit": "AKIT TV",
    "Cnn": "CNN TURK",
    "Cartoon": "CARTOON",
    "tv100": "TV 100",
    "Ekoturk": "EKOTURK",
    "Krt": "KRT",
    "Cghb": "CGHB",
    "ahaber": "A HABER",
    "Ulustv": "ULUS TV",
    "Hglobal": "HALK GLOBAL",
    "Emret-komutanim": "EMRET KOMUTANIM",
    "Lolo-kids": "LOLO KIDS",
    "Muhafiz": "MUHAFIZ",
    "Transformers": "TRANSFORMERS",
    "Ponny": "MY LITTLE PONY",
    "Robocar": "ROBOCAR POLI",
    "Kral-sakir": "KRAL SAKIR",
    "Cartoon-nito": "CARTOON NITO",
    "Kukuli": "KUKULI",
    "Niloya": "NILOYA",
    "Booba": "BOOBA",
    "Furkistv": "FURKIS TV",
    "Rafadan-tayfa": "RAFADAN TAYFA",
    "Gulsah-film": "GULSAH FILM",
    "cennet-mahallesi": "CENNET MAHALLESI",
    "aski-memnu": "ASKI MEMNU",
    "zengin-kiz": "ZENGIN KIZ",
    "yedi-numara": "YEDI NUMARA",
    "yaprak-dokumu": "YAPRAK DOKUMU",
    "soz-dizi": "SOZ",
    "kurtlar-vadisi-pusu": "KURTLAR VADISI PUSU",
    "dirilis-ertugrul": "DIRILIS ERTUGRUL",
    "sakarya-firat": "SAKARYA FIRAT",
    "leyla-ile-mecnun": "LEYLA ILE MECNUN",
    "behzatc": "BEHZAT C",
    "kuzey-guney": "KUZEY GUNEY",
    "guller-gunahlar": "GULLER VE GUNAHLAR",
    "sihirli-annem": "SIHIRLI ANNEM",
    "yesil-deniz": "YESIL DENIZ",
    "gonul-dagi": "GONUL DAGI",
    "yalan-dunya": "YALAN DUNYA",
    "muhtesem-yuzyil": "MUHTESEM YUZYIL",
    "son-yaz": "SON YAZ",
    "sokagin-cocuklari": "SOKAGIN COCUKLARI",
    "kismetse-olur": "KISMETSE OLUR",
    "tasacak-bu-deniz": "TASACAK BU DENIZ",
    "sifir-bir": "SIFIR BIR",
    "Fatmagul": "FATMAGUL",
    "guldur-guldur": "GULDUR GULDUR",
    "kizilcik-serbeti": "KIZILCIK SERBETI",
    "kiralik-ask": "KIRALIK ASK",
    "hzyusuf": "HZ. YUSUF",
    "Tolgshow": "TOLGSHOW",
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
    if ham in ISIM_DUZELT:
        base = ISIM_DUZELT[ham]
    else:
        base = ham.replace("-", " ").replace("_", " ")
        base = tr_buyuk(base)
    # 2 kere eklenmesin diye temizle, sonra ismin arkasina ekle
    base = base.replace("⭕▶️"", "").replace("⭕", "").strip()
    return f"{base} ⭕▶️""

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
            out.append(f'#EXTINF:-1 tvg-id="{ham}" tvg-logo="{logo_bul(url)}" group-title="{GROUP}",{isim_duzelt(ham)}')
            out.append(url)
            out.append("")
        OUTPUT_FILE.write_text("\n".join(out), encoding="utf-8")
        print(f"✅ {OUTPUT_FILE} olusturuldu")
        return

    lines = OUTPUT_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()

    mevcut = {}
    grup_son_index = -1
    grup_var = False

    for i, line in enumerate(lines):
        if line.startswith("#EXTINF"):
            gm = re.search(r'group-title="([^"]+)"', line)
            if gm and gm.group(1) == GROUP:
                grup_var = True
                grup_son_index = i + 2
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
        yeni_extinf = f'#EXTINF:-1 tvg-id="{ham}" tvg-logo="{logo}" group-title="{GROUP}",{guzel}'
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
        insert_lines = []
        for extinf, url in eklenecek:
            insert_lines.append(extinf)
            insert_lines.append(url)
            insert_lines.append("")
        if grup_var and grup_son_index != -1:
            lines[grup_son_index:grup_son_index] = insert_lines
            print(f"✅ Grubun icine sona eklendi: {eklenen} yeni")
        else:
            if lines and lines[-1].strip() != "":
                lines.append("")
            lines.extend(insert_lines)
            print(f"Grup yoktu, dosya sonuna eklendi: {eklenen}")

    print(f"Guncellenen: {guncellenen} | Eklenen: {eklenen}")
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅ {OUTPUT_FILE} kaydedildi - diger gruplara dokunulmadi")
    print(f"📄 Log: {LOG_FILE}")

if __name__ == "__main__":
    main()
