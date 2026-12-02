import json
import os
import re
import urllib.request
import urllib.parse

# ==================================================
# AYARLAR
# ==================================================
YAML_DOSYA = "ytube.yml"
M3U_FILE = "mirti68.m3u"

# KENDI SAGLAYICIN - alenkara öldü, buna bakacak
# debug3'te calisan hali: android,web_embedded + cookies
WORKER_BASE = "https://mirti68.alwaysdata.net/youtube/youtube.php?ID="

SARI_KUTU = "ULUSAL"
# ==================================================
# YML OKU
# ==================================================
def yml_oku(dosya):
    kaynaklar = []
    cur = None
    with open(dosya, "r", encoding="utf-8", errors="ignore") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#"):
                continue
            if satir.startswith("kaynaklar:"):
                continue
            if satir.startswith("- ad:"):
                if cur:
                    kaynaklar.append(cur)
                cur = {"ad": "", "grup": "", "logo": "", "kanal_id": "", "yedek_id": ""}
                cur["ad"] = temizle(satir[len("- ad:"):])
                continue
            if cur is None:
                continue
            if satir.startswith("grup:"):
                cur["grup"] = temizle(satir[len("grup:"):])
            elif satir.startswith("logo:"):
                cur["logo"] = temizle(satir[len("logo:"):])
            elif satir.startswith("kanal_id:"):
                cur["kanal_id"] = temizle(satir[len("kanal_id:"):])
            elif satir.startswith("yedek_id:"):
                cur["yedek_id"] = temizle(satir[len("yedek_id:"):])
    if cur:
        kaynaklar.append(cur)
    return kaynaklar

def temizle(v):
    v = v.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        v = v[1:-1]
    return v.strip()

def oembed_al(video_id):
    try:
        url = "https://www.youtube.com/oembed?url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}") + "&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}

# ==================================================
# M3U AYIR
# ==================================================
def get_group(line):
    m = re.search(r'group-title="([^"]*)"', line)
    return m.group(1).strip() if m else ""

def get_name(line):
    if "," in line:
        return line.rsplit(",", 1)[-1].strip()
    return ""

def norm(s):
    s = (s or "").lower()
    s = "".join(c for c in s if c.isalnum())
    return s

def parse_m3u(lines):
    header = []
    entries = []
    current = None
    for line in lines:
        if line.startswith("#EXTINF:"):
            if current:
                entries.append(current)
            current = [line]
        elif current is not None:
            if line.strip():
                current.append(line)
        else:
            header.append(line)
    if current:
        entries.append(current)
    return header, entries

# ==================================================
# YTUBE YENI YAYINLARI HAZIRLA
# ==================================================
def yeni_yayinlari_hazirla(kaynaklar):
    yeni = {}
    for k in kaynaklar:
        ad = (k.get("ad") or "").strip()
        grup = (k.get("grup") or "").strip()
        logo = (k.get("logo") or "").strip()
        yedek = (k.get("yedek_id") or "").strip()
        if not ad or not grup or not yedek:
            print(f"[ATLA] Eksik kayit atlandi: ad={ad} grup={grup} yedek_var={bool(yedek)}")
            continue
        if not logo:
            oe = oembed_al(yedek)
            if oe.get("thumbnail_url"):
                logo = oe["thumbnail_url"]
                k["logo"] = logo
                print(f"{ad} -> logo bulundu")
        extinf = f'#EXTINF:-1 tvg-id="" tvg-logo="{logo}" group-title="{grup}",{ad}'
        url = f"{WORKER_BASE}{yedek}"
        entry = [extinf, url]
        yeni.setdefault(grup, []).append(entry)
    return yeni

def yml_yeniden_yaz(kaynaklar):
    with open(YAML_DOSYA, "w", encoding="utf-8") as f:
        f.write("kaynaklar:\n")
        for k in kaynaklar:
            f.write(f'  - ad: "{k.get("ad", "")}"\n')
            f.write(f'    grup: "{k.get("grup", "")}"\n')
            f.write(f'    logo: "{k.get("logo", "")}"\n')
            f.write(f'    kanal_id: "{k.get("kanal_id", "")}"\n')
            f.write(f'    yedek_id: "{k.get("yedek_id", "")}"\n')
            f.write("\n")

