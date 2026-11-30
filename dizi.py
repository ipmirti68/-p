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
    if not s:
        return ""
    s = str(s)
    mp = str.maketrans(
        "çÇğĞıİöÖşŞüÜ",
        "cCgGiIoOsSuU"
    )
    s = s.translate(mp)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(
        c for c in s
        if not unicodedata.combining(c)
    )
    return s

def norm(s):
    return re.sub(
        r"[^a-z0-9]",
        "",
        tr_to_en(s).lower()
    )

def safe_filename(title):
    t = re.sub(
        r"[^A-Za-z0-9 ]+",
        " ",
        tr_to_en(title)
    )
    return re.sub(r"\s+", " ", t).strip() or "Dizi"

def load_queries():
    for fname in ["diziler.txt", "DIZILER.txt"]:
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                qs = [
                    l.strip()
                    for l in f
                    if l.strip()
                    and not l.strip().startswith("#")
                ]
            if qs:
                print(
                    f"[LISTE] {fname} bulundu: "
                    f"{len(qs)} dizi"
                )
                return qs
    if len(sys.argv) > 1:
        return [
            a.strip()
            for a in sys.argv[1:]
            if a.strip()
        ]
    return []

def parse_m3u(text):
    lines = text.splitlines()
    items = []
    i, idx = 0, 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("#EXTINF"):
            g = re.search(
                r'group-title="([^"]*)"',
                line
            )
            l = re.search(
                r'tvg-logo="([^"]*)"',
                line
            )
            t = re.search(
                r'tvg-id="([^"]*)"',
                line
            )
            group = g.group(1) if g else ""
            logo = l.group(1) if l else ""
            tvg_id = t.group(1) if t else ""
            name = ""
            if "," in line:
                name = line.split(",", 1)[1].strip()
            url = ""
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if nxt and not nxt.startswith("#"):
                    url = nxt
                    break
                j += 1
            if url:
                items.append({
                    "idx": idx,
                    "group": group,
                    "logo": logo,
                    "tvg_id": tvg_id,
                    "name": html.unescape(name),
                    "url": url
                })
                idx += 1
            i = j
        i += 1
    return items

def season_episode(name, group, url):
    text = f"{group} {name} {url}"
    m = re.search(
        r"[Ss](\d{1,2})\s*[Ee](\d{1,3})",
        text
    )
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(
        r"bolum\s*(\d{1,3})",
        tr_to_en(text).lower()
    )
    if m:
        return 1, int(m.group(1))
    return 0, 0

