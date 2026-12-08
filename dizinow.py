
import re
import time
import json
from urllib.parse import urljoin, urlparse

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
    "dizi-izle",
    "dizi-arsivi",
    "program-izle",
    "program-arsivi",
    "canli-yayin",
    "yayin-akisi",
    "now-haber",
    "now-spor",
    "filmler",
    "diger",
}

def temiz_url(url):
    return url.split("?")[0].split("#")[0].rstrip("/")


def dizi_adini_bul(text, url):
    text = (text or "").strip()
    satirlar = [
        x.strip()
        for x in text.splitlines()
        if x.strip()
    ]

    if satirlar:
        return satirlar[0][:100]

    return urlparse(url).path.split("/")[-1].replace("-", " ").title()


def dizi_linklerini_bul(page):
    diziler = {}

    for liste_url in LISTELER:
        print(f"\nListe taranıyor: {liste_url}")

        try:
            page.goto(liste_url, timeout=60000)
            page.wait_for_timeout(4000)

            for _ in range(5):
                page.evaluate(
                    "window.scrollTo(0, document.body.scrollHeight)"
                )
                page.wait_for_timeout(1000)

            links = page.locator("a[href]").evaluate_all("""
                els => els.map(a => ({
                    href: a.href,
                    text: a.innerText
                }))
            """)

            for item in links:
                url = temiz_url(item["href"])

                parsed = urlparse(url)

                if parsed.hostname not in (
                    "www.nowtv.com.tr",
                    "nowtv.com.tr"
                ):
                    continue

                path = parsed.path.strip("/")

                if not path or "/" in path:
                    continue

                slug = path.lower()

                if slug in HARIC:
                    continue

                ad = dizi_adini_bul(item["text"], url)

                if not ad or len(ad) < 2:
                    continue

                diziler[slug] = {
                    "ad": ad,
                    "slug": slug,
                    "url": url
                }

            print(
                f"Bulunan toplam dizi: {len(diziler)}",
                flush=True
            )

        except Exception as e:
            print(f"Liste hatası: {e}", flush=True)

    return list(diziler.values())


def logo_bul(page):
    try:
        return page.locator(
            'meta[property="og:image"]'
        ).get_attribute("content") or ""
    except Exception:
        return ""


def bolumleri_bul(page, dizi):
    sonuc = {}

    try:
        page.goto(dizi["url"], timeout=60000)
        page.wait_for_timeout(3500)

        for _ in range(8):
            links = page.locator(
                "a[href]"
            ).evaluate_all(
                "(els) => els.map(a => ({"
                "href:a.href, text:a.innerText"
                "}))"
            )

            for item in links:
                url = temiz_url(item["href"])
                path = urlparse(url).path

                slug = re.escape(dizi["slug"])

                desenler = [
                    rf"/{slug}/bolum/(\d+)",
                    rf"/{slug}/bolumler/(\d+)(?:/([^/]+))?"
                ]

                for desen in desenler:
                    m = re.search(desen, path, re.I)

                    if not m:
                        continue

                    no = int(m.group(1))

                    if no <= 0:
                        continue

                    sonuc[no] = {
                        "no": no,
                        "url": url,
                        "ad": item["text"].strip()
                    }

            page.evaluate(
                "window.scrollTo(0, document.body.scrollHeight)"
            )

            page.wait_for_timeout(1200)

        print(
            f"  {dizi['ad']}: {len(sonuc)} bölüm",
            flush=True
        )

    except Exception as e:
        print(
            f"  Bölüm hatası {dizi['ad']}: {e}",
            flush=True
        )

    return sorted(
        sonuc.values(),
        key=lambda x: x["no"]
    )


def main():
    out = ["#EXTM3U"]

    toplam_dizi = 0
    toplam_bolum = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        context = browser.new_context(
            user_agent=HEADERS["User-Agent"]
        )

        page = context.new_page()

        diziler = dizi_linklerini_bul(page)

        print("\n==============================")
        print("NOW TÜM DİZİLER")
        print("==============================")

        print(
            json.dumps(
                diziler,
                ensure_ascii=False,
                indent=2
            )
        )

        for dizi in diziler:
            print(
                f"\n[{dizi['ad']}]",
                flush=True
            )

            try:
                page.goto(dizi["url"], timeout=60000)
                page.wait_for_timeout(2000)

                logo = logo_bul(page)

                bolumler = bolumleri_bul(page, dizi)

                if not bolumler:
                    print(
                        "  Bölüm bulunamadı",
                        flush=True
                    )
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

                    # Resmî bölüm sayfası
                    out.append(bolum["url"])

                    toplam_bolum += 1

                toplam_dizi += 1

            except Exception as e:
                print(
                    f"  Dizi hatası: {e}",
                    flush=True
                )

            time.sleep(1)

        browser.close()

    with open(
        CIKTI,
        "w",
        encoding="utf-8"
    ) as f:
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
                
