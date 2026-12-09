import re
import time
import json
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

BASE = "https://www.nowtv.com.tr"
CIKTI = "dizinow.m3u"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120 Safari/537.36"
    )
}

LISTELER = [
    f"{BASE}/dizi-izle",
    f"{BASE}/dizi-arsivi",
]

HARIC = {
    "dizi-izle", "dizi-arsivi", "program-izle", "program-arsivi",
    "canli-yayin", "yayin-akisi", "now-haber", "now-spor",
    "filmler", "diger", "fragmanlar", "ozetler", "foto-galeri",
}

ATLANACAK = ("/ozet/", "/ozetler/", "/foto-galeri", "/fragman", "/tanitim")

def temiz_url(url):
    return (url or "").split("?")[0].split("#")[0].rstrip("/")

def slug_temiz(slug):
    return re.sub(r"[^a-z0-9-]", "", slug.lower().strip("-"))

def dizi_adini_bul(text, url):
    text = (text or "").strip()
    satirlar = [x.strip() for x in text.splitlines() if x.strip()]
    if satirlar:
        # Kart içindeki ilk satır genelde dizi adıdır
        return satirlar[0][:100]
    return urlparse(url).path.split("/")[-1].replace("-", " ").upper()

def next_data_dizileri(page):
    """Next.js gömülü JSON içinden dizi sluglarını çıkar."""
    bulunan = {}
    try:
        raw = page.evaluate(
            "() => { const el = document.getElementById('__NEXT_DATA__'); "
            "return el ? el.textContent : ''; }"
        )
        if not raw:
            return bulunan
        data = json.loads(raw)
        metin = json.dumps(data, ensure_ascii=False)
        # /slug , "slug": "xxx" , /dizi/slug gibi kalıplar
        for m in re.finditer(r'"(?:slug|url|href)"\s*:\s*"/?([a-z0-9][a-z0-9\-]{2,})"', metin):
            slug = slug_temiz(m.group(1))
            if slug and slug not in HARIC and "/" not in slug:
                bulunan[slug] = slug
        for m in re.finditer(r'/(dizi|diziler)/([a-z0-9][a-z0-9\-]{2,})', metin):
            slug = slug_temiz(m.group(2))
            if slug and slug not in HARIC:
                bulunan[slug] = slug
    except Exception as e:
        print(f"  NEXT_DATA hatası: {e}", flush=True)
    return bulunan

def dizi_linklerini_bul(page):
    diziler = {}

    for liste_url in LISTELER:
        print(f"\nListe taranıyor: {liste_url}", flush=True)
        try:
            page.goto(liste_url, timeout=60000)
            page.wait_for_timeout(4000)

            # Sonsuz kaydırma + Daha Fazla butonu varsa tıkla
            for _ in range(12):
                try:
                    btn = page.locator("text=Daha Fazla").first
                    if btn.is_visible():
                        btn.click(timeout=2000)
                        page.wait_for_timeout(1500)
                except Exception:
                    pass
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1000)

            # 1) Normal linkler
            try:
                links = page.locator("a[href]").evaluate_all(
                    "els => els.map(a => ({href: a.href, text: a.innerText}))"
                )
                for item in links:
                    url = temiz_url(item["href"])
                    parsed = urlparse(url)
                    if parsed.hostname not in ("www.nowtv.com.tr", "nowtv.com.tr"):
                        continue
                    path = parsed.path.strip("/")
                    if not path or "/" in path:
                        continue
                    slug = slug_temiz(path)
                    if slug in HARIC:
                        continue
                    ad = dizi_adini_bul(item["text"], url)
                    if not ad or len(ad) < 2:
                        continue
                    diziler[slug] = {"ad": ad.upper(), "slug": slug, "url": url}
            except Exception as e:
                print(f"  Link tarama hatası: {e}", flush=True)

            # 2) Next.js JSON - asıl dizi listesi genelde burada
            for slug in next_data_dizileri(page):
                if slug not in diziler:
                    diziler[slug] = {
                        "ad": slug.replace("-", " ").upper(),
                        "slug": slug,
                        "url": f"{BASE}/{slug}",
                    }

            print(f"Bulunan toplam dizi: {len(diziler)}", flush=True)

        except Exception as e:
            print(f"Liste hatası: {e}", flush=True)

    # Elle garanti listesi - site listeden düşürse bile bunlar girsin
    for slug in ["yeralti", "kizilcik-serbeti", "uzak-sehir"]:
        if slug not in diziler:
            diziler[slug] = {
                "ad": slug.replace("-", " ").upper(),
                "slug": slug,
                "url": f"{BASE}/{slug}",
            }

    return list(diziler.values())

