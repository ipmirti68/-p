
# ==========================================================
# MIRTI68 - NOW TV DIZI YAYIN BULUCU
# OMUR USTA + YERALTI
#
# GERCEK YAYIN YAKALAMA:
#   tdywsbbzdx.erbvr.com
#   playlist.m3u8
#   hlssubplaylist-*.m3u8
#
# CIKTILAR:
#   dizinow.m3u
#   debug_springstreams.js
#   debug_springstreams_ozet.txt
#   debug_network_*.txt
#   debug_page_*.html
#
# Python 3 + Playwright
# ==========================================================

import re
import json
import urllib.request
from playwright.sync_api import sync_playwright


# ----------------------------------------------------------
# AYARLAR
# ----------------------------------------------------------

DIZILER = [
    (
        "OMUR USTA",
        "Omur-Usta",
        "https://www.nowtv.com.tr/Omur-Usta/bolumler"
    ),
    (
        "YERALTI",
        "Yeralti",
        "https://www.nowtv.com.tr/Yeralti/bolum/25"
    ),
]

CIKTI = "dizinow.m3u"

BASE = "https://www.nowtv.com.tr"

SPRING_JS = (
    "https://www.nowtv.com.tr"
    "/js/springstreams.js?v=1.1.344"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": "https://www.nowtv.com.tr/",
}


# ----------------------------------------------------------
# GENEL FONKSIYONLAR
# ----------------------------------------------------------

def log(mesaj):
    print(mesaj, flush=True)


def dosyaya_yaz(dosya, metin):
    try:
        with open(dosya, "a", encoding="utf-8") as f:
            f.write(str(metin) + "\n")
    except Exception as e:
        log(f"[DOSYA HATA] {dosya}: {e}")


def istek(url, headers=None):
    h = dict(HEADERS)

    if headers:
        h.update(headers)

    req = urllib.request.Request(url, headers=h)

    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="ignore")


def link_temizle(url):
    if not url:
        return ""

    url = url.replace("\\/", "/")
    url = url.replace("\\u002f", "/")
    url = url.strip()

    if url.startswith("//"):
        url = "https:" + url

    elif url.startswith("/"):
        url = BASE + url

    return url.split("?")[0].split("#")[0]


def logo_bul(html):
    if not html:
        return ""

    kaliplar = [
        r'property="og:image"\s+content="([^"]+)"',
        r'https?://[^\s"\'<>\\]*?cover-photo[^\s"\'<>\\]*?\.jpg',
        r'https?://[^\s"\'<>\\]*?large_image[^\s"\'<>\\]*',
        r'https?://[^\s"\'<>\\]*?Programlar/[^"\s<>\\]*?\.jpg',
    ]

    for pat in kaliplar:
        m = re.search(pat, html, re.I)

        if m:
            return link_temizle(
                m.group(1) if m.lastindex else m.group(0)
            )

    return ""


def pdt_bul(html):
    if not html:
        return "", ""

    m = re.search(
        r'"id"\s*:\s*(\d+)[^{}]{0,1500}?'
        r'"video_code"\s*:\s*"(PDT[^"]+)"',
        html,
        re.I
    )

    if m:
        return m.group(1), m.group(2)

    m = re.search(
        r'"video_code"\s*:\s*"(PDT[^"]+)"',
        html,
        re.I
    )

    if m:
        kod = m.group(1)

        id_m = re.search(r'"id"\s*:\s*(\d+)', html)

        return (
            id_m.group(1) if id_m else "",
            kod
        )

    m = re.search(r'(PDT[A-Z0-9_]+)', html, re.I)

    if m:
        return "", m.group(1)

    return "", ""


# ----------------------------------------------------------
# GERCEK YAYIN URL KONTROLU
# ----------------------------------------------------------

