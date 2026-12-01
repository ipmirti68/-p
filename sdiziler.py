import os
import re
import shutil
import requests

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

M3U_FILE = "mirti68.m3u"
YAML_FILE = "sdiziler.yaml"
TIMEOUT = 30

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "*/*"
}

def normalize_m3u_lines(lines):
    out = []
    buf = ""
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#EXTINF"):
            if buf:
                out.append(buf)
            buf = s
            continue
        if buf:
            if re.match(r'^(https?|rtmp|rtsp|ftp)://', s, re.IGNORECASE):
                out.append(buf)
                buf = ""
                out.append(s)
                continue
            if s.startswith("#"):
                out.append(buf)
                buf = ""
                out.append(s)
                continue
            buf += " " + s
            continue
        out.append(s)
    if buf:
        out.append(buf)
    return out

def get_group(line):
    m = re.search(r'group-title="([^"]+)"', line)
    return m.group(1).strip() if m else ""

def get_channel_name(line):
    m = re.search(r',\s*(.*)$', line)
    return m.group(1).strip() if m else ""

def get_source_logo(line):
    m = re.search(r'tvg-logo="([^"]*)"', line)
    if m:
        v = m.group(1).strip()
        if "logo:" in v and "http" in v:
            v = v[v.rfind("http"):].strip()
        return v
    return ""

def norm_tr(text):
    # Türkçe karakter + sembol farkını yok et: BİZİMKİLER = bizimkiler
    t = (text or "").upper()
    t = t.replace("İ", "I").replace("I", "I")
    t = t.replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U")
    t = t.replace("Ö", "O").replace("Ç", "C")
    t = re.sub(r'[^A-Z0-9]+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def parse_season_episode(name):
    m = re.search(r'(\d+)\s*\.\s*Sezon\s*-\s*(\d+)\s*\.\s*Bölüm', name, re.IGNORECASE)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r'S(\d+)\s*E(\d+)', name, re.IGNORECASE)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None, None

