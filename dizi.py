import re
import os
import sys
import html
import json
import subprocess
import unicodedata
import requests

KAYNAK = "https://raw.githubusercontent.com/kimbumuratyavuz/capcanli/refs/heads/main/dizi.m3u"
DDIZI = "https://www.ddizi.im"
OUT_DIR = "dizi"

HEADERS = {"User-Agent": "Mozilla/5.0"}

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
    return re.sub(r"\s+", " ", t).strip() or "Dizi"

def load_queries():
    if len(sys.argv) > 1:
        return [a.strip() for a in sys.argv[1:] if a.strip()]
    for fname in ["diziler.txt", "DIZILER.txt"]:
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                qs = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            if qs: return qs
    return []

def parse_m3u(text):
    lines = text.splitlines()
    items = []
    i, idx = 0, 0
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
                items.append({"idx": idx, "group": group, "logo": logo, "tvg_id": tvg_id, "name": html.unescape(name), "url": url})
                idx += 1
            i = j
        i += 1
    return items

def season_episode(name, group, url):
    text = f"{group} {name} {url}"
    m = re.search(r"[Ss](\d{1,2})\s*[Ee](\d{1,3})", text)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d{1,2})\s*\.?\s*sezon\s*(\d{1,3})\s*\.?\s*bölüm", text, re.I)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r"(?:bölüm|bolum|episode|ep)\s*(\d{1,3})", text, re.I)
    if m: return 1, int(m.group(1))
    return 0, 0

def series_name(group, name):
    base = group.strip() or name
    base = re.split(r"[Ss]\d{1,2}\s*[Ee]\d{1,3}", base)[0]
    base = re.split(r"\d{1,2}\s*\.?\s*sezon", base, flags=re.I)[0]
    base = re.split(r"\d{1,3}\s*\.?\s*bölüm", base, flags=re.I)[0]
    base = re.sub(r"^[^\wÇçĞğİıÖöŞşÜü]+", "", base)
    return re.sub(r"\s+", " ", base).strip(" -_—|•◆⭕") or name

# ---------- DDIZI.IM YEDEK ----------
def ddizi_son_bolum_url(dizi_adi):
    try:
        r = requests.get(DDIZI, headers=HEADERS, timeout=15, allow_redirects=True)
        # ACE sayfasına gittiyse boşa uğraşma
        if "ace" in r.url.lower() or "alliance" in r.text.lower()[:2000]:
            print(f"  [DDIZI] {DDIZI} ACE sayfasına yönleniyor, kapalı olabilir: {r.url}")
            return None
        print(f"  [DDIZI] site açık, {dizi_adi} aranıyor...")
        # Arama sayfası
        q = dizi_adi.lower().replace(" ", "-")
        # 1. Direkt son bölüm linkini dene: /diziler/.../dizi-adi-X-son-bolum-izle
        # 2. Site içi arama
        for search_url in [f"{DDIZI}/?s={q}", f"{DDIZI}/diziler", f"{DDIZI}/arama/{q}"]:
            try:
                sr = requests.get(search_url, headers=HEADERS, timeout=15)
                if sr.status_code != 200:
                    continue
                target = norm(dizi_adi)
                candidates = []
                for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]+)</a>', sr.text):
                    href, title = m.group(1), m.group(2).strip()
                    if "son-bolum" in href.lower() and target in norm(title):
                        full = href if href.startswith("http") else DDIZI + href
                        candidates.append(full)
                if candidates:
                    # En sonuncuyu al
                    ep_page = candidates[-1]
                    print(f"  [DDIZI] bölüm sayfası: {ep_page}")
                    pr = requests.get(ep_page, headers=HEADERS, timeout=15)
                    # Sayfadaki iframe / video linkini yt-dlp ile çöz
                    out = subprocess.run(["yt-dlp", "--no-warnings", "-j", "--no-playlist", ep_page],
                                         capture_output=True, text=True, timeout=40)
                    if out.stdout.strip():
                        d = json.loads(out.stdout.strip().splitlines()[0])
                        url = d.get("url") or ""
                        if url:
                            return url
                    # yt-dlp çözemezse sayfadaki m3u8/mp4'ü ara
                    for mm in re.finditer(r'https?://[^\s"\'\\<>]+\.(?:m3u8|mp4)(?:\?[^\s"\'\\<>]*)?', pr.text):
                        return mm.group(0)
            except Exception:
                continue
    except Exception as e:
        print(f"  [DDIZI] hata: {e}")
    return None

def main():
    queries = load_queries()
    if not queries:
        print('Kullanım: python dizi.py "Uzak Sehir"')
        sys.exit(0)
    print(f"[KAYNAK] {KAYNAK}")
    r = requests.get(KAYNAK, timeout=60, headers=HEADERS)
    r.raise_for_status()
    items = parse_m3u(r.text)
    print(f"[KAYNAK] {len(items)} bölüm okundu")

    eksikler = []
    for q in queries:
        qn = norm(q)
        matched = []
        seen = set()
        for it in items:
            sname = series_name(it["group"], it["name"])
            if qn in norm(sname) or qn in norm(it["name"]) or qn in norm(it["group"]):
                if it["url"] in seen: continue
                seen.add(it["url"])
                s, e = season_episode(it["name"], it["group"], it["url"])
                matched.append({"idx": it["idx"], "series": sname, "season": s, "episode": e, "logo": it["logo"], "tvg_id": it["tvg_id"], "url": it["url"], "raw_name": it["name"]})

        url = None
        show_title = q
        logo, tvg_id = "", ""
        s_num, e_num = 0, 0
        name_out = ""

        if matched:
            last = max(matched, key=lambda x: (x["season"], x["episode"], x["idx"]))
            url = last["url"]
            show_title = last["series"] or q
            logo, tvg_id = last["logo"], last["tvg_id"]
            s_num, e_num = last["season"], last["episode"]
            name_out = f"S{s_num:02d}E{e_num:02d} - SON BOLUM" if (s_num or e_num) else f"{show_title} - SON BOLUM"
            print(f"[CAPCANLI] {q} -> {name_out}")
        else:
            print(f"[CAPCANLI] {q} yok, ddizi.im deneniyor...")
            dd_url = ddizi_son_bolum_url(q)
            if dd_url:
                url = dd_url
                name_out = f"{q} - SON BOLUM (ddizi)"
                print(f"[DDIZI] {q} bulundu")
            else:
                print(f"[EKSİK] {q} - ne capcanli ne ddizi'de yok")
                eksikler.append(q)
                continue

        folder = safe_filename(show_title)
        first = folder[0].upper() if folder else "D"
        if not first.isalpha(): first = "#"
        d = os.path.join(OUT_DIR, first)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, folder + " Son Bolum.m3u")
        group_out = f"🟪◆ DIZI - {show_title.upper()}"
        lines = ["#EXTM3U", f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-logo="{logo}" group-title="{group_out}",{name_out}', url]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"[YAZILDI] {path}")

    if eksikler:
        with open("eksik_diziler.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(eksikler) + "\n")
        print(f"[EKSİK LİSTE] {eksikler}")

if __name__ == "__main__":
    main()