def yayin_adresi_mi(url):
    if not url:
        return False

    low = url.lower()

    # Reklam ve diger CDN adreslerini alma.
    if "erbvr.com" not in low:
        return False

    # Yalnizca NOW TV yayin listelerini al.
    if ".m3u8" not in low and ".smil" not in low:
        return False

    return True


def video_sec(adresler):
    # 1. Oncelik: Gercek alt HLS listesi
    for url in adresler:
        low = url.lower()

        if (
            "erbvr.com" in low
            and "hlssubplaylist" in low
            and ".m3u8" in low
        ):
            return url

    # 2. Oncelik: Gercek ana HLS listesi
    for url in adresler:
        low = url.lower()

        if (
            "erbvr.com" in low
            and ".m3u8" in low
            and "hlssubplaylist" not in low
        ):
            return url

    # 3. Son care: SMIL
    for url in adresler:
        low = url.lower()

        if "erbvr.com" in low and ".smil" in low:
            return url

    return None


def metinden_video_bul(metin, bulunan):
    if not metin:
        return

    metin = metin.replace("\\/", "/")

    kaliplar = [
        r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*',
        r'https?://[^\s"\'<>\\]+\.smil[^\s"\'<>\\]*',
    ]

    for pat in kaliplar:
        for url in re.findall(pat, metin, re.I):
            url = url.rstrip("),;")

            if yayin_adresi_mi(url) and url not in bulunan:
                bulunan.append(url)
                log(f"    [VIDEO BULUNDU] {url[:220]}")

    try:
        data = json.loads(metin)

        def tara(obj):
            if isinstance(obj, dict):
                for value in obj.values():
                    if isinstance(value, str):
                        metinden_video_bul(value, bulunan)
                    else:
                        tara(value)

            elif isinstance(obj, list):
                for value in obj:
                    tara(value)

        tara(data)

    except Exception:
        pass


# ----------------------------------------------------------
# SPRINGSTREAMS.JS DOSYASINI KAYDET
# ----------------------------------------------------------

def springstreams_indir():
    log("[SPRINGSTREAMS] JavaScript indiriliyor...")

    try:
        js = istek(SPRING_JS)

        with open(
            "debug_springstreams.js",
            "w",
            encoding="utf-8"
        ) as f:
            f.write(js)

        log(
            f"[SPRINGSTREAMS] Kaydedildi: "
            f"{len(js)} karakter"
        )

        satirlar = []

        for i, satir in enumerate(js.splitlines(), 1):
            if re.search(
                r"SpringStreams|gateway|video_code|"
                r"play\s*:|function\s+play|player",
                satir,
                re.I
            ):
                satirlar.append(f"{i}: {satir}")

        with open(
            "debug_springstreams_ozet.txt",
            "w",
            encoding="utf-8"
        ) as f:
            f.write("\n".join(satirlar))

        log(
            f"[SPRINGSTREAMS] Ozet satir: {len(satirlar)}"
        )

    except Exception as e:
        log(f"[SPRINGSTREAMS HATA] {e}")


# ----------------------------------------------------------
# BOLUM VAR MI?
# ----------------------------------------------------------

def bolum_var_mi(page, url, slug, no):
    try:
        response = page.goto(
            url,
            timeout=45000,
            wait_until="domcontentloaded"
        )

        page.wait_for_timeout(1500)

        if response and response.status >= 400:
            return False

        current_url = page.url.lower()

        if (
            current_url.rstrip("/").endswith("/bolumler")
            or current_url.rstrip("/") == BASE.lower()
        ):
            return False

        if slug.lower() not in current_url:
            return False

        title = ""

        try:
            title = (page.title() or "").lower()
        except Exception:
            pass

        html = page.content().lower()

        if "bolum" in title or "bölüm" in title:
            return True

        if any(x in html for x in [
            "video",
            "player",
            "video_code",
            "pdt"
        ]):
            return True

        if len(html) > 10000:
            return True

        return False

    except Exception:
        return False


