
# ==========================================================
# MIRTI68 - NOW TV DIZI YAYIN BULUCU
# OMUR USTA + YERALTI
#
# CIKTILAR:
#   dizinow.m3u
#   debug_springstreams.js
#   debug_gateway_*.txt
#   debug_direct_*.txt
#   debug_network_*.txt
#   debug_page_*.html
#
# Python 3 + Playwright
# ==========================================================

import re
import json
import urllib.request
from urllib.parse import urlencode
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

GATEWAY = (
    "https://w2epsrhsbnit.merlincdn.net"
    "/api/gateway/index"
)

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
            return link_temizle(m.group(1) if m.lastindex else m.group(0))

    return ""


def pdt_bul(html):
    if not html:
        return "", ""

    # Video nesnesinde ID ve video_code birlikteyse
    m = re.search(
        r'"id"\s*:\s*(\d+)[^{}]{0,1500}?'
        r'"video_code"\s*:\s*"(PDT[^"]+)"',
        html,
        re.I
    )

    if m:
        return m.group(1), m.group(2)

    # video_code bulunursa
    m = re.search(
        r'"video_code"\s*:\s*"(PDT[^"]+)"',
        html,
        re.I
    )

    if m:
        kod = m.group(1)
        id_m = re.search(
            r'"id"\s*:\s*(\d+)',
            html
        )

        return (
            id_m.group(1) if id_m else "",
            kod
        )

    # Son çare PDT kodu
    m = re.search(r'(PDT[A-Z0-9_]+)', html, re.I)

    if m:
        return "", m.group(1)

    return "", ""


def video_sec(adresler):
    # Öncelik özel HLS adresi
    for url in adresler:
        low = url.lower()

        if (
            "erbvr" in low
            and "hlssubplaylist" in low
            and ".m3u8" in low
        ):
            return url

    # Normal HLS
    for url in adresler:
        if ".m3u8" in url.lower():
            return url

    # SMIL
    for url in adresler:
        if ".smil" in url.lower():
            return url

    return None


def metinden_video_bul(metin, bulunan):
    if not metin:
        return

    metin = metin.replace("\\/", "/")

    kaliplar = [
        r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*',
        r'https?://[^\s"\'<>\\]+\.smil[^\s"\'<>\\]*',
        r'https?://[^\s"\'<>\\]*erbvr[^\s"\'<>\\]*',
        r'https?://[^\s"\'<>\\]*hlssubplaylist[^\s"\'<>\\]*',
    ]

    for pat in kaliplar:
        for url in re.findall(pat, metin, re.I):
            url = url.rstrip("),;")

            if url not in bulunan:
                bulunan.append(url)
                log(f"    [VIDEO BULUNDU] {url[:220]}")

    # JSON içindeki adresleri tara
    try:
        data = json.loads(metin)

        def tara(obj):
            if isinstance(obj, dict):
                for value in obj.values():
                    if isinstance(value, str):
                        low = value.lower()

                        if any(x in low for x in [
                            ".m3u8",
                            ".smil",
                            "erbvr",
                            "hlssubplaylist"
                        ]):
                            url = value.replace("\\/", "/")

                            if url.startswith("//"):
                                url = "https:" + url

                            if url not in bulunan:
                                bulunan.append(url)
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

        # Oynatici ile ilgili satirlari ayri dosyaya yaz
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
# GATEWAY ISTEKLERI
# ----------------------------------------------------------