def clean_series_name(raw):
    # Grup: "DIZI - TASACAK BU DENIZ" -> "TASACAK BU DENIZ"
    s = tr_to_en(raw)
    s = re.sub(r"[^A-Za-z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    low = s.lower()
    for pref in [
        "dizi - ",
        "diziler - ",
        "dizi ",
        "diziler ",
        "dizi-",
    ]:
        if low.startswith(pref):
            s = s[len(pref):].strip()
            low = s.lower()
            break
    # "DIZI TASACAK" icinde geciyorsa da temizle
    s = re.sub(
        r"^dizi\s*[-–]\s*",
        "",
        s,
        flags=re.I
    )
    return s.strip()

def series_name(group, name):
    base = group.strip() or name
    base = re.split(
        r"[Ss]\d{1,2}\s*[Ee]\d{1,3}",
        base
    )[0]
    base = re.split(
        r"\d{1,3}\s*\.?\s*bolum",
        tr_to_en(base).lower()
    )[0]
    # Temizlemeden once orjinal buyuk harfli haliyle isle
    # clean_series_name tr_to_en yapiyor zaten
    cleaned = clean_series_name(base)
    if cleaned:
        return cleaned
    base2 = re.sub(r"\s+", " ", base).strip(" -_")
    return base2 or name

def find_matched(items, q):
    qn = norm(q)
    exact = []
    for it in items:
        sname = series_name(
            it["group"],
            it["name"]
        )
        if norm(sname) == qn:
            exact.append(it)
    if exact:
        return exact
    # Yedek: q, grup icinde tam kelime olarak geciyorsa
    partial = []
    for it in items:
        sname = series_name(
            it["group"],
            it["name"]
        )
        sn = norm(sname)
        if qn and qn in sn:
            # "tasacak" -> "tasacakbudeniz" gibi
            # cok kisa parca eslesmesin
            if len(qn) >= 6:
                partial.append(it)
    return partial

def ddizi_son_bolum_url(dizi_adi):
    try:
        r = requests.get(
            DDIZI,
            headers=HEADERS,
            timeout=15
        )
        if "ace" in r.url.lower():
            print("  [DDIZI] ACE sayfasina yonleniyor")
            return None
        print(
            f"  [DDIZI] site acik, "
            f"{dizi_adi} araniyor"
        )
        q = dizi_adi.lower().replace(" ", "-")
        target = norm(dizi_adi)
        for search_url in [
            f"{DDIZI}/?s={q}",
            f"{DDIZI}/diziler",
            f"{DDIZI}/arama/{q}"
        ]:
            try:
                sr = requests.get(
                    search_url,
                    headers=HEADERS,
                    timeout=15
                )
                if sr.status_code != 200:
                    continue
                cands = []
                pat = r'href="([^"]+)"[^>]*>([^<]+)</a>'
                for m in re.finditer(pat, sr.text):
                    href = m.group(1)
                    title = m.group(2).strip()
                    if "son-bolum" in href.lower():
                        if target in norm(title):
                            full = href
                            if not href.startswith("http"):
                                full = DDIZI + href
                            cands.append(full)
                if not cands:
                    continue
                ep_page = cands[-1]
                print(f"  [DDIZI] sayfa: {ep_page}")
                pr = requests.get(
                    ep_page,
                    headers=HEADERS,
                    timeout=15
                )
                # 1. Sayfadaki JS / video linkleri
                # file: "...m3u8", source: "...", videoUrl: "..."
                pats = [
                    r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?',
                    r'https?://[^\s"\'<>\\]+\.mp4(?:\?[^\s"\'<>\\]*)?',
                    r'file\s*:\s*["\']([^"\']+)["\']',
                    r'source\s*:\s*["\']([^"\']+)["\']',
                    r'videoUrl\s*:\s*["\']([^"\']+)["\']',
                    r'data-src\s*=\s*["\']([^"\']+)["\']',
                ]
                for p in pats:
                    for mm in re.finditer(p, pr.text):
                        u = mm.group(1) if mm.lastindex else mm.group(0)
                        if u and u.startswith("http"):
                            print(
                                "  [DDIZI] JS icinde bulundu: "
                                + u[:100]
                            )
                            return u
                # 2. iframe varsa dene
                pat2 = (
                    r'<iframe[^>]+src=["\']'
                    r'([^"\']+)["\']'
                )
                iframes = re.findall(
                    pat2,
                    pr.text,
                    re.I
                )
                print(f"  [DDIZI] iframe: {len(iframes)}")
                cands2 = []
                for src in iframes:
                    src = html.unescape(src)
                    if src.startswith("//"):
                        src = "https:" + src
                    if src.startswith("/"):
                        base = "/".join(
                            ep_page.split("/")[:3]
                        )
                        src = base + src
                    if src.startswith("http"):
                        cands2.append(src)
                cands2.append(ep_page)
                for cand in cands2:
                    out = subprocess.run(
                        [
                            "yt-dlp",
                            "-j",
                            "--no-playlist",
                            cand
                        ],
                        capture_output=True,
                        text=True,
                        timeout=40
                    )
                    if out.stdout.strip():
                        try:
                            d = json.loads(
                                out.stdout.strip().splitlines()[0]
                            )
                            url = d.get("url") or ""
                            if url:
                                return url
                        except Exception:
                            pass
            except Exception as e:
                print(f"  [DDIZI] arama hata: {e}")
                continue
    except Exception as e:
        print(f"  [DDIZI] hata: {e}")
    return None

def main():
    queries = load_queries()
    if not queries:
        print('Kullanim: python dizi.py')
        sys.exit(0)
    print(f"[KAYNAK] {KAYNAK}")
    r = requests.get(
        KAYNAK,
        timeout=60,
        headers=HEADERS
    )
    r.raise_for_status()
    items = parse_m3u(r.text)
    print(f"[KAYNAK] {len(items)} bolum okundu")
    eksikler = []
    yazilan = 0
    for q in queries:
        raw = find_matched(items, q)
        matched = []
        seen = set()
        for it in raw:
            if it["url"] in seen:
                continue
            seen.add(it["url"])
            s, e = season_episode(
                it["name"],
                it["group"],
                it["url"]
            )
            matched.append({
                "idx": it["idx"],
                "series": series_name(
                    it["group"],
                    it["name"]
                ),
                "season": s,
                "episode": e,
                "logo": it["logo"],
                "tvg_id": it["tvg_id"],
                "url": it["url"],
                "raw_name": it["name"]
            })
        url = None
        show_title = q
        logo, tvg_id = "", ""
        name_out = ""
        if matched:
            print(
                f"[BULUNDU] {q} -> "
                f"{len(matched)} aday"
            )
            last = max(
                matched,
                key=lambda x: (
                    x["season"],
                    x["episode"],
                    x["idx"]
                )
            )
            url = last["url"]
            show_title = last["series"] or q
            logo = last["logo"]
            tvg_id = last["tvg_id"]
            sn = last["season"]
            en = last["episode"]
            if sn or en:
                name_out = (
                    f"S{sn:02d}E{en:02d} - SON BOLUM"
                )
            else:
                name_out = f"{show_title} - SON BOLUM"
            print(f"[CAPCANLI] {q} -> {name_out}")
        else:
            print(
                f"[CAPCANLI] {q} yok, "
                "ddizi deneniyor"
            )
            dd_url = ddizi_son_bolum_url(q)
            if dd_url:
                url = dd_url
                name_out = f"{q} - SON BOLUM (ddizi)"
                print(f"[DDIZI] {q} bulundu")
            else:
                print(f"[EKSIK] {q}")
                eksikler.append(q)
                continue
        folder = safe_filename(show_title)
        first = folder[0].upper() if folder else "D"
        if not first.isalpha():
            first = "#"
        d = os.path.join(OUT_DIR, first)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(
            d,
            folder + " Son Bolum.m3u"
        )
        group_out = f"DIZI - {show_title.upper()}"
        lines = [
            "#EXTM3U",
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-logo="{logo}" '
            f'group-title="{group_out}",{name_out}',
            url
        ]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"[YAZILDI] {path}")
        yazilan += 1
    if eksikler:
        with open(
            "eksik_diziler.txt",
            "w",
            encoding="utf-8"
        ) as f:
            f.write("\n".join(eksikler) + "\n")
        print(f"[EKSIK LISTE] {eksikler}")
    print(f"[BITTI] {yazilan} / {len(queries)}")

if __name__ == "__main__":
    main()