def load_yaml_manual():
    series = []
    cur = {}
    with open(YAML_FILE, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("- name:"):
                if cur.get("url"):
                    series.append(cur)
                cur = {}
                v = line.split(":", 1)[1].strip().strip('"').strip("'")
                cur["name"] = v
            elif line.startswith("group:"):
                v = line.split(":", 1)[1].strip().strip('"').strip("'")
                cur["group"] = v
            elif line.startswith("logo:"):
                v = line.split(":", 1)[1].strip()
                v = v.replace('logo:', '').strip().strip('"').strip("'")
                if "http" in v:
                    v = v[v.rfind("http"):]
                cur["logo"] = v
            elif line.startswith("url:"):
                v = line.split(":", 1)[1].strip().strip('"').strip("'")
                cur["url"] = v
            elif line.startswith("aranacak:"):
                v = line.split(":", 1)[1].strip().strip('"').strip("'")
                cur["aranacak"] = v
    if cur.get("url"):
        series.append(cur)
    return series

def load_yaml():
    if HAS_YAML:
        try:
            with open(YAML_FILE, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if isinstance(data, dict) and data.get("series"):
                return data["series"]
        except Exception as e:
            print(f"[UYARI] YAML parse hatasi: {e}")
    return load_yaml_manual()

def fetch_m3u(url):
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or "utf-8"
    return normalize_m3u_lines(r.text.splitlines())

def clean_old_groups(lines, series_list):
    # Sadece hedef grup + o dizinin aranacak ismini sil
    # Başka diziye dokunmaz
    lines = normalize_m3u_lines(lines)
    out = []
    skip = False
    target_groups = set(str(s.get("group", "")).strip() for s in series_list)
    # aranacak listesi: her dizi için ayrı
    filters = []
    for s in series_list:
        a = str(s.get("aranacak", "") or s.get("name", "")).strip()
        filters.append((str(s.get("group", "")).strip(), norm_tr(a)))
    for line in lines:
        if line.startswith("#EXTINF"):
            g = get_group(line)
            ch = get_channel_name(line)
            n_ch = norm_tr(ch)
            should_skip = g in target_groups
            if not should_skip:
                for grp, a_norm in filters:
                    # Eski kayıtta grup farklı ama isim bu diziyse sil
                    # Örn: eski BİZİMKİLER 1.Sezon grubu
                    if a_norm and a_norm in n_ch:
                        # Ama başka hedef grubun içindeyse silme
                        # Çünkü o başka dizinin grubudur
                        if g not in target_groups:
                            should_skip = True
                            break
            skip = should_skip
            if not skip:
                out.append(line)
        else:
            if skip:
                continue
            out.append(line)
    return out

def insert_into_group(lines, group, records):
    # Grubun sonuna ekle, grup yoksa en sona ekle
    last_inf_idx = -1
    last_url_idx = -1
    for idx, line in enumerate(lines):
        if line.startswith("#EXTINF") and get_group(line) == group:
            last_inf_idx = idx
    if last_inf_idx == -1:
        lines.extend(records)
        return lines
    # O grubun son EXTINF'inin URL'sini bul
    j = last_inf_idx + 1
    while j < len(lines):
        nxt = lines[j].strip()
        if nxt.startswith("#EXTINF"):
            break
        if nxt and not nxt.startswith("#"):
            last_url_idx = j
            break
        j += 1
    insert_at = (last_url_idx + 1) if last_url_idx != -1 else (last_inf_idx + 1)
    lines[insert_at:insert_at] = records
    return lines

def make_records(src_lines, name, group, logo="", aranacak=""):
    src_lines = normalize_m3u_lines(src_lines)
    yaml_logo = (logo or "").strip()
    if "logo:" in yaml_logo and "http" in yaml_logo:
        yaml_logo = yaml_logo[yaml_logo.rfind("http"):].strip()

    aranacak_norm = norm_tr(aranacak or name)
    # aranacak virgülle birden fazla olabilir: "HIRSIZ POLIS, HIRSIZ"
    aranacak_list = [norm_tr(x) for x in str(aranacak or name).split(",") if x.strip()]

    records = []
    count = 0
    skipped = 0
    i = 0
    while i < len(src_lines):
        line = src_lines[i].strip()
        if not line.startswith("#EXTINF"):
            i += 1
            continue
        raw_name = get_channel_name(line)

        # === ARANACAK FİLTRESİ ===
        # Kaynak arşivse, sadece bu diziyi al
        if aranacak_list:
            n_raw = norm_tr(raw_name)
            n_group_src = norm_tr(get_group(line))
            hit = False
            for a in aranacak_list:
                if a and (a in n_raw or a in n_group_src):
                    hit = True
                    break
            if not hit:
                # Bu satır + URL'sini atla
                j = i + 1
                while j < len(src_lines) and not src_lines[j].strip().startswith("#EXTINF"):
                    j += 1
                skipped += 1
                i = j
                continue

        sezon, bolum = parse_season_episode(raw_name)
        if sezon is not None:
            new_name = f"{name} S{sezon:02d} E{bolum:02d}"
        else:
            if not raw_name:
                i += 1
                continue
            new_name = f"{name} - {raw_name}"

        final_logo = yaml_logo if yaml_logo else get_source_logo(line)
        new_inf = (
            f'#EXTINF:-1 '
            f'tvg-name="{new_name}" '
            f'tvg-logo="{final_logo}" '
            f'group-title="{group}",'
            f'{new_name}'
        )
        url = ""
        j = i + 1
        while j < len(src_lines):
            nxt = src_lines[j].strip()
            if nxt.startswith("#EXTINF"):
                break
            if nxt and not nxt.startswith("#"):
                if re.match(r'^(https?|rtmp|rtsp|ftp)://', nxt, re.IGNORECASE):
                    url = nxt
                    break
                else:
                    j += 1
                    continue
            j += 1
        if url:
            records.append(new_inf)
            records.append(url)
            count += 1
        i = j if j > i else i + 1
    return records, count, skipped

def main():
    print("=======================================================")
    print("MIRTI68 - DIZILER YAML + ARANACAK + GRUP ICINE EKLEME")
    print("=======================================================")
    if not os.path.exists(YAML_FILE):
        print(f"[HATA] {YAML_FILE} bulunamadi!")
        return
    if not os.path.exists(M3U_FILE):
        print(f"[HATA] {M3U_FILE} bulunamadi!")
        return
    series_list = load_yaml()
    series_list = [
        s for s in series_list
        if isinstance(s, dict) and s.get("name") and s.get("group") and s.get("url")
    ]
    if not series_list:
        print("[HATA] Gecerli dizi kaydi bulunamadi!")
        return
    print(f"[BILGI] {len(series_list)} dizi bulundu.")
    with open(M3U_FILE, encoding="utf-8-sig") as f:
        lines = [l.rstrip("\r\n") for l in f]
    try:
        shutil.copy2(M3U_FILE, M3U_FILE + ".bak")
        print("[YEDEK] mirti68.m3u.bak olusturuldu.")
    except Exception as e:
        print(f"[UYARI] Yedek olusturulamadi: {e}")

    lines = clean_old_groups(lines, series_list)
    if not lines or not lines[0].strip().startswith("#EXTM3U"):
        lines.insert(0, "#EXTM3U")

    basarili = 0
    hatali = 0
    toplam = 0
    for sira, s in enumerate(series_list, 1):
        name = str(s["name"]).strip()
        group = str(s["group"]).strip()
        url = str(s["url"]).strip()
        logo = str(s.get("logo", "") or "").strip()
        aranacak = str(s.get("aranacak", "") or name).strip()
        if "logo:" in logo and "http" in logo:
            logo = logo[logo.rfind("http"):]
        print(f"\n[{sira}/{len(series_list)}] -> {name} | aranacak: {aranacak}")
        try:
            src_lines = fetch_m3u(url)
        except Exception as e:
            print(f"  [ATLANDI] {e}")
            hatali += 1
            continue
        if not src_lines:
            print("  [ATLANDI] Kaynak bos.")
            hatali += 1
            continue
        try:
            records, count, skipped = make_records(src_lines, name, group, logo, aranacak)
        except Exception as e:
            print(f"  [ATLANDI] Kayit hatasi: {e}")
            hatali += 1
            continue
        if not records:
            print(f"  [ATLANDI] Bolum bulunamadi. Atlanan: {skipped}")
            hatali += 1
            continue
        lines = insert_into_group(lines, group, records)
        toplam += count
        basarili += 1
        print(f"  [OK] {count} bolum eklendi, {skipped} farkli dizi atlandi -> grubun icine yazildi.")
    with open(M3U_FILE, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    print("\n=======================================================")
    print(f"Basarili: {basarili} | Atlanan: {hatali} | Toplam bolum: {toplam}")
    print("=======================================================")

if __name__ == "__main__":
    main()
