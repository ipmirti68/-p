import asyncio
import os
import re
import shutil
import codecs
from html import unescape
from playwright.async_api import async_playwright

M3U_FILE = "dizishow.m3u"
BASE = "https://www.showtv.com.tr"
TARGET_GROUP = "🟪◆ DİZİ - SHOW  📺⭕"
INFO_URL = "https://raw.githubusercontent.com/ipmirti68/-p/main/bilgi.mp4"
INFO_LOGO = "https://www.freepnglogos.com/uploads/turk-bayragi-png/turk-bayragi-hareketli-bayrak-gif-turkey-wavy-flag-png-27.png"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"
SEMAFOR = asyncio.Semaphore(2)
VIDEO_BEKLEME = 1800

PAT2 = re.compile(r"([a-z0-9-]+)-sezon-(\d+)-bolum-(\d+)-izle/(\d+)", re.I)

TOHUM_URLLER = [
    "https://www.showtv.com.tr/dizi/tum_bolumler/kizilcik-serbeti-sezon-5-bolum-149-izle/136662",
    "https://www.showtv.com.tr/dizi/tum_bolumler/sevdan-bir-ates-sezon-1-bolum-13-izle/136609",
    "https://www.showtv.com.tr/dizi/tum_bolumler/menekse-sezon-1-bolum-2-izle/136745",
]

DIZI_ADLARI = {
    "kizilcik-serbeti": "KIZILCIK SERBETI",
    "sevdan-bir-ates": "SEVDAN BIR ATES",
    "menekse": "MENEKSE",
    "cevher": "CEVHER",
    "muhtemel-ask": "MUHTEMEL ASK",
}

def temizle(t):
    return unescape(str(t or "")).strip()

def guvenli(v):
    return temizle(v).replace('"', "'").replace("\r", " ").replace("\n", " ")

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

def info_kaydi():
    return [f'#EXTINF:-1 tvg-name="***** SHOW TV DİZİ *****" tvg-logo="{INFO_LOGO}" group-title="{TARGET_GROUP}",BİLGİLENDİRME', INFO_URL]

def dizi_kaydi(d):
    gorunen = d["name"] + (" - " + d["episode"] if d.get("episode") else "")
    return [f'#EXTINF:-1 tvg-id="" tvg-name="{guvenli(gorunen)}" tvg-logo="{guvenli(d.get("logo",""))}" tvg-description="{guvenli(d.get("description",""))}" group-title="{TARGET_GROUP}",{guvenli(gorunen)}', d["url"]]

def m3u_oku():
    if not os.path.exists(M3U_FILE):
        return ["#EXTM3U"], [], "\n", False
    with open(M3U_FILE, "rb") as f:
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

async def dizileri_bul(browser):
    bulunan = {}
    for url in TOHUM_URLLER:
        m = PAT2.search(url)
        if not m:
            continue
        slug = m.group(1).lower()
        bulunan[slug] = {"slug": slug, "name": DIZI_ADLARI.get(slug, slug.replace("-", " ").upper()), "tohum": url}
    sonuc = list(bulunan.values())
    print(f"[OTOMATİK DİZİ] {len(sonuc)} dizi bulundu (sadece tohum)", flush=True)
    for d in sonuc:
        print("  -", d["name"], d["slug"], d["tohum"], flush=True)
    return sonuc

