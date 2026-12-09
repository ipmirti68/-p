import asyncio
import os
import re
import shutil
import codecs
from html import unescape
from playwright.async_api import async_playwright

# MIRTI68 - 【entity-SHOW TV¦canonical_name=SHOW TV】 - TUM BOLUM + ESKI KAYIT USTUNE EKLE + GELECEK BOLUM
M3U_FILE = "dizishow.m3u"
BASE = "https://www.showtv.com.tr"
TARGET_GROUP = "🟪◆ DİZİ - SHOW  📺⭕"
INFO_URL = "https://raw.githubusercontent.com/ipmirti68/-p/main/bilgi.mp4"
INFO_LOGO = "https://www.freepnglogos.com/uploads/turk-bayragi-png/turk-bayragi-hareketli-bayrak-gif-turkey-wavy-flag-png-27.png"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"

DIZILER = [
    {"slug": "sevdan-bir-ates", "name": "SEVDAN BİR ATEŞ"},
    {"slug": "kizilcik-serbeti", "name": "KIZILCIK ŞERBETİ"},
    {"slug": "muhtemel-ask", "name": "MUHTEMEL AŞK"},
    {"slug": "menekse", "name": "MENEKŞE"},
    {"slug": "cevher", "name": "CEVHER"},
]
SEMAFOR = asyncio.Semaphore(3)
PAT2 = re.compile(r"([a-z0-9-]+)-sezon-(\d+)-bolum-(\d+)-izle/(\d+)")

def temizle(t):
    return unescape(str(t or "")).strip()
def guvenli(v):
    return temizle(v).replace('"', "'").replace("\r", " ").replace("\n", " ")
def grup_bul(r):
    for l in r:
        if l.startswith("#EXTINF:"):
            m = re.search(r'group-title="([^"]*)"', l)
            return m.group(1) if m else ""
    return ""
def kanal_adi(r):
    for l in r:
        if l.startswith("#EXTINF:"):
            return l.split(",", 1)[-1].strip()
    return ""
def info_kaydi():
    return [f'#EXTINF:-1 tvg-name="***** SHOW TV DİZİ *****" tvg-logo="{INFO_LOGO}" group-title="{TARGET_GROUP}",BİLGİLENDİRME', INFO_URL]

def dizi_kaydi(d):
    gorunen = d["name"]
    if d.get("episode"):
        gorunen += " - " + d["episode"]
    extinf = f'#EXTINF:-1 tvg-id="" tvg-name="{guvenli(gorunen)}" tvg-logo="{guvenli(d.get("logo", ""))}" tvg-description="{guvenli(d.get("description", ""))}" group-title="{TARGET_GROUP}",{guvenli(gorunen)}'
    return [extinf, d["url"]]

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

