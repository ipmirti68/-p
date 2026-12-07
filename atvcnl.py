
# ==========================================================
# MIRTI68 - ATV CANLI YAYIN ADRESI BULUCU
# Resmi ATV sayfasindan ag isteklerini yakalar
# CIKTI:
#   atv_canli.m3u
#   atv_canli_debug.txt
# ==========================================================

import re
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

PAGE = "https://www.atv.com.tr/canli-yayin"

OUTPUT = "atv_canli.m3u"
DEBUG_FILE = "atv_canli_debug.txt"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/121.0.0.0 Safari/537.36"
)

# Yakalanan adresler
candidates = {}
debug_lines = []


def log(message):

    print(message)
    debug_lines.append(str(message))


def is_media_url(url):

    lower = url.lower()

    return (
        ".m3u8" in lower
        or ".mpd" in lower
        or "manifest" in lower
    )


def is_atv_related(url):

    lower = url.lower()

    keywords = [
        "atv",
        "trkvz",
        "daioncdn",
        "ercdn"
    ]

    return any(x in lower for x in keywords)


def response_handler(response):

    url = response.url

    if not is_media_url(url):
        return

    try:
        status = response.status
    except Exception:
        status = 0

    try:
        content_type = response.headers.get(
            "content-type", ""
        )
    except Exception:
        content_type = ""

    log("\n[MEDYA ISTEGI]")
    log("HTTP: " + str(status))
    log("CONTENT TYPE: " + content_type)
    log("URL: " + url)

    # Yalnızca başarılı HLS adreslerini değerlendir
    if ".m3u8" not in url.lower():
        return

    if status != 200:
        return

    try:

        body = response.text()

        if "#EXTM3U" not in body:
            log("M3U8 içerik doğrulaması başarısız.")
            return

        candidates[url] = {
            "status": status,
            "content_type": content_type
        }

        log("[GECERLI M3U8 BULUNDU]")

    except Exception as e:

        log("Manifest okunamadı: " + str(e))


def main():

    log("=" * 60)
    log("ATV CANLI YAYIN TARAMASI")
    log("=" * 60)

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--autoplay-policy=no-user-gesture-required"
            ]
        )

        context = browser.new_context(
            user_agent=USER_AGENT,
            locale="tr-TR",
            viewport={
                "width": 1365,
                "height": 900
            }
        )

        page = context.new_page()

        page.on("response", response_handler)

        try:

            log("ATV sayfası açılıyor...")

            response = page.goto(
                PAGE,
                wait_until="domcontentloaded",
                timeout=90000
            )

            if response:
                log(
                    "SAYFA HTTP: "
                    + str(response.status)
                )

            page.wait_for_timeout(5000)

            # Video oynatıcısını başlatmayı dene
            try:

                page.evaluate("""
                    async () => {
                        const videos =
                            document.querySelectorAll('video');

                        for (const video of videos) {
                            video.muted = true;

                            try {
                                await video.play();
                            } catch (e) {}
                        }
                    }
                """)

                log("Video oynatma denemesi yapıldı.")

            except Exception as e:

                log("Oynatma denemesi: " + str(e))

            # Oynatıcı ve ağ istekleri için bekle
            for i in range(1, 7):

                page.wait_for_timeout(5000)

                log(
                    "Bekleme: "
                    + str(i * 5)
                    + " saniye"
                )

                # Sayfanın oluşturduğu medya adreslerini de tara
                try:

                    resources = page.evaluate("""
                        () => performance
                            .getEntriesByType('resource')
                            .map(x => x.name)
                    """)

                    for url in resources:

                        if is_media_url(url):

                            log(
                                "[RESOURCE] " + url
                            )

                except Exception:
                    pass

            # Sayfa başlığını kaydet
            try:

                log(
                    "SAYFA BASLIGI: "
                    + page.title()
                )

            except Exception:
                pass

        except Exception as e:

            log("SAYFA HATASI: " + str(e))

        finally:

            browser.close()

    # Debug dosyası
    with open(
        DEBUG_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        f.write("\n".join(debug_lines))

    # M3U oluştur
    if candidates:

        lines = ["#EXTM3U"]

        for index, (url, info) in enumerate(
            candidates.items(),
            1
        ):

            lines.append(
                '#EXTINF:-1 tvg-id="ATV.tr" '
                'group-title="🟨◆ ULUSAL",'
                f'ATV CANLI {index}'
            )

            lines.append(url)

        with open(
            OUTPUT,
            "w",
            encoding="utf-8"
        ) as f:

            f.write("\n".join(lines) + "\n")

        log("")
        log("BULUNAN GECERLI M3U8: " + str(len(candidates)))
        log("M3U DOSYASI: " + OUTPUT)

    else:

        log("")
        log("HENUZ GECERLI M3U8 BULUNAMADI.")
        log("DEBUG DOSYASINI KONTROL ET: " + DEBUG_FILE)

    log("=" * 60)


if __name__ == "__main__":
    main()