def topla_html(html, slug, tum, gorulen):
    html = unescape(html or "").replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
    for m in PAT2.finditer(html):
        if m.group(1).lower() != slug.lower():
            continue
        sezon, bolum, bid = int(m.group(2)), int(m.group(3)), m.group(4)
        if sezon <= 0 or sezon > 30 or bolum <= 0 or bolum > 1000 or bid == "0":
            continue
        if (sezon, bolum) in gorulen:
            continue
        gorulen.add((sezon, bolum))
        tum.append((sezon, bolum, f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"))

async def bolum_linkleri(page, dizi):
    tum, gorulen = [], set()
    slug = dizi["slug"]

    # Ağ cevaplarını da dinle - BÖLÜMLER listesi XHR ile gelirse buradan yakalanır
    async def cevap_yakala(response):
        try:
            u = response.url
            if "showtv.com.tr" not in u:
                return
            ct = (response.headers.get("content-type") or "").lower()
            if "html" not in ct and "json" not in ct and "text" not in ct:
                return
            txt = await response.text()
            topla_html(txt, slug, tum, gorulen)
        except Exception:
            pass
    page.on("response", cevap_yakala)

    try:
        urls = []
        if dizi.get("tohum"):
            urls.append(dizi["tohum"])
        urls += [f"{BASE}/dizi/tum_bolumler/{slug}", f"{BASE}/dizi/{slug}"]

        for liste_url in urls:
            print(f"  [BÖLÜM LİSTESİ] {liste_url}", flush=True)
            try:
                await page.goto(liste_url, wait_until="domcontentloaded", timeout=35000)
                await page.wait_for_timeout(4000)

                # 1) BÖLÜMLER başlığına kaydır - liste orada
                try:
                    bolum_baslik = page.locator("text=BÖLÜMLER").first
                    if await bolum_baslik.count():
                        await bolum_baslik.scroll_into_view_if_needed(timeout=5000)
                        await page.wait_for_timeout(1000)
                except Exception:
                    pass

                bos_tur = 0
                for tur in range(60):
                    try:
                        topla_html(await page.content(), slug, tum, gorulen)
                    except Exception:
                        pass
                    try:
                        hrefs = await page.locator("a[href]").evaluate_all("els => els.map(a => a.href)")
                        for h in hrefs:
                            topla_html(h, slug, tum, gorulen)
                    except Exception:
                        pass

                    onceki = len(tum)

                    # 2) GERÇEK BUTON: "Daha Fazla Göster" - tam metinle bul
                    tiklandi = False
                    for secici in [
                        "text=Daha Fazla Göster",
                        "button:has-text('Daha Fazla Göster')",
                        "a:has-text('Daha Fazla Göster')",
                        "text=Daha Fazla",
                        "button:has-text('Daha Fazla')",
                        "[class*='load-more']",
                        "[class*='show-more']",
                    ]:
                        try:
                            buton = page.locator(secici).first
                            if await buton.count() and await buton.is_visible():
                                await buton.scroll_into_view_if_needed(timeout=3000)
                                await buton.click(timeout=3000)
                                tiklandi = True
                                print(f"    Butona basıldı: {secici}", flush=True)
                                break
                        except Exception:
                            continue

                    await page.wait_for_timeout(1500)
                    try:
                        topla_html(await page.content(), slug, tum, gorulen)
                    except Exception:
                        pass

                    print(f"  Tarama {tur+1}: {onceki} -> {len(tum)} (tıklandı={tiklandi})", flush=True)

                    if len(tum) == onceki:
                        bos_tur += 1
                        if bos_tur >= 3 and not tiklandi:
                            break
                        if bos_tur >= 5:
                            break
                    else:
                        bos_tur = 0
            except Exception as e:
                print("[LİSTE SAYFASI HATASI]", liste_url, str(e)[:200], flush=True)
                continue
    finally:
        page.remove_listener("response", cevap_yakala)

    tum = sorted(tum, key=lambda x: (x[0], x[1]))
    print(f"[BÖLÜM SONUCU] {slug}: {len(tum)} bölüm", flush=True)
    return tum

async def video_yakala(page, url):
    bulunan = set()
    def istek_yakala(r):
        u = temizle(r.url).replace("\\/", "/")
        if ".m3u8" in u.lower() and u.startswith("http"):
            bulunan.add(u)
    def cevap_yakala(r):
        u = temizle(r.url).replace("\\/", "/")
        if ".m3u8" in u.lower() and u.startswith("http"):
            bulunan.add(u)
    page.on("request", istek_yakala)
    page.on("response", cevap_yakala)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(VIDEO_BEKLEME)
        try:
            html = unescape(await page.content()).replace("\\/", "/")
            for u in re.findall(r'https?://[^\s"\'<>]+?\.m3u8(?:\?[^\s"\'<>]*)?', html, re.I):
                bulunan.add(u)
        except Exception:
            pass
    except Exception as e:
        print("  Video sayfası açılamadı:", str(e)[:150], flush=True)
    finally:
        page.remove_listener("request", istek_yakala)
        page.remove_listener("response", cevap_yakala)
    if not bulunan:
        return ""
    return sorted(bulunan, key=lambda x: ("vmcdn" not in x.lower(), "master.m3u8" not in x.lower(), len(x)))[0]

async def dizi_bul(browser, dizi):
    async with SEMAFOR:
        page = await browser.new_page(user_agent=UA)
        # Liste sayfasında route engelleme YOK - XHR/JS kesilmesin
        try:
            print(f"\n[DİZİ] {dizi['name']}", flush=True)
            bolumler = await bolum_linkleri(page, dizi)
            if not bolumler:
                print("[BÖLÜM BULUNAMADI]", dizi["name"], flush=True)
                return []
            logo, aciklama = "", ""
            try:
                await page.goto(f"{BASE}/dizi/{dizi['slug']}", wait_until="domcontentloaded", timeout=25000)
                await page.wait_for_timeout(700)
                try: logo = await page.locator('meta[property="og:image"]').first.get_attribute("content") or ""
                except Exception: pass
                try: aciklama = await page.locator('meta[name="description"]').first.get_attribute("content") or ""
                except Exception: pass
            except Exception: pass
            if not logo:
                logo = f"{BASE}/favicon.ico"
            sonuclar = []
            for sezon, bolum, burl in bolumler:
                print(f"  Kontrol: S{sezon} B{bolum}", flush=True)
                video = await video_yakala(page, burl)
                if video:
                    sonuclar.append({"name": dizi["name"], "logo": logo, "description": aciklama, "episode": f"S{sezon} B{bolum} - {bolum}. Bölüm", "date": "", "url": video})
                    print(f"  S{sezon} B{bolum} OK", flush=True)
                else:
                    sonuclar.append({"name": dizi["name"], "logo": logo, "description": aciklama, "episode": f"S{sezon} B{bolum} - {bolum}. Bölüm - GELECEK", "date": "", "url": burl})
                    print(f"  S{sezon} B{bolum} video bulunamadı.", flush=True)
            print(f"[DİZİ TAMAMLANDI] {dizi['name']}: {len(sonuclar)} bölüm", flush=True)
            return sonuclar
        except Exception as e:
            print("[DİZİ HATASI]", dizi["name"], str(e)[:300], flush=True)
            return []
        finally:
            await page.close()

def kayit_anahtari(record):
    ad = kanal_adi(record).upper()
    m = re.search(r"S(\d+)\s*B(\d+)", ad)
    if m:
        return (ad.split(" - S")[0].strip(), int(m.group(1)), int(m.group(2)))
    return (ad, 0, 0)

def listeyi_guncelle(yeni_tum, bulunamayan_isimler):
    baslik, records, newline, bom = m3u_oku()
    eski_info, eski_diziler, digerleri = None, [], []
    for record in records:
        if grup_bul(record) == TARGET_GROUP:
            if "BİLGİLENDİRME" in kanal_adi(record).upper():
                eski_info = record
            else:
                eski_diziler.append(record)
        else:
            digerleri.append(record)
    if eski_info is None:
        eski_info = info_kaydi()
    birlesik, sira = {}, []
    for record in eski_diziler:
        key = kayit_anahtari(record)
        if key not in birlesik:
            sira.append(key)
        birlesik[key] = record
    for d in yeni_tum:
        yeni_rec = dizi_kaydi(d)
        ad_tmp = kanal_adi(yeni_rec).upper()
        m = re.search(r"S(\d+)\s*B(\d+)", ad_tmp)
        if m:
            dizi_ad = ad_tmp.split(" - S")[0].strip()
            key = (dizi_ad, int(m.group(1)), int(m.group(2)))
        else:
            dizi_ad = ad_tmp; key = (ad_tmp, 0, 0)
        if key in birlesik:
            eski_url = birlesik[key][-1] if birlesik[key] else ""
            if "GELECEK" in d.get("episode", "") and ".m3u8" in eski_url.lower():
                print(f"[KORUNDU] {dizi_ad} S{key[1]} B{key[2]}", flush=True)
                continue
            birlesik[key] = yeni_rec
            print(f"[GÜNCELLENDİ] {dizi_ad} S{key[1]} B{key[2]}", flush=True)
        else:
            sira.append(key); birlesik[key] = yeni_rec
            print(f"[YENİ EKLENDİ] {dizi_ad} S{key[1]} B{key[2]}", flush=True)
    sirali = []
    for key in sorted(set(sira), key=lambda x: (x[0], x[1], x[2])):
        if key in birlesik:
            sirali.append(birlesik[key])
    son_records = [eski_info] + sirali + digerleri
    sonuc = list(baslik)
    for record in son_records:
        sonuc.extend(record)
    yeni_metin = newline.join(sonuc) + newline
    if os.path.exists(M3U_FILE):
        shutil.copy2(M3U_FILE, M3U_FILE + ".bak")
    temp = M3U_FILE + ".tmp"
    with open(temp, "wb") as f:
        f.write(yeni_metin.encode("utf-8-sig" if bom else "utf-8"))
    os.replace(temp, M3U_FILE)
    print("\n===================================\nSHOW TV TAMAMLANDI\nDosya:", M3U_FILE, "\nToplam eski + yeni kayıt:", len(sirali), "\n===================================")
    return True

async def main():
    print("===================================\nMIRTI68 - SHOW TV\nOTOMATİK DİZİ + TÜM BÖLÜMLER\n===================================")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        try:
            diziler = await dizileri_bul(browser)
            if not diziler:
                print("[HATA] Dizi listesi alınamadı.")
                return
            sonuclar = await asyncio.gather(*[dizi_bul(browser, d) for d in diziler])
        finally:
            await browser.close()
    yeni_tum, bulunamayan = [], []
    for dizi, liste in zip(diziler, sonuclar):
        if not liste:
            bulunamayan.append(dizi["name"])
        else:
            yeni_tum.extend(liste)
    if not yeni_tum:
        print("\nYeni bölüm bulunamadı.\nEski M3U dosyası korunuyor.")
        return
    listeyi_guncelle(yeni_tum, bulunamayan)

if __name__ == "__main__":
    asyncio.run(main())
