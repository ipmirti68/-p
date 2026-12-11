# dz.py - Dizilla -> dizi.m3u - 【entity-GITHUB¦canonical_name=GitHub】'DA CALISIR
# Kaynak: dizilla.la eklenti mantigi
# Kart: a.pcard | Bolum: JSON-LD TVSeries | Kaynak: "sources":[ pichive
# Calistir: python dz.py

import re
import os
import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit, quote

BASE_URL = "https://dizilla.la"
CIKTI = "dizi.m3u"
CALISMAYAN = "dz_calismayan.txt"
GRUP_PREFIX = "DIZI - "

# Isim yazma, hepsini cek
DIZILER = []
ARSIVDEN_AL = 500

# Eklentideki kataloglar
ROWS = [
    ("Yabancı Diziler", "/yabanci-dizi-izle"),
    ("Yerli Diziler", "/yerli-dizi-izle"),
    ("K-Drama", "/kdrama-izle"),
    ("Tüm Diziler", "/dizi-izle"),
    ("Anime", "/anime-izle"),
    ("Türkçe Dublaj", "/turkce-dublaj-dizi-izle"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": BASE_URL + "/",
}
SESS = requests.Session()
SESS.headers.update(HEADERS)

def get(url, referer=None):
    h = dict(HEADERS)
    if referer:
        h["Referer"] = referer
    r = SESS.get(url, headers=h, timeout=30)
    print(f"[get] {r.status_code} | {len(r.text)} karakter | {url}")
    r.raise_for_status()
    return r

def temiz_ad(ad):
    return re.sub(r"\s+", " ", str(ad or "").strip().upper())

def bolum_kodu(s, b):
    return f"S{int(s):02d}E{int(b):02d}"

def mevcut_oku():
    kayit = set()
    satirlar = []
    if os.path.exists(CIKTI):
        with open(CIKTI, "r", encoding="utf-8", errors="ignore") as f:
            satirlar = f.read().splitlines()
        for i, s in enumerate(satirlar):
            if s.startswith("#EXTINF"):
                url = satirlar[i+1].strip() if i+1 < len(satirlar) else ""
                isim = s.rsplit(",", 1)[-1].strip() if "," in s else ""
                kayit.add((isim, url))
    return satirlar, kayit

# --- Eklentiden: kart parser ---
def kartlar(html):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    seen = set()
    for card in soup.select("a.pcard"):
        path = urljoin(BASE_URL, card.get("href") or "")
        if not path or path in seen:
            continue
        title = ""
        t = card.select_one("span.mvk-t")
        if t:
            title = t.get_text(" ", strip=True)
        if not title:
            title = (card.get("title") or "").strip()
        if not title:
            continue
        poster = ""
        img = card.select_one("img")
        if img:
            for attr in ("data-src", "data-lazy-src", "data-original", "src"):
                v = img.get(attr)
                if v and not v.startswith("data:image"):
                    poster = urljoin(BASE_URL, v)
                    break
        out.append((temiz_ad(title), urlsplit(path).path, poster))
        seen.add(path)
    return out

def arsiv_dizileri(limit):
    diziler = []
    for ad, route in ROWS:
        print(f"\n[KATALOG] {ad} -> {route}")
        sayfa = 1
        while len(diziler) < limit:
            url = BASE_URL + route + (f"?page={sayfa}" if sayfa > 1 else "")
            try:
                html = get(url).text
            except Exception as e:
                print(f"[KATALOG] HATA {route} sayfa {sayfa}: {e}")
                break
            kart = kartlar(html)
            print(f"[KATALOG] {ad} sayfa {sayfa} -> {len(kart)} kart")
            if not kart:
                break
            yeni_var = False
            for title, yol, poster in kart:
                if all(d[1] != yol for d in diziler):
                    diziler.append((title, yol))
                    yeni_var = True
                    print(f"  [+] {title} (toplam {len(diziler)})")
                    if len(diziler) >= limit:
                        break
            if not yeni_var:
                break
            soup = BeautifulSoup(html, "html.parser")
            if not soup.select_one('a[rel="next"]'):
                break
            sayfa += 1
            if sayfa > 100:
                break
        if len(diziler) >= limit:
            break
    return diziler

# --- Eklentiden: JSON-LD ---
def _find_tvseries(v):
    found = []
    if isinstance(v, list):
        for x in v:
            found.extend(_find_tvseries(x))
    elif isinstance(v, dict):
        t = v.get("@type")
        if t == "TVSeries" or (isinstance(t, list) and "TVSeries" in t):
            found.append(v)
        if v.get("@graph"):
            found.extend(_find_tvseries(v.get("@graph")))
    return found

def _as_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        return [v]
    return []

def dizi_bolumleri(dizi_ad, dizi_yolu):
    url = urljoin(BASE_URL, dizi_yolu)
    html = get(url).text
    soup = BeautifulSoup(html, "html.parser")
    data = {}
    for script in soup.select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text()
        if not raw.strip():
            continue
        try:
            d = json.loads(raw)
        except Exception:
            continue
        f = _find_tvseries(d)
        if f:
            data = f[0]
            break
    if not data:
        raise ValueError("JSON-LD TVSeries bulunamadi")
    poster = data.get("image") or ""
    if isinstance(poster, dict):
        poster = poster.get("url") or ""
    elif isinstance(poster, list):
        poster = poster[0] if poster else ""
        if isinstance(poster, dict):
            poster = poster.get("url") or ""
    if not poster:
        img = soup.select_one("img")
        if img:
            poster = img.get("data-src") or img.get("src") or ""
    poster = urljoin(BASE_URL, poster) if poster else ""
    bolumler = []
    seen = set()
    for si, season in enumerate(_as_list(data.get("containsSeason")), 1):
        if not isinstance(season, dict):
            continue
        sn = season.get("seasonNumber", si)
        for ei, ep in enumerate(_as_list(season.get("episode")), 1):
            if not isinstance(ep, dict):
                continue
            yol = urlsplit(urljoin(BASE_URL, ep.get("url") or "")).path
            if not yol or yol in seen:
                continue
            en = ep.get("episodeNumber", ei)
            bolumler.append((int(sn), int(en), yol))
            seen.add(yol)
    return sorted(bolumler), poster

# --- Eklentiden: sources ---
def _balanced(text, start, opening, closing):
    if start < 0 or start >= len(text) or text[start] != opening:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == opening:
            depth += 1
        elif c == closing:
            depth -= 1
            if depth == 0:
                return text[start:i+1]
    return None

def _json_array_after(text, marker):
    pos = 0
    while True:
        f = text.find(marker, pos)
        if f < 0:
            return None
        start = f + len(marker) - 1
        raw = _balanced(text, start, "[", "]")
        if raw:
            try:
                return json.loads(raw)
            except Exception:
                pass
        pos = start + 1

def pichive_m3u8(bolum_yolu):
    url = urljoin(BASE_URL, bolum_yolu)
    html = get(url, referer=BASE_URL).text.replace('\\"', '"')
    players = _json_array_after(html, '"sources":[')
    if not isinstance(players, list):
        return None
    for item in players:
        if not isinstance(item, dict) or item.get("trailer"):
            continue
        src = (item.get("src") or "").strip()
        if not src.startswith(("https://", "http://")):
            continue
        host = (urlsplit(src).hostname or "").lower()
        if not (host == "pichive.online" or host.endswith(".pichive.online")):
            continue
        # Pichive sayfasini ac, icindeki m3u8'i bul
        try:
            ph = get(src, referer=BASE_URL + "/").text
            m = re.findall(r"https?://[^\s\"'<>]+\.m3u8[^\s\"'<>]*", ph)
            if m:
                return m[0]
            # Bazen direkt m3u8 doner
            if ph.lstrip().startswith("#EXTM3U"):
                return src
        except Exception as e:
            print(f"  [pichive] acilamadi: {e}")
            continue
    return None

def main():
    diziler = list(DIZILER) if DIZILER else arsiv_dizileri(ARSIVDEN_AL)
    print(f"\n[TOPLAM DIZI] {len(diziler)}")
    if not diziler:
        print("Hic dizi bulunamadi.")
        return
    satirlar, kayit = mevcut_oku()
    yeni = []
    calismayan = []
    for dizi_ad, dizi_yolu in diziler:
        dizi_ad = temiz_ad(dizi_ad)
        print(f"\n[DIZI] {dizi_ad} -> {dizi_yolu}")
        try:
            bolumler, poster = dizi_bolumleri(dizi_ad, dizi_yolu)
        except Exception as e:
            print(f"[{dizi_ad}] Hata: {e}")
            calismayan.append(f"{dizi_ad} | {e}")
            continue
        print(f"[{dizi_ad}] {len(bolumler)} bolum")
        grup = GRUP_PREFIX + dizi_ad
        for sezon, bolum, bolum_yolu in bolumler:
            isim = f"{dizi_ad} {bolum_kodu(sezon, bolum)}"
            try:
                m3u8 = pichive_m3u8(bolum_yolu)
            except Exception as e:
                print(f"  [-] {isim} {e}")
                calismayan.append(f"{isim} | {e}")
                continue
            if not m3u8:
                print(f"  [-] {isim} kaynak yok")
                calismayan.append(f"{isim} | kaynak yok")
                continue
            if (isim, m3u8) in kayit:
                continue
            yeni.append(f'#EXTINF:-1 tvg-logo="{poster}" group-title="{grup}",{isim}')
            yeni.append(m3u8)
            kayit.add((isim, m3u8))
            print(f"  [+] {isim}")
    if yeni:
        if not satirlar:
            satirlar = ["#EXTM3U"]
        satirlar = satirlar + yeni
        with open(CIKTI, "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + "\n")
        print(f"\n[TAMAM] {len(yeni)//2} bolum eklendi -> {CIKTI}")
    else:
        print("\n[TAMAM] Yeni bolum eklenmedi")
    if calismayan:
        with open(CALISMAYAN, "w", encoding="utf-8") as f:
            f.write("\n".join(calismayan))

if __name__ == "__main__":
    main()