def logo_bul(page):
    try:
        logo = page.locator('meta[property="og:image"]').get_attribute("content") or ""
        if logo:
            return logo
        # Yedek: sayfadaki ilk büyük program görseli
        img = page.locator("img[src*='Programlar'], img[src*='Dizi']").first.get_attribute("src") or ""
        if img.startswith("/"):
            return BASE + img
        return img
    except Exception:
        return ""

def bolumleri_bul(page, dizi):
    sonuc = {}
    slug = re.escape(dizi["slug"])

    # Hem ana sayfa hem /bolumler sayfası tara
    taranacak = [dizi["url"], f"{dizi['url']}/bolumler", f"{BASE}/{dizi['slug']}/bolumler"]

    for hedef in taranacak:
        try:
            page.goto(hedef, timeout=60000)
            page.wait_for_timeout(3000)

            for _ in range(8):
                # Daha Fazla varsa tıkla
                try:
                    btn = page.locator("text=Daha Fazla").first
                    if btn.is_visible():
                        btn.click(timeout=2000)
                        page.wait_for_timeout(1200)
                except Exception:
                    pass

                links = page.locator("a[href]").evaluate_all(
                    "(els) => els.map(a => ({href:a.href, text:a.innerText}))"
                )

                for item in links:
                    url = temiz_url(item["href"])
                    if any(x in url.lower() for x in ATLANACAK):
                        continue
                    path = urlparse(url).path
                    # /slug/bolumler/26 , /slug/bolumler/26/xxxx , /slug/26-bolum
                    desenler = [
                        rf"/{slug}/bolumler/(\d+)(?:/|$)",
                        rf"/{slug}/bolum/(\d+)(?:/|$)",
                        rf"/{slug}/(\d+)-bolum(?:/|$)",
                    ]
                    for desen in desenler:
                        m = re.search(desen, path, re.I)
                        if not m:
                            continue
                        no = int(m.group(1))
                        if no <= 0:
                            continue
                        ad = (item["text"] or "").strip().splitlines()[0][:120] if item["text"] else ""
                        if no not in sonuc:
                            sonuc[no] = {"no": no, "url": url, "ad": ad}
                        break

                # NEXT_DATA içinden de bölüm no çıkar
                try:
                    raw = page.evaluate(
                        "() => { const el = document.getElementById('__NEXT_DATA__'); "
                        "return el ? el.textContent : ''; }"
                    )
                    if raw:
                        for m in re.finditer(rf"/{slug}/bolumler/(\d+)", raw):
                            no = int(m.group(1))
                            if no > 0 and no not in sonuc:
                                sonuc[no] = {
                                    "no": no,
                                    "url": f"{BASE}/{dizi['slug']}/bolumler/{no}",
                                    "ad": "",
                                }
                except Exception:
                    pass

                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1000)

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
                bolumler = bolumleri_bul(page, dizi)

                if not bolumler:
                    print("  Bölüm bulunamadı", flush=True)
                    continue

                grup = f"NOW TV - {dizi['ad']}"

                for bolum in bolumler:
                    ad = bolum["ad"]
                    if not ad:
                        ad = f"{dizi['ad']} {bolum['no']}. BÖLÜM"
                    out.append(
                        f'#EXTINF:-1 tvg-logo="{logo}" '
                        f'group-title="{grup}",{ad}'
                    )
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
