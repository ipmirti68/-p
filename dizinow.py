import re
import time
import json
import os
import shutil
import codecs
from playwright.sync_api import sync_playwright

BASE = "https://www.nowtv.com.tr"
CIKTI = "dizinow.m3u"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
}

TOHUM_URLLER = [
    "https://www.nowtv.com.tr/Yeralti/bolum/25",
]

DIZI_ADLARI = {
    "yeralti": "YERALTI",
    "kizilcikserbeti": "KIZILCIK SERBETI",
    "uzaksehir": "UZAK SEHIR",
}

ATLANACAK = ("/ozet/", "/ozetler/", "/foto-galeri", "/fragman", "/tanitim")

def temiz_url(url):
    return (url or "").split("?")[0].split("#")[0].rstrip("/")

# ---------- M3U OKU / BİRLEŞTİR ----------

def grup_bul(record):
    for line in record:
        if line.startswith("#EXTINF:"):
            m = re.search(r'group-title="([^"]*)"', line)
            return m.group(1) if m else ""
    return ""

def kanal_adi(record):
    for line in record:
        if line.startswith("#EXTINF:"):
            return line.split(",", 1)[-1].strip()
    return ""

def m3u_oku():
    if not os.path.exists(CIKTI):
        return ["#EXTM3U"], [], "\n", False
    with open(CIKTI, "rb") as f:
        raw = f.read()
    bom = raw.startswith(codecs.BOM_UTF8)
    metin = raw.decode("utf-8-sig", errors="replace")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()
    ilk = next((i for i, s in enumerate(satirlar) if s.startswith("#EXTINF:")), len(satirlar))
    baslik = satirlar[:ilk] or ["#EXTM3U"]
    govde = satirlar[ilk:]
    records, cur = [], []
    for line in govde:
        if line.startswith("#EXTINF:") and cur:
            records.append(cur); cur = []
        cur.append(line)
    if cur:
        records.append(cur)
    return baslik, records, newline, bom

def kayit_anahtari(record):
    ad = kanal_adi(record).upper()
    m = re.search(r"(.+?)\s+(\d+)\.\s*BÖLÜM", ad)
    if m:
        return (m.group(1).strip(), int(m.group(2)))
    return (ad, 0)

def listeyi_guncelle(yeni_tum):
    baslik, records, newline, bom = m3u_oku()
    birlesik, sira = {}, []
    digerleri = []
    for record in records:
        if grup_bul(record).startswith("NOW TV -"):
            key = kayit_anahtari(record)
            if key not in birlesik:
                sira.append(key)
            birlesik[key] = record
        else:
            digerleri.append(record)

    for d in yeni_tum:
        key = (d["dizi_ad"], d["no"])
        extinf = f'#EXTINF:-1 tvg-logo="{d["logo"]}" group-title="NOW TV - {d["dizi_ad"]}",{d["ad"]}'
        yeni_rec = [extinf, d["url"]]
        if key in birlesik:
            eski_url = birlesik[key][-1] if birlesik[key] else ""
            # Yeni gelen sayfa linki ise, eski m3u8 varsa koru
            if ".m3u8" not in d["url"] and ".m3u8" in eski_url:
                print(f"[KORUNDU] {d['dizi_ad']} {d['no']}. BÖLÜM eski m3u8 duruyor", flush=True)
                continue
            if birlesik[key][-1] != d["url"]:
                birlesik[key] = yeni_rec
                print(f"[GÜNCELLENDİ] {d['dizi_ad']} {d['no']}. BÖLÜM -> {d['url'][:80]}", flush=True)
        else:
            sira.append(key)
            birlesik[key] = yeni_rec
            print(f"[YENİ EKLENDİ] {d['dizi_ad']} {d['no']}. BÖLÜM", flush=True)

    sirali = []
    for key in sorted(set(sira), key=lambda x: (x[0], x[1])):
        if key in birlesik:
            sirali.append(birlesik[key])
    son = list(baslik)
    for r in sirali + digerleri:
        son.extend(r)
    yeni_metin = newline.join(son) + newline
    if os.path.exists(CIKTI):
        shutil.copy2(CIKTI, CIKTI + ".bak")
    tmp = CIKTI + ".tmp"
    with open(tmp, "wb") as f:
        f.write(yeni_metin.encode("utf-8-sig" if bom else "utf-8"))
    os.replace(tmp, CIKTI)
    print(f"Toplam kayıt: {len(sirali)}", flush=True)
    return True