# ----------------------------------------------------------
# OYNATICIYI BASLAT
# ----------------------------------------------------------

def oynaticiyi_baslat(page):
    seciciler = [
        ".vjs-big-play-button",
        ".play-button",
        "button[aria-label*=Oynat]",
        "button[aria-label*=Play]",
        "[class*=play-button]",
        "[class*=PlayButton]",
        ".video-player",
        ".player",
        "video",
    ]

    for selector in seciciler:
        try:
            locator = page.locator(selector).first

            if locator.count() > 0 and locator.is_visible():
                locator.click(
                    timeout=2500,
                    force=True
                )

                log(f"    [PLAYER] Tiklandi: {selector}")
                page.wait_for_timeout(1200)

        except Exception:
            continue

    # Video elementlerini sessiz oynatmayi dene.
    # Tarayici izin verirse player kaynak istegini baslatir.
    try:
        sonuc = page.evaluate("""
            async () => {
                const videolar = Array.from(
                    document.querySelectorAll('video')
                );

                let sonuc = [];

                for (const video of videolar) {
                    try {
                        video.muted = true;
                        video.volume = 0;
                        video.playsInline = true;

                        const p = video.play();

                        if (p && p.catch) {
                            await p.catch(() => {});
                        }

                        sonuc.push({
                            width: video.videoWidth,
                            height: video.videoHeight,
                            paused: video.paused
                        });
                    } catch (e) {}
                }

                return sonuc;
            }
        """)

        if sonuc:
            log(f"    [VIDEO ELEMENT] {sonuc}")

    except Exception:
        pass


# ----------------------------------------------------------
# VIDEO ADRESI BUL
# ----------------------------------------------------------