# --- 1. MANTIK: tum bolumleri topla, JSON + yazi + link hepsi ---
def topla_html(html, slug, tum, gorulen):
    html = unescape(html or "").replace("\\/", "/").replace("\\u0026", "&")
    # A) Normal link: slug-sezon-X-bolum-Y-izle/ID
    for m_slug, sezon, bolum, bid in PAT2.findall(html):
        if m_slug != slug:
            continue
        key = (int(sezon), int(bolum))
        if key not in gorulen:
            gorulen.add(key)
            tum.append((int(sezon), int(bolum), f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"))
    # B) JSON icinde kacmis link
    for sezon, bolum, bid in re.findall(rf"{re.escape(slug)}-sezon-(\d+)-bolum-(\d+)-izle[\\\/\"']*/?(\d+)", html):
        key = (int(sezon), int(bolum))
        if key not in gorulen:
            gorulen.add(key)
            tum.append((int(sezon), int(bolum), f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"))
    # C) __NEXT_DATA__ / JSON url alani
    for u in re.findall(r'https?://[^"\s\\]*tum_bolumler[^"\s\\]*', html):
        uu = u.replace("\\/", "/")
        for m_slug, sezon, bolum, bid in PAT2.findall(uu):
            if m_slug != slug:
                continue
            key = (int(sezon), int(bolum))
            if key not in gorulen:
                gorulen.add(key)
                tum.append((int(sezon), int(bolum), f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"))
    # D) YENI: link yoksa bile "12. Bölüm" / "12.Bolum" yazisindan bolum no yakala
    #    ID yoksa sayfa linkini tahmin et, video asamasinda gercek ID bulunursa degisir
    for bolum_txt in re.findall(r'(\d{1,3})\s*\.?\s*[Bb][oö]l[üu]m', html):
        try:
            b = int(bolum_txt)
        except Exception:
            continue
        if b <= 0 or b > 500:
            continue
        # Sezon bilinmiyor, en son bulunan sezon yoksa 1 kabul et, sonradan duzeltilir
        # Sadece hic yoksa ekle, var olan sezonu ezme
        var_mi = any(x[1] == b for x in tum)
        if not var_mi:
            # Sezonu sayfadaki en yuksek sezondan al
            sezon = max([x[0] for x in tum], default=1)
            key = (sezon, b)
            if key not in gorulen:
                gorulen.add(key)
                tum.append((sezon, b, f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}-bolum-{b}-izle/0"))

async def bolum_linkleri(page, slug):
    tum, gorulen = [], set()
    urls = [f"{BASE}/dizi/{slug}", f"{BASE}/dizi/tum_bolumler/{slug}"]
    for pg in range(2, 21):
        urls.append(f"{BASE}/dizi/tum_bolumler/{slug}?page={pg}")
        urls.append(f"{BASE}/dizi/tum_bolumler/{slug}?sayfa={pg}")
        urls.append(f"{BASE}/dizi/tum_bolumler/{slug}?p={pg}")
    for sezon in range(1, 11):
        urls.append(f"{BASE}/dizi/tum_bolumler/{slug}-sezon-{sezon}")
        urls.append(f"{BASE}/dizi/{slug}/sezon-{sezon}")
    for ls in urls:
        try:
            await page.goto(ls, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(1200)
            try:
                topla_html(await page.content(), slug, tum, gorulen)
            except Exception:
                pass
            # JS ile gelen JSON icin de ham HTML
            try:
                html2 = await page.evaluate("() => document.documentElement.outerHTML")
                topla_html(html2, slug, tum, gorulen)
            except Exception:
                pass
            for i in range(10):
                once = len(tum)
                tiklandi = False
                for sel in ["text=Daha Fazla", "text=Tüm Bölümleri Gör", "text=Daha Fazla Göster", "[class*='load-more']", "[class*='show-more']", "button:has-text('Daha')"]:
                    try:
                        await page.click(sel, timeout=1200)
                        tiklandi = True
                        break
                    except Exception:
                        pass
                try:
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                except Exception:
                    pass
                await page.wait_for_timeout(1000)
                try:
                    topla_html(await page.content(), slug, tum, gorulen)
                except Exception:
                    pass
                print(f"    {ls.split('/')[-1][:30]} Daha Fazla {i+1}: {once} -> {len(tum)}", flush=True)
                if not tiklandi and len(tum) == once:
                    break
                if len(tum) == once and i > 2:
                    break
        except Exception as e:
            print(f"    liste sayfasi hata {ls}: {e}", flush=True)
            continue
    tum = sorted(set(tum))
    print(f"  DEBUG tum_bolumler: {len(tum)} -> {[(s, b) for s, b, _ in tum][:80]}", flush=True)
    return tum

async def video_yakala(page, url):
    if url.endswith("/0"):
        return ""
    bulunan = set()
    def yakala(u):
        u = temizle(u).replace("\\/", "/").replace("\\u0026", "&")
        if ".m3u8" in u.lower() and u.startswith("http"):
            bulunan.add(u)
    page.on("request", lambda r: yakala(r.url))
    page.on("response", lambda r: yakala(r.url))
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(2500)
        try:
            html = unescape(await page.content()).replace("\\/", "/").replace("\\u0026", "&")
            for a in re.findall(r'https?://[^\s"\'<>]+?\.m3u8(?:\?[^\s"\'<>]*)?', html, re.I):
                yakala(a)
        except Exception:
            pass
    except Exception:
        pass
    if not bulunan:
        return ""
    sirali = sorted(bulunan, key=lambda x: ("vmcdn" not in x.lower(), "master.m3u8" not in x.lower(), len(x)))
    return sirali[0]

async def dizi_bul(browser, dizi):
    async with SEMAFOR:
        page = await browser.new_page(user_agent=UA)
        async def route_block(route):
            if route.request.resource_type in ["image", "media", "font", "stylesheet"]:
                await route.abort()
            else:
                await route.continue_()
        await page.route("**/*", route_block)
        try:
            print(f"\n[DİZİ] {dizi['name']}", flush=True)
            bolumler = await bolum_linkleri(page, dizi["slug"])
            if not bolumler:
                print(f"[BÖLÜM BULUNAMADI] {dizi['name']}", flush=True)
                return []
            logo, aciklama = "", ""
            try:
                await page.goto(f"{BASE}/dizi/{dizi['slug']}", wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(1200)
                try:
                    logo = await page.locator('meta[property="og:image"]').first.get_attribute("content") or ""
                except Exception:
                    pass
                try:
                    aciklama = await page.locator('meta[name="description"]').first.get_attribute("content") or ""
                except Exception:
                    pass
            except Exception:
                pass
            if not logo:
                logo = f"{BASE}/favicon.ico"
            sonuclar = []
            for sezon, bolum, burl in bolumler:
                v = await video_yakala(page, burl)
                if not v:
                    # GELECEK / videosu henuz acilmamis: ATLAma, sayfa linkiyle girsin
                    print(f"  S{sezon} B{bolum} video yok - GELECEK olarak yaziliyor", flush=True)
                    sonuclar.append({"name": dizi["name"], "logo": logo, "description": aciklama, "episode": f"S{sezon} B{bolum} - {bolum}. Bölüm - GELECEK", "date": "", "url": burl})
                    continue
                sonuclar.append({"name": dizi["name"], "logo": logo, "description": aciklama, "episode": f"S{sezon} B{bolum} - {bolum}. Bölüm", "date": "", "url": v})
                print(f"  S{sezon} B{bolum} OK", flush=True)
            print(f"  -> {len(sonuclar)} bolum", flush=True)
            return sonuclar
        except Exception as e:
            print("[HATA]", dizi["name"], str(e)[:300], flush=True)
            return []
        finally:
            await page.close()

def kayit_anahtari(record):
    # Ayni dizi + ayni S/B = ayni kayit. GELECEK etiketi anahtara dahil degil.
    ad = kanal_adi(record).upper()
    m = re.search(r"S(\d+)\s*B(\d+)", ad)
    if m:
        # Dizi adini S den onceki kisimdan al
        dizi = ad.split(" - S")[0].strip()
        return (dizi, int(m.group(1)), int(m.group(2)))
    return (ad, 0, 0)

def listeyi_guncelle(yeni_tum, bulunamayan_isimler):
    baslik, records, newline, bom = m3u_oku()
    eski_info = None
    eski_diziler = []
    digerleri = []
    for record in records:
        grup = grup_bul(record)
        if grup == TARGET_GROUP:
            ad = kanal_adi(record)
            if "BİLGİLENDİRME" in ad.upper():
                eski_info = record
            else:
                eski_diziler.append(record)
        else:
            digerleri.append(record)
    if eski_info is None:
        eski_info = info_kaydi()
    # 1. MANTIK DEVAM: eski kayitlar taban, yeni gelen ustune yazar
    birlesik = {}
    sira = []
    for r in eski_diziler:
        k = kayit_anahtari(r)
        if k not in birlesik:
            sira.append(k)
        birlesik[k] = r
    for d in yeni_tum:
        # Yeni kayit ayni S/B varsa: eger yeni gercek m3u8 ise eski GELECEK/sayfa kaydini ezer
        # Yeni GELECEK ise ve eskide gercek m3u8 varsa eskisi korunur
        yeni_rec = dizi_kaydi(d)
        ad_tmp = kanal_adi(yeni_rec).upper()
        m = re.search(r"S(\d+)\s*B(\d+)", ad_tmp)
        dizi_ad = ad_tmp.split(" - S")[0].strip() if m else ad_tmp
        k = (dizi_ad, int(m.group(1)), int(m.group(2))) if m else (ad_tmp, 0, 0)
        if k in birlesik:
            eski_url = birlesik[k][-1] if birlesik[k] else ""
            yeni_url = d["url"]
            yeni_gelecek = "GELECEK" in d.get("episode", "")
            eski_gercek = ".m3u8" in eski_url
            if yeni_gelecek and eski_gercek:
                print(f"[KORUNDU gercek video] {dizi_ad} S{m.group(1)} B{m.group(2)}")
                continue
            birlesik[k] = yeni_rec
            print(f"[GUNCELLENDI] {dizi_ad} S{m.group(1) if m else '?'} B{m.group(2) if m else '?'}")
        else:
            sira.append(k)
            birlesik[k] = yeni_rec
            print(f"[YENI EKLENDI] {dizi_ad} S{m.group(1) if m else '?'} B{m.group(2) if m else '?'}")
    # Bulunamayan dizilerin eski kayitlari zaten birlesik icinde, silinmiyor
    # Sirala: dizi adina gore, sonra S/B
    sirali_kayitlar = []
    for k in sorted(sira, key=lambda x: (x[0], x[1], x[2])):
        sirali_kayitlar.append(birlesik[k])
    son_records = [eski_info] + sirali_kayitlar + digerleri
    sonuc = list(baslik)
    for record in son_records:
        sonuc.extend(record)
    yeni_metin = newline.join(sonuc) + newline
    if os.path.exists(M3U_FILE):
        shutil.copy2(M3U_FILE, M3U_FILE + ".bak")
    temp = M3U_FILE + ".tmp"
    encoding = "utf-8-sig" if bom else "utf-8"
    with open(temp, "wb") as f:
        f.write(yeni_metin.encode(encoding))
    os.replace(temp, M3U_FILE)
    print("\n===================================")
    print("SHOW TV TAMAMLANDI - Dosya:", M3U_FILE)
    print("Toplam kayit (eski+yeni):", len(sirali_kayitlar))
    print("===================================")
    return True

async def main():
    print("===================================")
    print("MIRTI68 - SHOW TV - TUM BOLUM + DEVAM")
    print("===================================")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        try:
            sonuclar = await asyncio.gather(*[dizi_bul(browser, d) for d in DIZILER])
        finally:
            await browser.close()
    yeni_tum = []
    bulunamayan = []
    for dizi, liste in zip(DIZILER, sonuclar):
        if not liste:
            bulunamayan.append(dizi["name"])
        else:
            yeni_tum.extend(liste)
    # Yeni hic yoksa bile dosya silinmez, eski aynen kalir
    if not yeni_tum:
        print("\nYeni bulunamadi. Eski dosya aynen korunuyor.")
        return
    listeyi_guncelle(yeni_tum, bulunamayan)

if __name__ == "__main__":
    asyncio.run(main())