# ---------- DİZİ / BÖLÜM ----------

def dizi_linklerini_bul(page):
    diziler = {}
    for url in TOHUM_URLLER:
        url = temiz_url(url)
        m = re.search(r"nowtv\.com\.tr/([^/]+)/bolum/(\d+)", url, re.I)
        if not m:
            continue
        slug_orj = m.group(1)
        slug_kucuk = slug_orj.lower()
        ad = DIZI_ADLARI.get(slug_kucuk, slug_orj.replace("-", " ").upper())
        diziler[slug_kucuk] = {"ad": ad, "slug": slug_orj, "slug_kucuk": slug_kucuk, "url": f"{BASE}/{slug_orj}", "tohum": url}
    sonuc = list(diziler.values())
    print(f"[NOW DİZİ] {len(sonuc)} dizi (sadece tohum)", flush=True)
    return sonuc

def logo_bul(page):
    try:
        logo = page.locator('meta[property="og:image"]').get_attribute("content") or ""
        if logo:
            return logo
        img = page.locator("img[src*='Programlar']").first.get_attribute("src") or ""
        if img.startswith("/"):
            return BASE + img
        return img
    except Exception:
        return ""

def bolumleri_bul(page, dizi):
    sonuc = {}
    slug = dizi["slug"]
    slug_esc = re.escape(slug)
    taranacak = []
    if dizi.get("tohum"):
        taranacak.append(dizi["tohum"])
    taranacak += [dizi["url"], f"{BASE}/{slug}/bolumler"]
    for hedef in taranacak:
        try:
            print(f"  Taranıyor: {hedef}", flush=True)
            page.goto(hedef, timeout=60000)
            page.wait_for_timeout(3000)
            bos_tur = 0
            for tur in range(20):
                onceki = len(sonuc)
                try:
                    links = page.locator("a[href]").evaluate_all("(els) => els.map(a => ({href:a.href, text:a.innerText}))")
                    for item in links:
                        url = temiz_url(item["href"])
                        if any(x in url.lower() for x in ATLANACAK):
                            continue
                        m = re.search(rf"/{slug_esc}/bolum/(\d+)(?:/|$)", url, re.I)
                        if not m:
                            continue
                        no = int(m.group(1))
                        if no <= 0 or no > 1000 or no in sonuc:
                            continue
                        ad = (item["text"] or "").strip().splitlines()[0][:120] if item["text"] else ""
                        if not ad or len(ad) < 3:
                            ad = f"{dizi['ad']} {no}. BÖLÜM"
                        sonuc[no] = {"no": no, "url": url, "ad": ad}
                except Exception:
                    pass
                try:
                    html = page.content()
                    for m in re.finditer(rf"/{slug_esc}/bolum/(\d+)", html, re.I):
                        no = int(m.group(1))
                        if no > 0 and no not in sonuc:
                            sonuc[no] = {"no": no, "url": f"{BASE}/{slug}/bolum/{no}", "ad": f"{dizi['ad']} {no}. BÖLÜM"}
                except Exception:
                    pass
                try:
                    btn = page.locator("text=Daha Fazla").first
                    if btn.is_visible():
                        btn.click(timeout=2000)
                        page.wait_for_timeout(1200)
                except Exception:
                    pass
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1000)
                print(f"    Tarama {tur+1}: {onceki} -> {len(sonuc)} bölüm", flush=True)
                if len(sonuc) == onceki:
                    bos_tur += 1
                    if bos_tur >= 3:
                        break
                else:
                    bos_tur = 0
        except Exception as e:
            print(f"  Bölüm tarama hatası {dizi['ad']} ({hedef}): {e}", flush=True)
    print(f"  {dizi['ad']}: {len(sonuc)} bölüm", flush=True)
    return sorted(sonuc.values(), key=lambda x: x["no"])

