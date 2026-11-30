import re
import os
import sys
import html
import unicodedata
import requests

# Buraya kendi bildiğin başka dizi kaynaklarını ekleyebilirsin
KAYNAKLAR = [
    "https://raw.githubusercontent.com/kimbumuratyavuz/capcanli/refs/heads/main/dizi.m3u",
    # Örnek: "https://raw.githubusercontent.com/...../dizi.m3u",
]

OUT_DIR = "dizi"

def tr_to_en(s):
    if not s: return ""
    s = str(s)
    mp = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")
    s = s.translate(mp)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s

def norm(s):
    return re.sub(r"[^a-z0-9]", "", tr_to_en(s).lower())

def safe_filename(title):
    t = re.sub(r"[^A-Za-z0-9 ]+", " ", tr_to_en(title))
    t = re.sub(r"\s+", " ", t).strip()
    return t or "Dizi"

def load_queries():
    if len(sys.argv) > 1:
        return [a.strip() for a in sys.argv[1:] if a.strip()]
    for fname in ["diziler.txt", "DIZILER.txt"]:
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                qs = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            if qs: return qs
    return []

def load_extra_sources():
    # kaynaklar.txt varsa oradakileri de ekle, her satıra 1 M3U linki
    if os.path.exists("kaynaklar.txt"):
        with open("kaynaklar.txt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and line.startswith("http"):
                    if line not in KAYNAKLAR:
                        KAYNAKLAR.append(line)
    return KAYNAKLAR

def parse_m3u(text):
    lines = text.splitlines()
    items = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("#EXTINF"):
            group = re.search(r'group-title="([^"]*)"', line)
            logo = re.search(r'tvg-logo="([^"]*)"', line)
            tvg_id = re.search(r'tvg-id="([^"]*)"', line)
            group = group.group(1) if group else ""
            logo = logo.group(1) if logo else ""
            tvg_id = tvg_id.group(1) if tvg_id else ""
            name = line.split(",", 1)[1].strip() if "," in line else ""
            url = ""
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if nxt and not nxt.startswith("#"):
                    url = nxt
                    break
                j += 1
            if url:
                items.append({"group": group, "logo": logo, "tvg_id": tvg_id, "name": html.unescape(name), "url": url})
            i = j
        i += 1
    return items

def season_episode(name, group):
    text = f"{group} {name}"
    m = re.search(r"[Ss](\d{1,2})\s*[Ee](\d{1,3})", text)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d{1,2})\s*\.?\s*sezon\s*(\d{1,3})\s*\.?\s*bölüm", text, re.I)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d{1,3})\s*\.?\s*bölüm", text, re.I)
    if m: return 1, int(m.group(1))
    return 1, 0

def series_name(group, name):
    base = group.strip() or name
    base = re.split(r"[Ss]\d{1,2}\s*[Ee]\d{1,3}", base)[0]
    base = re.split(r"\d{1,2}\s*\.?\s*sezon", base, flags=re.I)[0]
    base = re.split(r"\d{1,3}\s*\.?\s*bölüm", base, flags=re.I)[0]
    base = re.sub(r"^[^\wÇçĞğİıÖöŞşÜü]+", "", base)
    base = re.sub(r"\s+", " ", base).strip(" -_—|•◆⭕")
    return base.strip() or name

def main():
    queries = load_queries()
    if not queries:
        print('Kullanım: python dizi_son.py "Uzak Sehir"')
        sys.exit(0)

    sources = load_extra_sources()
    all_items = []
    for src in sources:
        try:
            print(f"[KAYNAK] {src}")
            r = requests.get(src, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            items = parse_m3u(r.text)
            print(f"  -> {len(items)} bölüm okundu")
            all_items.extend(items)
        except Exception as e:
            print(f"  -> HATA: {e}")

    eksikler = []
    for q in queries:
        qn = norm(q)
        matched = []
        seen = set()
        for it in all_items:
            sname = series_name(it["group"], it["name"])
            if norm(sname) == qn or qn in norm(sname):
                if it["url"] in seen: continue
                seen.add(it["url"])
                s, e = season_episode(it["name"], it["group"])
                matched.append({"series": sname, "season": s, "episode": e, "logo": it["logo"], "tvg_id": it["tvg_id"], "url": it["url"]})
        if not matched:
            print(f"[EKSİK] {q} - hiçbir kaynakta yok")
            eksikler.append(q)
            continue
        last = max(matched, key=lambda x: (x["season"], x["episode"]))
        show_title = last["series"]
        folder = safe_filename(show_title)
        first = folder[0].upper() if folder else "D"
        if not first.isalpha(): first = "#"
        d = os.path.join(OUT_DIR, first)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, folder + " Son Bolum.m3u")
        group_out = f"🟪◆ DIZI - {show_title.upper()}"
        name = f"S{last['season']:02d}E{last['episode']:02d} - SON BOLUM"
        lines = ["#EXTM3U", f'#EXTINF:-1 tvg-id="{last["tvg_id"]}" tvg-logo="{last["logo"]}" group-title="{group_out}",{name}', last["url"]]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"[SON BOLUM] {show_title} -> S{last['season']:02d}E{last['episode']:02d} : {path}")

    if eksikler:
        with open("eksik_diziler.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(eksikler) + "\n")
        print(f"\n[EKSİK LİSTE] {len(eksikler)} dizi bulunamadı -> eksik_diziler.txt")

if __name__ == "__main__":
    main()