def gateway_dene(
    context,
    video_id,
    video_code,
    slug,
    bolum_no,
    bolum_url
):
    """
    Bu bölüm Gateway'e tanı amaçlı istek gönderir.
    Payload alanları henüz NOW TV tarafından doğrulanmış
    değildir. Dönen yanıtlar debug dosyasına kaydedilir.
    """

    bulunan = []

    debug = f"debug_direct_{slug}_{bolum_no}.txt"

    dosyaya_yaz(
        debug,
        "\n\n========== YENI DENEME =========="
    )

    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "tr-TR,tr;q=0.9",
        "Origin": BASE,
        "Referer": bolum_url,
        "Content-Type": "application/json",
    }

    payloadlar = [
        {"video_code": video_code},
        {"code": video_code},
        {
            "video_code": video_code,
            "video_id": video_id
        },
        {
            "id": video_id,
            "video_code": video_code
        },
        {"name": video_code},
    ]

    for sira, payload in enumerate(payloadlar, 1):
        log(f"    [PY GATEWAY] POST deneme {sira}")

        try:
            response = context.request.post(
                GATEWAY,
                data=json.dumps(payload),
                headers=headers,
                timeout=25000
            )

            status = response.status
            body = response.text()

            log(
                f"    [PY GATEWAY] "
                f"HTTP {status} / {len(body)} karakter"
            )

            dosyaya_yaz(
                debug,
                f"\nPOST DENEME {sira}\n"
                f"PAYLOAD:\n"
                f"{json.dumps(payload, ensure_ascii=False)}\n"
                f"STATUS: {status}\n"
                f"YANIT:\n{body}\n"
            )

            metinden_video_bul(body, bulunan)

            if video_sec(bulunan):
                break

        except Exception as e:
            log(f"    [PY GATEWAY HATA] {e}")

            dosyaya_yaz(
                debug,
                f"\nPOST DENEME {sira} HATA: {e}"
            )

    # GET denemesi
    try:
        get_url = (
            GATEWAY
            + "?"
            + urlencode({"video_code": video_code})
        )

        response = context.request.get(
            get_url,
            headers=headers,
            timeout=25000
        )

        body = response.text()

        log(
            f"    [PY GATEWAY GET] "
            f"HTTP {response.status} / {len(body)} karakter"
        )

        dosyaya_yaz(
            debug,
            f"\nGET STATUS: {response.status}\n"
            f"GET YANIT:\n{body}\n"
        )

        metinden_video_bul(body, bulunan)

    except Exception as e:
        log(f"    [PY GATEWAY GET HATA] {e}")

        dosyaya_yaz(
            debug,
            f"\nGET HATA: {e}"
        )

    return bulunan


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

    gateway_debug = (
        f"debug_gateway_{slug}_{bolum_no}.txt"
    )

    def on_request(request):
        try:
            url = request.url
            low = url.lower()

            if any(x in low for x in [
                "gateway",
                "events",
                ".m3u8",
                ".smil",
                "erbvr",
                "hlssubplaylist"
            ]):
                kayit = (
                    f"\n{request.method} {url}\n"
                )

                log(
                    f"    [NET REQ] "
                    f"{request.method} {url[:200]}"
                )

                if request.post_data:
                    kayit += (
                        f"POST DATA:\n"
                        f"{request.post_data}\n"
                    )

                    log(
                        f"    [POST DATA] "
                        f"{request.post_data[:1000]}"
                    )

                dosyaya_yaz(network_debug, kayit)

        except Exception:
            pass

    def on_response(response):
        try:
            url = response.url
            low = url.lower()

        except Exception:
            return

        # Video adresleri
        if any(x in low for x in [
            ".m3u8",
            ".smil",
            "erbvr",
            "hlssubplaylist"
        ]):
            if url not in bulunan:
                bulunan.append(url)

                log(
                    f"    [VIDEO NET] {url[:220]}"
                )

            return

        # Gateway ve events yanitlari
        if "gateway" in low or "/events" in low:
            try:
                body = response.text()

                log(
                    f"    [GW RES] "
                    f"HTTP {response.status} "
                    f"len={len(body)}"
                )

                dosyaya_yaz(
                    gateway_debug,
                    f"\n=== {response.request.method} "
                    f"{url} HTTP {response.status} ===\n"
                    f"{body}\n"
                )

                metinden_video_bul(body, bulunan)

            except Exception as e:
                log(f"    [GW OKUMA HATA] {e}")

    page.on("request", on_request)
    page.on("response", on_response)

    try:
        # Bolum sayfasini ac
        page.goto(
            bolum_url,
            timeout=45000,
            wait_until="domcontentloaded"
        )

        page.wait_for_timeout(3500)

        # HTML kaydet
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

        # Oynat dugmesini dene
        seciciler = [
            ".play-button",
            ".vjs-big-play-button",
            "button[aria-label*=Oynat]",
            "button[aria-label*=Play]",
            ".video-player",
            ".player",
            "video",
        ]

        for selector in seciciler:
            try:
                element = page.locator(selector).first

                if element.count() > 0:
                    element.click(timeout=1500)

                    log(
                        f"    [PLAYER] Tiklandi: {selector}"
                    )

                    page.wait_for_timeout(2500)
                    break

            except Exception:
                continue

        # Oynaticinin ag isteklerini bekle
        page.wait_for_timeout(6000)

        # Kaynaklardan video ara
        try:
            resources = page.evaluate("""
                () => performance
                    .getEntriesByType('resource')
                    .map(x => x.name)
                    .filter(x =>
                        /m3u8|smil|erbvr|hlssubplaylist/i.test(x)
                    )
            """)

            for url in resources or []:
                if url not in bulunan:
                    bulunan.append(url)

                    log(
                        f"    [PERFORMANCE] {url[:220]}"
                    )

        except Exception:
            pass

        # Video bulunamadiysa Gateway dene
        if not video_sec(bulunan) and video_code:
            log(
                "    [GATEWAY DIRECT] "
                "Python tarafindan istek deneniyor"
            )

            direct = gateway_dene(
                context,
                video_id,
                video_code,
                slug,
                bolum_no,
                bolum_url
            )

            for url in direct:
                if url not in bulunan:
                    bulunan.append(url)

        # Sonuc
        video = video_sec(bulunan)

        if video:
            return video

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

    # SpringStreams JS dosyasini indir
    springstreams_indir()

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True
        )

        context = browser.new_context(
            user_agent=HEADERS["User-Agent"],
            locale="tr-TR"
        )

        page = context.new_page()

        for ad, slug, liste_url in DIZILER:

            log(f"\n========== {ad} ==========")

            bolumler = {}

            # Bolum listesini oku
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

            # Eksik bolumleri kontrol et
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

            # Dizi logosunu bul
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

            # Her bolumu tara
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

    # M3U dosyasini yaz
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