def video_bul_sayfada(
    page,
    context,
    bolum_url,
    bolum_no,
    slug,
    ad
):
    bulunan = []

    video_id = ""
    video_code = ""

    network_debug = (
        f"debug_network_{slug}_{bolum_no}.txt"
    )

    # Eski debug dosyasina yeni deneme basligi ekle.
    dosyaya_yaz(
        network_debug,
        "\n\n========== YENI TARAMA =========="
    )

    def adres_ekle(url, kaynak):
        if not yayin_adresi_mi(url):
            return

        if url not in bulunan:
            bulunan.append(url)

            log(
                f"    [{kaynak}] "
                f"{url[:220]}"
            )

            dosyaya_yaz(
                network_debug,
                f"\n[{kaynak}]\n{url}\n"
            )

    # ------------------------------------------------------
    # AG ISTEGI DINLEYICISI
    # ------------------------------------------------------

    def on_request(request):
        try:
            url = request.url
            low = url.lower()

            # Gercek yayin istegini yakala.
            if yayin_adresi_mi(url):
                adres_ekle(url, "VIDEO REQUEST")

            # Oynatici ve kaynak isteklerini debug icin kaydet.
            elif any(x in low for x in [
                "gateway",
                "video_code",
                "player",
                "manifest",
                "stream",
                "merlincdn",
                "erbvr"
            ]):
                kayit = (
                    f"\n{request.method} {url}\n"
                )

                if request.post_data:
                    kayit += (
                        f"POST DATA:\n"
                        f"{request.post_data}\n"
                    )

                dosyaya_yaz(
                    network_debug,
                    kayit
                )

        except Exception:
            pass

    # ------------------------------------------------------
    # AG YANIT DINLEYICISI
    # ------------------------------------------------------

    def on_response(response):
        try:
            url = response.url

            if yayin_adresi_mi(url):
                adres_ekle(url, "VIDEO RESPONSE")

                log(
                    f"    [VIDEO HTTP] "
                    f"{response.status}"
                )

        except Exception:
            pass

    page.on("request", on_request)
    page.on("response", on_response)

    try:
        log("    [SAYFA] Bolum aciliyor...")

        page.goto(
            bolum_url,
            timeout=60000,
            wait_until="domcontentloaded"
        )

        page.wait_for_timeout(4000)

        # HTML kaydet ve PDT kodunu bul.
        try:
            html = page.content()

            with open(
                f"debug_page_{slug}_{bolum_no}.html",
                "w",
                encoding="utf-8"
            ) as f:
                f.write(html)

            video_id, video_code = pdt_bul(html)

            if video_code:
                log(
                    f"    [PDT] ID={video_id} "
                    f"KOD={video_code}"
                )

        except Exception as e:
            log(f"    [PDT HATA] {e}")

        # Oynaticiyi baslat.
        oynaticiyi_baslat(page)

        # Bazi oynaticilar iframe icinde olabilir.
        try:
            for frame in page.frames:
                if frame == page.main_frame:
                    continue

                for selector in [
                    ".vjs-big-play-button",
                    ".play-button",
                    "video",
                    "button[aria-label*=Play]",
                ]:
                    try:
                        element = frame.locator(selector).first

                        if element.count() > 0:
                            element.click(
                                timeout=1500,
                                force=True
                            )

                            log(
                                f"    [IFRAME PLAYER] "
                                f"{selector}"
                            )

                    except Exception:
                        continue

        except Exception:
            pass

        # Yayinin olusmasi icin bekle.
        log("    [BEKLE] Yayin istegi bekleniyor...")

        for tur in range(1, 7):
            page.wait_for_timeout(3000)

            log(
                f"    [TARAMA] {tur}/6 "
                f"- {len(bulunan)} adres"
            )

            if video_sec(bulunan):
                break

            # Bazi playerlar ilk tiklamadan sonra yuklenir.
            if tur == 2:
                oynaticiyi_baslat(page)

        # Performance kaynaklarini da tara.
        try:
            resources = page.evaluate("""
                () => performance
                    .getEntriesByType('resource')
                    .map(x => x.name)
                    .filter(x =>
                        /m3u8|smil|erbvr/i.test(x)
                    )
            """)

            for url in resources or []:
                adres_ekle(url, "PERFORMANCE")

        except Exception as e:
            log(f"    [PERFORMANCE HATA] {e}")

        # Sonuc.
        video = video_sec(bulunan)

        if video:
            log("    [VIDEO SECILDI]")
            return video

        log("    [VIDEO BULUNAMADI]")

        return None

    except Exception as e:
        log(
            f"    [VIDEO HATA] "
            f"{ad} bolum {bolum_no}: {e}"
        )

        return None

    finally:
        try:
            page.remove_listener(
                "request",
                on_request
            )

            page.remove_listener(
                "response",
                on_response
            )

        except Exception:
            pass


# ----------------------------------------------------------
# ANA PROGRAM
# ----------------------------------------------------------

