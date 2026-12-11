# dz.py - DiziBox -> dizi.m3u
# Isim yazma, arsivden TUM dizileri ceker
# Calistir: python dz.py
# Cikti: dizi.m3u

import re
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit, urlunsplit

BASE_URL = "https://www.dizibox.live"
CIKTI = "dizi.m3u"
CALISMAYAN = "dz_calismayan.txt"
GRUP_PREFIX = "DIZI - "

# BOS BIRAK - isim yazarsan sadece onlari ceker
DIZILER = []

# Arsivden kac dizi ceksin - 500 = hepsi
ARSIVDEN_AL = 500

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": BASE_URL + "/",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Cache-Control": "max-age=0",
}

SESS = requests.Session()
SESS.headers.update(HEADERS)

def get(url, referer=None):
    h = dict(HEADERS)
    if referer:
        h["Referer"] = referer
    try:
        r = SESS.get(url, headers=h, timeout=30)
        if r.status_code != 403:
            r.raise_for_status()
            return r
        print(f"[403] requests engellendi, Playwright: {url}")
    except Exception as e:
        print(f"[requests] hata: {e}, Playwright: {url}")
    return get_playwright(url)

def get_playwright(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(
            user_agent=HEADERS["User-Agent"],
            locale="tr-TR",
            extra_http_headers={"Accept-Language": "tr-TR,tr;q=0.9"},
        )
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        # Sayfa JS ile doluyor, bolum / arsiv kartlari gelene kadar bekle
        for sel in ["a.season-episode", "#page-archive article", ".col-1 article", "div#seasons-list a"]:
            try:
                page.wait_for_selector(sel, timeout=15000)
                print(f"[Playwright] selector geldi: {sel}")
                break
            except Exception:
                continue
        try:
            page.wait_for_timeout(3000)
        except Exception:
            pass
        # Asagiya kaydir, lazy kartlar gelsin
        try:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(2000)
        except Exception:
            pass
        html = page.content()
        final_url = page.url
        browser.close()

    class Resp:
        def __init__(self, text, url):
            self.text = text
            self.url = url
            self.status_code = 200
        def raise_for_status(self):
            pass

    if "Attention Required" in html[:5000] and "Cloudflare" in html:
        raise Exception("Playwright da Cloudflare engeli")
    print(f"[Playwright] OK: {final_url} | {len(html)} karakter")
    return Resp(html, final_url)

def temiz_ad(ad):
    ad = ad.strip().upper()
    ad = re.sub(r"\s+", " ", ad)
    return ad

def bolum_kodu(sezon, bolum):
    return f"S{int(sezon):02d}E{int(bolum):02d}"

def sayi(pattern, value, default=None):
    m = re.search(pattern, str(value or ""), re.I)
    return int(m.group(1)) if m else default

def mevcut_oku():
    kayit = set()
    satirlar = []
    if os.path.exists(CIKTI):
        with open(CIKTI, "r", encoding="utf-8", errors="ignore") as f:
            satirlar = f.read().splitlines()
        for i, s in enumerate(satirlar):
            if s.startswith("#EXTINF"):
                url = satirlar[i + 1].strip() if i + 1 < len(satirlar) else ""
                isim = s.rsplit(",", 1)[-1].strip() if "," in s else ""
                kayit.add((isim, url))
    return satirlar, kayit

def arsiv_dizileri(limit):
    diziler = []
    sayfa = 1
    while len(diziler) < limit:
        url = f"{BASE_URL}/dizi-arsivi/" if sayfa == 1 else f"{BASE_URL}/dizi-arsivi/page/{sayfa}/"
        print(f"[ARSIV] Sayfa {sayfa}: {url}")
        try:
            doc = BeautifulSoup(get(url).text, "html.parser")
        except Exception as e:
            print(f"[ARSIV] HATA sayfa {sayfa}: {e}")
            break
        kartlar = doc.select("#page-archive article.detailed-article, .col-1 article.detailed-article, article.detailed-article")
        print(f"[ARSIV] Sayfa {sayfa} -> {len(kartlar)} kart")
        if not kartlar:
            break
        yeni_var = False
        for kart in kartlar:
            a = kart.select_one("h3 a")
            if not a or not a.get("href"):
                continue
            yol = urlsplit(urljoin(url, a["href"])).path
            if not yol.startswith("/diziler/"):
                continue
            ad = temiz_ad(a.get_text(" ", strip=True))
            if ad and all(d[1] != yol for d in diziler):
                diziler.append((ad, yol))
                yeni_var = True
                print(f"  [+] {ad} -> {yol} (toplam {len(diziler)})")
                if len(diziler) >= limit:
                    break
        if not yeni_var:
            print("[ARSIV] Yeni dizi yok, arsiv bitti")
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
    if not poster:
        img = doc.select_one("div.tv-overview figure img")
        if img:
            poster = img.get("data-src") or img.get("src") or ""
    bolumler = []

    def topla(d, base):
        for a in d.select("a.season-episode"):
            href = a.get("href")
            if not href:
                continue
            yol = urlsplit(urljoin(base, href)).path
            etiket = a.get_text(" ", strip=True)
            sezon = sayi(r"(\d+)\.\s*Sezon", etiket) or sayi(r"(\d+)-sezon", yol) or 1
            bolum = sayi(r"(\d+)\.\s*Bölüm", etiket) or sayi(r"(\d+)-bolum", yol)
            if bolum is not None:
                bolumler.append((sezon, bolum, yol))

    topla(doc, url)
    for a in doc.select("div#seasons-list a"):
        href = a.get("href")
        if not href:
            continue
        yol = urlsplit(urljoin(url, href)).path
        if yol == urlsplit(url).path:
            continue
        try:
            d2 = BeautifulSoup(get(urljoin(BASE_URL, yol)).text, "html.parser")
            topla(d2, urljoin(BASE_URL, yol))
        except Exception as e:
            print(f"[{dizi_ad}] Sezon sayfasi atlandi {yol}: {e}")
    gorulen = set()
    tek = []
    for b in sorted(set(bolumler), key=lambda x: (x[0], x[1])):
        if b[2] not in gorulen:
            gorulen.add(b[2])
            tek.append(b)
    return tek, poster

def dbx_m3u8(bolum_yolu):
    bolum_url = urljoin(BASE_URL, bolum_yolu)
    doc = BeautifulSoup(get(bolum_url, referer=BASE_URL + "/").text, "html.parser")
    iframe = doc.select_one("div#video-area iframe[src]")
    if not iframe:
        return None
    player_url = urljoin(bolum_url, iframe.get("src"))
    if "/player/king/king.php" not in urlsplit(player_url).path:
        return None
    player_url = player_url.replace("king.php?v=", "king.php?wmode=opaque&v=", 1)
    pdoc = BeautifulSoup(get(player_url, referer=bolum_url).text, "html.parser")
    iframe2 = pdoc.select_one("div#Player iframe[src]")
    if not iframe2:
        return None
    embed = urljoin(player_url, iframe2.get("src"))
    u = urlsplit(embed)
    if u.hostname != "dbx.molystream.org" or not u.path.startswith("/embed/"):
        return None
    endpoint = urlunsplit((u.scheme, u.netloc, u.path.rstrip("/").removesuffix("/q/1") + "/q/1", u.query, ""))
    r = get(endpoint)
    if not r.text.lstrip("\ufeff \r\n\t").startswith("#EXTM3U"):
        return None
    return endpoint

def main():
    if DIZILER:
        diziler = list(DIZILER)
        print(f"[MOD] Elle liste: {len(diziler)} dizi")
    else:
        print("[MOD] Isim yok, arsivden TUM diziler cekiliyor")
        diziler = arsiv_dizileri(ARSIVDEN_AL)
    print(f"[TOPLAM DIZI] {len(diziler)}")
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
            print(f"[{dizi_ad}] Bolum listesi alinamadi: {e}")
            calismayan.append(f"{dizi_ad} | LISTE HATA | {e}")
            continue
        print(f"[{dizi_ad}] {len(bolumler)} bolum bulundu")
        grup = GRUP_PREFIX + dizi_ad
        for sezon, bolum, bolum_yolu in bolumler:
            kod = bolum_kodu(sezon, bolum)
            isim = f"{dizi_ad} {kod}"
            try:
                m3u8 = dbx_m3u8(bolum_yolu)
            except Exception as e:
                print(f"  [-] {isim} hata: {e}")
                calismayan.append(f"{isim} | {bolum_yolu} | {e}")
                continue
            if not m3u8:
                print(f"  [-] {isim} DBX yok, atlandi")
                calismayan.append(f"{isim} | {bolum_yolu} | DBX yok")
                continue
            if (isim, m3u8) in kayit:
                print(f"  [=] {isim} zaten var")
                continue
            extinf = f'#EXTINF:-1 tvg-logo="{poster}" group-title="{grup}",{isim}'
            yeni.append(extinf)
            yeni.append(m3u8)
            kayit.add((isim, m3u8))
            print(f"  [+] {isim}")
    if yeni:
        if not satirlar:
            satirlar = ["#EXTM3U"]
        if not satirlar or not satirlar[0].startswith("#EXTM3U"):
            satirlar = ["#EXTM3U"] + satirlar
        satirlar = satirlar + yeni
        with open(CIKTI, "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + "\n")
        print(f"\n[TAMAM] {len(yeni)//2} bolum eklendi -> {CIKTI}")
    else:
        print("\n[TAMAM] Yeni bolum eklenmedi")
    if calismayan:
        with open(CALISMAYAN, "w", encoding="utf-8") as f:
            for s in calismayan:
                f.write(s + "\n")
        print(f"[BILGI] {len(calismayan)} calismayan -> {CALISMAYAN}")

if __name__ == "__main__":
    main()