# ==================================================
# ANA PROGRAM - SILME, YERINDE GUNCELLE
# ==================================================
def main():
    print("=" * 55)
    print("       MIRTI68 - YTUBE GUNCELLEME")
    print("=" * 55)

    if not os.path.exists(YAML_DOSYA):
        print("[HATA] ytube.yml yok")
        return
    if not os.path.exists(M3U_FILE):
        print("[HATA] mirti68.m3u yok")
        return

    kaynaklar = yml_oku(YAML_DOSYA)
    print(f"[OK] Okunan kaynak: {len(kaynaklar)}")

    yeni_gruplar = yeni_yayinlari_hazirla(kaynaklar)
    print(f"[OK] YTUBE grup sayisi: {len(yeni_gruplar)}")

    if not yeni_gruplar:
        print("[HATA] Yeni ytube listesi bos, ana listeye DOKUNULMADI")
        return

    try:
        with open(M3U_FILE, "r", encoding="utf-8-sig") as f:
            old_lines = f.read().splitlines()
    except Exception as e:
        print("[HATA] Ana liste okunamadi:", e)
        return

    if not old_lines or not old_lines[0].startswith("#EXTM3U"):
        print("[HATA] M3U basligi bulunamadi")
        return

    old_header, old_entries = parse_m3u(old_lines)
    print(f"[OK] EPG baslik satiri: {len(old_header)}")
    print(f"[OK] Eski toplam kayit: {len(old_entries)}")

    # ad -> yeni entry, grup bazli
    yeni_by_ad = {}
    for grup, entries in yeni_gruplar.items():
        for entry in entries:
            yeni_by_ad[(grup, norm(get_name(entry[0])))] = entry

    # Kalan yeniler: grupta eski karsiligi bulunamayanlar
    kalan = {}
    for grup, entries in yeni_gruplar.items():
        kalan[grup] = list(entries)

    final_entries = []
    guncellenen = 0
    korunan = 0

    for entry in old_entries:
        grup = get_group(entry[0])
        ad = get_name(entry[0])
        key = (grup, norm(ad))
        if key in yeni_by_ad:
            final_entries.append(yeni_by_ad[key])
            # Bu kanal artik kalan degil
            kalan[grup] = [e for e in kalan[grup] if norm(get_name(e[0])) != norm(ad)]
            guncellenen += 1
        else:
            # DIGER GRUPLARA + YTUBE GRUBUNDAKI ESKI KANALA DOKUNMA
            final_entries.append(entry)
            korunan += 1

    # Kalan yeni kanallari grubunun icine ekle
    for grup, entries in kalan.items():
        if not entries:
            continue
        eklendi = False
        # Grubun son kaydini bul, hemen altina ekle
        son_index = -1
        for i, e in enumerate(final_entries):
            if get_group(e[0]) == grup:
                son_index = i
        if son_index != -1:
            for j, e in enumerate(entries):
                final_entries.insert(son_index + 1 + j, e)
            eklendi = True
            print(f"[OK] Gruba eklendi: {grup} -> {len(entries)} kanal")
        if not eklendi:
            # Grup yoksa sarı kutu / ULUSAL sonunun altina ekle
            sari_index = -1
            for i, e in enumerate(final_entries):
                if SARI_KUTU in norm(get_group(e[0])):
                    sari_index = i
            if sari_index != -1:
                for j, e in enumerate(entries):
                    final_entries.insert(sari_index + 1 + j, e)
                print(f"[BILGI] Grup yok, ULUSAL altina eklendi: {grup}")
            else:
                final_entries.extend(entries)
                print(f"[BILGI] Grup yok, sona eklendi: {grup}")

    # GUVENLIK: Yeni toplam eski toplamdan cok kucukse yazma
    if len(final_entries) < len(old_entries):
        print(f"[HATA] Yeni liste kucuk! Eski: {len(old_entries)} Yeni: {len(final_entries)} - YAZILMADI")
        return

    # YEDEK AL
    try:
        with open(M3U_FILE + ".bak", "w", encoding="utf-8", newline="\n") as bf:
            for line in old_lines:
                bf.write(line + "\n")
    except Exception:
        pass

    # GUVENLI YAZ - .tmp ile
    temp_file = M3U_FILE + ".tmp"
    try:
        with open(temp_file, "w", encoding="utf-8", newline="\n") as f:
            for line in old_header:
                f.write(line + "\n")
            for entry in final_entries:
                for line in entry:
                    f.write(line + "\n")
        if os.path.getsize(temp_file) == 0:
            print("[HATA] Gecici dosya bos")
            os.remove(temp_file)
            return
        with open(temp_file, "r", encoding="utf-8") as check:
            if not check.readline().strip().startswith("#EXTM3U"):
                print("[HATA] Baslik kontrolu basarisiz")
                os.remove(temp_file)
                return
        os.replace(temp_file, M3U_FILE)
    except Exception as e:
        print("[HATA] Dosya yazilamadi:", e)
        if os.path.exists(temp_file):
            os.remove(temp_file)
        return

    yml_yeniden_yaz(kaynaklar)

    print()
    print("=" * 55)
    print("       YTUBE GUNCELLENDI")
    print("=" * 55)
    print(f"[OK] Yerinde guncellenen: {guncellenen}")
    print(f"[OK] Korunan diger kayit: {korunan}")
    print(f"[OK] Toplam: {len(final_entries)}")
    print("[OK] EPG basliklari: KORUNDU")
    print("[OK] Diger gruplar: KORUNDU")
    print("[OK] Silinen kayit: YOK")
    print("[OK] Worker: alenkara")
    print(f"[OK] Ana dosya: {M3U_FILE}")
    print("=" * 55)

if __name__ == "__main__":
    main()