# ---------- VİDEO YAKALA - OYNATMA İÇİN ASIL KISIM ----------

def video_yakala(page, url):
    bulunan = set()
    def yakala(r):
        try:
            u = (r.url or "").replace("\\/", "/")
            if ".m3u8" in u.lower() and u.startswith("http"):
                bulunan.add(u)
        except Exception:
            pass
    page.on("request", yakala)
    page.on("response", yakala)
    try:
        page.goto(url, timeout=30000)
        page.wait_for_timeout(8000)
        # Oynat butonuna bas - video bazen tıklamadan başlamıyor
        try:
            for sel in ["button[aria-label*='Oynat']", "button:has-text('Oynat')", ".play-button", "[class*='play']"]:
                b = page.locator(sel).first
                if b.count() and b.is_visible():
                    b.click(timeout=2000)
                    page.wait_for_timeout(3000)
                    break
        except Exception:
            pass
        try:
            html = page.content().replace("\\/", "/")
            for u in re.findall(r'https?://[^\s"\'<>]+?\.m3u8(?:\?[^\s"\'<>]*)?', html, re.I):
                bulunan.add(u)
        except Exception:
            pass
    except Exception as e:
        print(f"  Video sayfası açılamadı: {str(e)[:120]}", flush=True)
    finally:
        try: page.remove_listener("request", yakala)
        except Exception: pass
        try: page.remove_listener("response", yakala)
        except Exception: pass
    if not bulunan:
        return ""
    # merlincdn + master öncelikli
    return sorted(bulunan, key=lambda x: ("merlin" not in x.lower(), "master.m3u8" not in x.lower(), len(x)))[0]

def main():
    yeni_tum = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(user_agent=HEADERS["User-Agent"])
        page = context.new_page()
        diziler = dizi_linklerini_bul(page)
        print(json.dumps(diziler, ensure_ascii=False, indent=2))
        for dizi in diziler:
            print(f"\n[{dizi['ad']}]", flush=True)
            try:
                page.goto(dizi["url"], timeout=60000)
                page.wait_for_timeout(2000)
                logo = logo_bul(page)
                print(f"  Logo: {logo}", flush=True)
                bolumler = bolumleri_bul(page, dizi)
                if not bolumler:
                    continue
                for bolum in bolumler:
                    ad = bolum["ad"] or f"{dizi['ad']} {bolum['no']}. BÖLÜM"
                    if str(bolum["no"]) not in ad:
                        ad = f"{dizi['ad']} {bolum['no']}. BÖLÜM"
                    print(f"  Video aranıyor: {ad}", flush=True)
                    video = video_yakala(page, bolum["url"])
                    if video:
                        print(f"    OK -> {video[:90]}", flush=True)
                        yeni_tum.append({"dizi_ad": dizi["ad"], "no": bolum["no"], "ad": ad, "url": video, "logo": logo})
                    else:
                        print(f"    Video bulunamadı, sayfa linki bırakıldı", flush=True)
                        yeni_tum.append({"dizi_ad": dizi["ad"], "no": bolum["no"], "ad": ad, "url": bolum["url"], "logo": logo})
            except Exception as e:
                print(f"  Dizi hatası: {e}", flush=True)
            time.sleep(1)
        browser.close()

    if not yeni_tum:
        print("\nYeni bölüm bulunamadı. Eski M3U korunuyor.")
        return
    listeyi_guncelle(yeni_tum)
    print("\nNOW M3U TAMAMLANDI")
    print(f"Bulunan bölümler: {len(yeni_tum)}")
    print(f"Dosya: {CIKTI}")

if __name__ == "__main__":
    main()
