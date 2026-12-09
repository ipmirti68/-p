import re
import time
import json
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

BASE = "https://www.nowtv.com.tr"
CIKTI = "dizinow.m3u"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
}

# YENİ DİZİ EKLERKEN BURAYA 1 TANE GÜNCEL BÖLÜM LİNKİ EKLEMEN YETERLİ
# Link aynen senin attığın gibi olacak: /Yeralti/bolum/16
TOHUM_URLLER = [
    "https://www.nowtv.com.tr/Yeralti/bolum/25",
    # Örnek: "https://www.nowtv.com.tr/KizilcikSerbeti/bolum/120",
    # Örnek: "https://www.nowtv.com.tr/UzakSehir/bolum/50",
]

DIZI_ADLARI = {
    "yeralti": "YERALTI",
    "kizilcikserbeti": "KIZILCIK SERBETI",
    "uzaksehir": "UZAK SEHIR",
}

ATLANACAK = ("/ozet/", "/ozetler/", "/foto-galeri", "/fragman", "/tanitim")

def temiz_url(url):
    return (url or "").split("?")[0].split("#")[0].rstrip("/")

def dizi_linklerini_bul(page):
    # SADECE tohumdan - site listesini tarama, sahte / yanlış slug girmesin
    diziler = {}
    for url in TOHUM_URLLER:
        url = temiz_url(url)
        # /Yeralti/bolum/25 -> slug=Yeralti (büyük harfli hali korunuyor)
        m = re.search(r"nowtv\.com\.tr/([^/]+)/bolum/(\d+)", url, re.I)
        if not m:
            print(f"  Tohum tanınmadı, atlandı: {url}", flush=True)
            continue
        slug_orj = m.group(1)  # Yeralti gibi, aynen koru
        slug_kucuk = slug_orj.lower()
        ad = DIZI_ADLARI.get(slug_kucuk, slug_orj.replace("-", " ").upper())
        diziler[slug_kucuk] = {
            "ad": ad,
            "slug": slug_orj,  # URL'de kullanılacak hali
            "slug_kucuk": slug_kucuk,
            "url": f"{BASE}/{slug_orj}",
            "tohum": url,
        }
    sonuc = list(diziler.values())
    print(f"[NOW DİZİ] {len(sonuc)} dizi (sadece tohum)", flush=True)
    for d in sonuc:
        print(f"  - {d['ad']} -> {d['url']} | tohum: {d['tohum']}", flush=True)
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
    slug = dizi["slug"]  # Yeralti
    slug_esc = re.escape(slug)

    # ÖNCE tohum sayfası - o sayfada bütün bölümler listeli
    taranacak = []
    if dizi.get("tohum"):
        taranacak.append(dizi["tohum"])
    taranacak += [dizi["url"], f"{BASE}/{slug}/bolumler", f"{BASE}/{slug}"]

    for hedef in taranacak:
        try:
            print(f"  Taranıyor: {hedef}", flush=True)
            page.goto(hedef, timeout=60000)
            page.wait_for_timeout(3000)

            bos_tur = 0
            for tur in range(20):
                # 1) DOM linkleri
                try:
                    links = page.locator("a[href]").evaluate_all(
                        "(els) => els.map(a => ({href:a.href, text:a.innerText}))"
                    )
                    for item in links:
                        url = temiz_url(item["href"])
                        if any(x in url.lower() for x in ATLANACAK):
                            continue
                        # GERÇEK KALIP: /Yeralti/bolum/16 - büyük/küçük harf farketmez
                        m = re.search(rf"/{slug_esc}/bolum/(\d+)(?:/|$)", url, re.I)
                        if not m:
                            # Yedek kalıplar
                            m2 = re.search(rf"/{slug_esc}/bolumler/(\d+)(?:/|$)", url, re.I)
                            if not m2:
                                continue
                            m = m2
                        no = int(m.group(1))
                        if no <= 0 or no > 1000:
                            continue
                        if no not in sonuc:
                            ad = (item["text"] or "").strip().splitlines()[0][:120] if item["text"] else ""
                            # Link metni boşsa standart ad üret
                            if not ad or len(ad) < 3:
                                ad = f"{dizi['ad']} {no}. BÖLÜM"
                            sonuc[no] = {"no": no, "url": url, "ad": ad}
                except Exception:
                    pass

                # 2) Sayfa kaynağı - JS ile basılan linkler burada da olabilir
                try:
                    html = page.content()
                    for m in re.finditer(rf"/{slug_esc}/bolum/(\d+)", html, re.I):
                        no = int(m.group(1))
                        if no > 0 and no not in sonuc:
                            sonuc[no] = {"no": no, "url": f"{BASE}/{slug}/bolum/{no}", "ad": f"{dizi['ad']} {no}. BÖLÜM"}
                except Exception:
                    pass

                onceki = len(sonuc)

                # Daha Fazla / kaydırma
                try:
                    btn = page.locator("text=Daha Fazla").first
                    if btn.is_visible():
                        btn.click(timeout=2000)
                        page.wait_for_timeout(1200)
                except Exception:
                    pass
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1000)

                print(f"    Tarama {tur+1}: {len(sonuc)} bölüm", flush=True)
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

def main():
    out = ["#EXTM3U"]
    toplam_dizi = 0
    toplam_bolum = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(user_agent=HEADERS["User-Agent"])
        page = context.new_page()

        diziler = dizi_linklerini_bul(page)

        print("\n==============================")
        print("NOW TÜM DİZİLER")
        print("==============================")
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
                    print("  Bölüm bulunamadı", flush=True)
                    continue

                grup = f"NOW TV - {dizi['ad']}"

                for bolum in bolumler:
                    ad = bolum["ad"] or f"{dizi['ad']} {bolum['no']}. BÖLÜM"
                    # Adı standart yap: YERALTI 16. BÖLÜM
                    if str(bolum["no"]) not in ad:
                        ad = f"{dizi['ad']} {bolum['no']}. BÖLÜM"
                    out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad}')
                    out.append(bolum["url"])
                    toplam_bolum += 1

                toplam_dizi += 1

            except Exception as e:
                print(f"  Dizi hatası: {e}", flush=True)
            time.sleep(1)

        browser.close()

    with open(CIKTI, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    print("\n==============================")
    print("NOW M3U TAMAMLANDI")
    print("==============================")
    print(f"Bulunan diziler : {len(diziler)}")
    print(f"İşlenen diziler : {toplam_dizi}")
    print(f"Bulunan bölümler: {toplam_bolum}")
    print(f"Dosya           : {CIKTI}")

if __name__ == "__main__":
    main()
