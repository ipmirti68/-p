# dz.py - DiziPal -> dizi.m3u - 【entity-GITHUB¦canonical_name=GitHub】'DA CALISIR
# DiziBox gibi server engeli yok
# Calistir: python dz.py / Workflow DZ

import re
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit

# Adres degisirse SADECE burayi degistir
BASE_URL = "https://dizipal1514.com"
CIKTI = "dizi.m3u"
CALISMAYAN = "dz_calismayan.txt"
GRUP_PREFIX = "DIZI - "

DIZILER = []
ARSIVDEN_AL = 500

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9",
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
    return re.sub(r"\s+", " ", ad.strip().upper())

def bolum_kodu(s, b):
    return f"S{int(s):02d}E{int(b):02d}"

def sayi(p, v, d=None):
    m = re.search(p, str(v or ""), re.I)
    return int(m.group(1)) if m else d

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

def arsiv_dizileri(limit):
    diziler = []
    # DiziPal: /diziler/ + sayfalama
    sayfa = 1
    while len(diziler) < limit:
        url = f"{BASE_URL}/diziler/" if sayfa == 1 else f"{BASE_URL}/diziler/page/{sayfa}/"
        print(f"[ARSIV] Sayfa {sayfa}: {url}")
        try:
            doc = BeautifulSoup(get(url).text, "html.parser")
        except Exception as e:
            print(f"[ARSIV] HATA: {e}")
            break
        # DiziPal kartlari + genel link taramasi
        adaylar = []
        for a in doc.select("a[href]"):
            href = a.get("href") or ""
            yol = urlsplit(urljoin(url, href)).path
            # /dizi/xxx veya /diziler/xxx tek katmanli
            if "/dizi/" in yol or yol.startswith("/diziler/"):
                if yol.count("/") == 2 or yol.count("/") == 3:
                    ad = temiz_ad(a.get_text(" ", strip=True))
                    if ad and len(ad) > 1 and len(ad) < 80:
                        adaylar.append((ad, yol))
        print(f"[ARSIV] {len(adaylar)} aday link")
        if not adaylar:
            break
        yeni_var = False
        for ad, yol in adaylar:
            if yol.endswith("/diziler/") or yol.endswith("/diziler"):
                continue
            if all(d[1] != yol for d in diziler):
                diziler.append((ad, yol))
                yeni_var = True
                print(f"  [+] {ad} -> {yol} (toplam {len(diziler)})")
                if len(diziler) >= limit:
                    break
        if not yeni_var:
            print("[ARSIV] Yeni yok, bitti")
            break
        sayfa += 1
        if sayfa > 100:
            break
    return diziler

def dizi_bolumleri(dizi_ad, dizi_yolu):
    url = urljoin(BASE_URL, dizi_yolu)
    doc = BeautifulSoup(get(url).text, "html.parser")
    poster = ""
    og = doc.select_one('meta[property="og:image"]')
    if og and og.get("content"):
        poster = og["content"].strip()
    bolumler = []
    for a in doc.select("a[href]"):
        href = a.get("href") or ""
        txt = a.get_text(" ", strip=True)
        yol = urlsplit(urljoin(url, href)).path
        # bolum linki: .../sezon-1-bolum-2 gibi
        if "bolum" not in yol.lower() and "bolum" not in txt.lower() and "episode" not in yol.lower():
            continue
        sezon = sayi(r"sezon-(\d+)", yol) or sayi(r"(\d+)\.\s*sezon", txt) or sayi(r"season-(\d+)", yol) or 1
        bolum = sayi(r"bolum-(\d+)", yol) or sayi(r"(\d+)\.\s*bölüm", txt) or sayi(r"episode-(\d+)", yol)
        if bolum is not None:
            bolumler.append((sezon, bolum, yol))
    gorulen = set()
    tek = []
    for b in sorted(set(bolumler), key=lambda x: (x[0], x[1])):
        if b[2] not in gorulen:
            gorulen.add(b[2])
            tek.append(b)
    return tek, poster

def video_m3u8(bolum_yolu):
    bolum_url = urljoin(BASE_URL, bolum_yolu)
    doc = BeautifulSoup(get(bolum_url, referer=BASE_URL + "/").text, "html.parser")
    # Sayfadaki tum m3u8 ve iframe'leri tara
    html = doc.decode() if hasattr(doc, "decode") else str(doc)
    m = re.findall(r"https?://[^\s\"'<>]+\.m3u8[^\s\"'<>]*", html)
    if m:
        return m[0]
    for iframe in doc.select("iframe[src]"):
        src = iframe.get("src") or ""
        if ".m3u8" in src:
            return urljoin(bolum_url, src)
    return None

def main():
    diziler = list(DIZILER) if DIZILER else arsiv_dizileri(ARSIVDEN_AL)
    print(f"[TOPLAM DIZI] {len(diziler)}")
    if not diziler:
        print("Hic dizi bulunamadi. Adres degismis olabilir, BASE_URL kontrol et.")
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
                m3u8 = video_m3u8(bolum_yolu)
            except Exception as e:
                print(f"  [-] {isim} {e}")
                calismayan.append(f"{isim} | {e}")
                continue
            if not m3u8:
                print(f"  [-] {isim} video yok")
                calismayan.append(f"{isim} | video yok")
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