def main():
    log("[NOW TV] Dizi taramasi basladi")

    tum_satirlar = ["#EXTM3U"]

    springstreams_indir()

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=[
                "--autoplay-policy=no-user-gesture-required",
                "--disable-dev-shm-usage",
                "--no-sandbox",
            ]
        )

        context = browser.new_context(
            user_agent=HEADERS["User-Agent"],
            locale="tr-TR",
            viewport={
                "width": 1920,
                "height": 1080
            },
            extra_http_headers={
                "Accept-Language": "tr-TR,tr;q=0.9"
            }
        )

        # Video otomatik oynatma denemesi icin.
        context.add_init_script("""
            Object.defineProperty(
                HTMLMediaElement.prototype,
                'muted',
                {
                    configurable: true,
                    get() {
                        return true;
                    },
                    set() {}
                }
            );
        """)

        page = context.new_page()

        for ad, slug, liste_url in DIZILER:

            log(f"\n========== {ad} ==========")

            bolumler = {}

            # --------------------------------------------------
            # BOLUM LISTESI
            # --------------------------------------------------

            try:
                page.goto(
                    liste_url,
                    timeout=45000,
                    wait_until="domcontentloaded"
                )

                page.wait_for_timeout(3000)

                hrefs = page.evaluate("""
                    () => Array.from(
                        document.querySelectorAll('a')
                    ).map(a => a.getAttribute('href') || '')
                """)

                for href in hrefs or []:
                    url = link_temizle(href)

                    if (
                        f"/{slug.lower()}/bolum/"
                        in url.lower()
                    ):
                        match = re.search(
                            r"/bolum/(\d+)",
                            url,
                            re.I
                        )

                        if match:
                            no = int(match.group(1))
                            bolumler[no] = url

                log(
                    f"  Liste bolumleri: "
                    f"{sorted(bolumler.keys())}"
                )

            except Exception as e:
                log(f"  [LISTE HATA] {e}")

            # --------------------------------------------------
            # EKSIK BOLUMLERI KONTROL ET
            # --------------------------------------------------

            log("  Eksik bolumler kontrol ediliyor: 1-50")

            bos_say = 0

            for no in range(1, 51):

                if no in bolumler:
                    bos_say = 0
                    continue

                url = (
                    f"{BASE}/{slug}/bolum/{no}"
                )

                if bolum_var_mi(
                    page,
                    url,
                    slug,
                    no
                ):
                    bolumler[no] = url
                    bos_say = 0

                    log(f"    [BOLUM VAR] {no}")

                else:
                    bos_say += 1

                    if (
                        bolumler
                        and bos_say >= 5
                        and no > max(bolumler.keys())
                    ):
                        log(
                            f"    {no} sonrasi 5 bos bolum, duruldu"
                        )

                        break

            log(
                f"  {ad}: {len(bolumler)} bolum "
                f"{sorted(bolumler.keys())}"
            )

            if not bolumler:
                continue

            # --------------------------------------------------
            # DIZI LOGOSU
            # --------------------------------------------------

            logo = ""

            try:
                logo = logo_bul(
                    istek(f"{BASE}/{slug}")
                )

            except Exception:
                pass

            if not logo:
                try:
                    page.goto(
                        f"{BASE}/{slug}",
                        timeout=30000,
                        wait_until="domcontentloaded"
                    )

                    page.wait_for_timeout(2000)

                    logo = logo_bul(
                        page.content()
                    )

                except Exception:
                    pass

            log(f"  Logo: {logo}")

            # --------------------------------------------------
            # BOLUM VIDEOLARI
            # --------------------------------------------------

            for no in sorted(bolumler.keys()):

                bolum_url = bolumler[no]

                log(
                    f"\n  VIDEO ARANIYOR: "
                    f"{ad} {no}. BOLUM"
                )

                log(f"  URL: {bolum_url}")

                video = video_bul_sayfada(
                    page,
                    context,
                    bolum_url,
                    no,
                    slug,
                    ad
                )

                if not video:
                    log(
                        "    [ATLANDI] "
                        "Gercek video adresi bulunamadi"
                    )

                    continue

                log(
                    f"    [VIDEO OK] {video[:220]}"
                )

                tum_satirlar.append(
                    f'#EXTINF:-1 tvg-logo="{logo}" '
                    f'group-title="NOW TV - {ad}",'
                    f'{ad} S01E{no:02d}'
                )

                tum_satirlar.append(video)

        browser.close()

    # ------------------------------------------------------
    # M3U DOSYASINI YAZ
    # ------------------------------------------------------

    with open(
        CIKTI,
        "w",
        encoding="utf-8",
        newline="\n"
    ) as f:
        f.write(
            "\n".join(tum_satirlar) + "\n"
        )

    sayi = sum(
        1 for satir in tum_satirlar
        if satir.startswith("#EXTINF")
    )

    log("\n======================================")
    log(f"[BITTI] {CIKTI}")
    log(f"[TOPLAM] {sayi} video adresi yazildi")
    log("======================================")


if __name__ == "__main__":
    main()
