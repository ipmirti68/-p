
import asyncio
import os
import re
import shutil
import codecs
from html import unescape
from playwright.async_api import async_playwright

# ==================================================
# MIRTI68 - SHOW TV OTOMATIK TUM BOLUM
# ==================================================

M3U_FILE = "dizishow.m3u"
BASE = "https://www.showtv.com.tr"
DIZI_LISTE_URL = f"{BASE}/"

TARGET_GROUP = "🟪◆ DİZİ - SHOW  📺⭕"

INFO_URL = (
    "https://raw.githubusercontent.com/"
    "ipmirti68/-p/main/bilgi.mp4"
)

INFO_LOGO = (
    "https://www.freepnglogos.com/uploads/"
    "turk-bayragi-png/turk-bayragi-hareketli-"
    "bayrak-gif-turkey-wavy-flag-png-27.png"
)

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 Chrome/130.0 Safari/537.36"
)

SEMAFOR = asyncio.Semaphore(2)

MAX_DAHA_FAZLA = 60
SAYFA_BEKLEME = 900
VIDEO_BEKLEME = 1800

PAT2 = re.compile(
    r"([a-z0-9-]+)-sezon-(\d+)-bolum-(\d+)-izle/(\d+)",
    re.I
)


# ==================================================
# GENEL YARDIMCILAR
# ==================================================

def temizle(t):
    return unescape(str(t or "")).strip()


def guvenli(v):
    return (
        temizle(v)
        .replace('"', "'")
        .replace("\r", " ")
        .replace("\n", " ")
    )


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
    return [
        (
            f'#EXTINF:-1 tvg-name="***** SHOW TV DİZİ *****" '
            f'tvg-logo="{INFO_LOGO}" '
            f'group-title="{TARGET_GROUP}",BİLGİLENDİRME'
        ),
        INFO_URL
    ]


def dizi_kaydi(d):
    gorunen = d["name"]

    if d.get("episode"):
        gorunen += " - " + d["episode"]

    extinf = (
        f'#EXTINF:-1 tvg-id="" '
        f'tvg-name="{guvenli(gorunen)}" '
        f'tvg-logo="{guvenli(d.get("logo", ""))}" '
        f'tvg-description="{guvenli(d.get("description", ""))}" '
        f'group-title="{TARGET_GROUP}",{guvenli(gorunen)}'
    )

    return [extinf, d["url"]]


# ==================================================
# M3U OKU
# ==================================================

def m3u_oku():

    if not os.path.exists(M3U_FILE):
        return ["#EXTM3U"], [], "\n", False

    with open(M3U_FILE, "rb") as f:
        raw = f.read()

    bom = raw.startswith(codecs.BOM_UTF8)

    metin = raw.decode(
        "utf-8-sig",
        errors="replace"
    )

    newline = "\r\n" if "\r\n" in metin else "\n"

    satirlar = metin.splitlines()

    ilk = next(
        (
            i for i, s in enumerate(satirlar)
            if s.startswith("#EXTINF:")
        ),
        len(satirlar)
    )

    baslik = satirlar[:ilk] or ["#EXTM3U"]
    govde = satirlar[ilk:]

    records = []
    cur = []

    for line in govde:

        if line.startswith("#EXTINF:") and cur:
            records.append(cur)
            cur = []

        cur.append(line)

    if cur:
        records.append(cur)

    return baslik, records, newline, bom


# ==================================================
# OTOMATIK GUNCEL DIZI BUL
# ==================================================

async def dizileri_bul(browser):

    page = await browser.new_page(user_agent=UA)

    bulunan = {}

    try:

        print("[DİZİ] Show TV ana sayfası açılıyor...", flush=True)

        await page.goto(
            DIZI_LISTE_URL,
            wait_until="domcontentloaded",
            timeout=45000
        )

        await page.wait_for_timeout(1800)

        links = await page.locator("a[href]").evaluate_all("""
            els => els.map(a => {
                let kart = a.closest('article, li, section, div');
                return {
                    href: a.href,
                    text: (a.innerText || a.textContent || '').trim(),
                    card: kart ? (kart.innerText || '') : ''
                };
            })
        """)

        for item in links:

            href = temizle(item.get("href", ""))

            m = re.search(
                r"showtv\.com\.tr/dizi/([a-z0-9-]+)/?$",
                href,
                re.I
            )

            if not m:
                continue

            slug = m.group(1).lower()

            if slug in (
                "tum_bolumler",
                "arsivdeki-diziler"
            ):
                continue

            ad = temizle(
                item.get("text", "")
                or item.get("card", "")
            )

            ad = re.sub(
                r"YENİ BÖLÜM|SON BÖLÜM|YAKINDA|"
                r"TÜM BÖLÜMLER|BÖLÜMLERİ İZLE",
                "",
                ad,
                flags=re.I
            )

            ad = re.sub(
                r"\s+",
                " ",
                ad
            ).strip()

            if not ad:
                ad = slug.replace("-", " ").upper()

            if len(ad) > 100:
                ad = slug.replace("-", " ").upper()

            bulunan[slug] = {
                "slug": slug,
                "name": ad.upper()
            }

        sonuc = list(bulunan.values())

        print(
            f"[OTOMATİK DİZİ] {len(sonuc)} dizi bulundu",
            flush=True
        )

        for d in sonuc:
            print(
                "  -",
                d["name"],
                d["slug"],
                flush=True
            )

        return sonuc

    except Exception as e:

        print(
            "[DİZİ LİSTESİ HATASI]",
            str(e)[:300],
            flush=True
        )

        return []

    finally:
        await page.close()


# ==================================================
# HTML ICINDEN GERCEK BOLUM LINKLERINI TOPLA
# ==================================================

def topla_html(html, slug, tum, gorulen):

    html = unescape(html or "")

    html = (
        html
        .replace("\\/", "/")
        .replace("\\u0026", "&")
        .replace("&amp;", "&")
    )

    for m in PAT2.finditer(html):

        bulunan_slug = m.group(1).lower()

        if bulunan_slug != slug.lower():
            continue

        sezon = int(m.group(2))
        bolum = int(m.group(3))
        bid = m.group(4)

        if sezon <= 0 or sezon > 30:
            continue

        if bolum <= 0 or bolum > 1000:
            continue

        if bid == "0":
            continue

        key = (sezon, bolum)

        if key in gorulen:
            continue

        gorulen.add(key)

        url = (
            f"{BASE}/dizi/tum_bolumler/"
            f"{slug}-sezon-{sezon}-bolum-{bolum}-izle/{bid}"
        )

        tum.append(
            (sezon, bolum, url)
        )


# ==================================================
# BUTUN BOLUM SAYFALARINI TARA
# ==================================================

async def bolum_linkleri(page, slug):

    tum = []
    gorulen = set()

    urls = [
        f"{BASE}/dizi/tum_bolumler/{slug}",
        f"{BASE}/dizi/{slug}"
    ]

    for liste_url in urls:

        try:

            print(
                f"  [BÖLÜM LİSTESİ] {liste_url}",
                flush=True
            )

            await page.goto(
                liste_url,
                wait_until="domcontentloaded",
                timeout=35000
            )

            await page.wait_for_timeout(1200)

            onceki_html = ""

            for tur in range(MAX_DAHA_FAZLA):

                html = await page.content()

                if html == onceki_html and tur > 0:

                    print(
                        "  Sayfa değişmedi, durduruldu.",
                        flush=True
                    )

                    break

                onceki_html = html

                topla_html(
                    html,
                    slug,
                    tum,
                    gorulen
                )

                onceki_sayi = len(tum)

                try:
                    await page.evaluate(
                        "window.scrollTo(0, document.body.scrollHeight)"
                    )
                except Exception:
                    pass

                await page.wait_for_timeout(
                    SAYFA_BEKLEME
                )

                tiklandi = False

                seciciler = [
                    "button:has-text('Daha Fazla')",
                    "a:has-text('Daha Fazla')",
                    "button:has-text('Tüm Bölümleri Gör')",
                    "a:has-text('Tüm Bölümleri Gör')",
                    "[class*='load-more']",
                    "[class*='show-more']"
                ]

                for secici in seciciler:

                    try:

                        buton = page.locator(
                            secici
                        ).first

                        if (
                            await buton.count()
                            and await buton.is_visible()
                        ):

                            await buton.click(
                                timeout=2500
                            )

                            tiklandi = True
                            break

                    except Exception:
                        continue

                if not tiklandi:

                    print(
                        "  Daha fazla bölüm düğmesi bulunamadı.",
                        flush=True
                    )

                    break

                await page.wait_for_timeout(1000)

                yeni_html = await page.content()

                topla_html(
                    yeni_html,
                    slug,
                    tum,
                    gorulen
                )

                print(
                    f"  Tarama {tur + 1}: "
                    f"{onceki_sayi} -> {len(tum)}",
                    flush=True
                )

                if len(tum) == onceki_sayi:

                    print(
                        "  Yeni bölüm gelmedi, durduruldu.",
                        flush=True
                    )

                    break

        except Exception as e:

            print(
                "[LİSTE SAYFASI HATASI]",
                liste_url,
                str(e)[:200],
                flush=True
            )

            continue

    tum = sorted(
        tum,
        key=lambda x: (x[0], x[1])
    )

    print(
        f"[BÖLÜM SONUCU] {slug}: {len(tum)} bölüm",
        flush=True
    )

    return tum


# ==================================================
# VIDEO M3U8 YAKALA
# ==================================================

async def video_yakala(page, url):

    bulunan = set()

    def istek_yakala(request):

        u = temizle(
            request.url
        ).replace("\\/", "/")

        if (
            ".m3u8" in u.lower()
            and u.startswith("http")
        ):
            bulunan.add(u)

    def cevap_yakala(response):

        u = temizle(
            response.url
        ).replace("\\/", "/")

        if (
            ".m3u8" in u.lower()
            and u.startswith("http")
        ):
            bulunan.add(u)

    page.on(
        "request",
        istek_yakala
    )

    page.on(
        "response",
        cevap_yakala
    )

    try:

        await page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=25000
        )

        await page.wait_for_timeout(
            VIDEO_BEKLEME
        )

        try:

            html = unescape(
                await page.content()
            )

            html = html.replace("\\/", "/")

            bulunan_html = re.findall(
                r'https?://[^\s"\'<>]+?\.m3u8(?:\?[^\s"\'<>]*)?',
                html,
                re.I
            )

            for u in bulunan_html:
                bulunan.add(u)

        except Exception:
            pass

    except Exception as e:

        print(
            "  Video sayfası açılamadı:",
            str(e)[:150],
            flush=True
        )

    finally:

        page.remove_listener(
            "request",
            istek_yakala
        )

        page.remove_listener(
            "response",
            cevap_yakala
        )

    if not bulunan:
        return ""

    sirali = sorted(
        bulunan,
        key=lambda x: (
            "vmcdn" not in x.lower(),
            "master.m3u8" not in x.lower(),
            len(x)
        )
    )

    return sirali[0]


# ==================================================
# DIZININ BUTUN BOLUMLERINI ISLE
# ==================================================

async def dizi_bul(browser, dizi):

    async with SEMAFOR:

        page = await browser.new_page(
            user_agent=UA
        )

        async def route_block(route):

            if route.request.resource_type in [
                "image",
                "media",
                "font",
                "stylesheet"
            ]:

                await route.abort()

            else:

                await route.continue_()

        await page.route(
            "**/*",
            route_block
        )

        try:

            print(
                f"\n[DİZİ] {dizi['name']}",
                flush=True
            )

            bolumler = await bolum_linkleri(
                page,
                dizi["slug"]
            )

            if not bolumler:

                print(
                    "[BÖLÜM BULUNAMADI]",
                    dizi["name"],
                    flush=True
                )

                return []

            logo = ""
            aciklama = ""

            try:

                await page.goto(
                    f"{BASE}/dizi/{dizi['slug']}",
                    wait_until="domcontentloaded",
                    timeout=25000
                )

                await page.wait_for_timeout(700)

                try:

                    logo = (
                        await page.locator(
                            'meta[property="og:image"]'
                        ).first.get_attribute("content")
                        or ""
                    )

                except Exception:
                    pass

                try:

                    aciklama = (
                        await page.locator(
                            'meta[name="description"]'
                        ).first.get_attribute("content")
                        or ""
                    )

                except Exception:
                    pass

            except Exception:
                pass

            if not logo:
                logo = f"{BASE}/favicon.ico"

            sonuclar = []

            for sezon, bolum, burl in bolumler:

                print(
                    f"  Kontrol: S{sezon} B{bolum}",
                    flush=True
                )

                video = await video_yakala(
                    page,
                    burl
                )

                if video:

                    episode = (
                        f"S{sezon} B{bolum} - "
                        f"{bolum}. Bölüm"
                    )

                    sonuclar.append({
                        "name": dizi["name"],
                        "logo": logo,
                        "description": aciklama,
                        "episode": episode,
                        "date": "",
                        "url": video
                    })

                    print(
                        f"  S{sezon} B{bolum} OK",
                        flush=True
                    )

                else:

                    episode = (
                        f"S{sezon} B{bolum} - "
                        f"{bolum}. Bölüm - GELECEK"
                    )

                    sonuclar.append({
                        "name": dizi["name"],
                        "logo": logo,
                        "description": aciklama,
                        "episode": episode,
                        "date": "",
                        "url": burl
                    })

                    print(
                        f"  S{sezon} B{bolum} video bulunamadı.",
                        flush=True
                    )

            print(
                f"[DİZİ TAMAMLANDI] "
                f"{dizi['name']}: {len(sonuclar)} bölüm",
                flush=True
            )

            return sonuclar

        except Exception as e:

            print(
                "[DİZİ HATASI]",
                dizi["name"],
                str(e)[:300],
                flush=True
            )

            return []

        finally:

            await page.close()


# ==================================================
# M3U KAYIT ANAHTARI
# ==================================================

def kayit_anahtari(record):

    ad = kanal_adi(record).upper()

    m = re.search(
        r"S(\d+)\s*B(\d+)",
        ad
    )

    if m:

        dizi = ad.split(" - S")[0].strip()

        return (
            dizi,
            int(m.group(1)),
            int(m.group(2))
        )

    return (ad, 0, 0)


# ==================================================
# ESKI + YENI KAYITLARI BIRLESTIR
# ==================================================

def listeyi_guncelle(
    yeni_tum,
    bulunamayan_isimler
):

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

    birlesik = {}
    sira = []

    # Eski kayıtları koru
    for record in eski_diziler:

        key = kayit_anahtari(record)

        if key not in birlesik:
            sira.append(key)

        birlesik[key] = record

    # Yeni kayıtları işle
    for d in yeni_tum:

        yeni_rec = dizi_kaydi(d)

        ad_tmp = kanal_adi(
            yeni_rec
        ).upper()

        m = re.search(
            r"S(\d+)\s*B(\d+)",
            ad_tmp
        )

        if m:

            dizi_ad = ad_tmp.split(" - S")[0].strip()

            key = (
                dizi_ad,
                int(m.group(1)),
                int(m.group(2))
            )

        else:

            dizi_ad = ad_tmp
            key = (ad_tmp, 0, 0)

        if key in birlesik:

            eski_url = (
                birlesik[key][-1]
                if birlesik[key]
                else ""
            )

            yeni_url = d["url"]

            yeni_gelecek = (
                "GELECEK" in d.get("episode", "")
            )

            eski_gercek = (
                ".m3u8" in eski_url.lower()
            )

            # Eski gerçek yayını koru
            if yeni_gelecek and eski_gercek:

                print(
                    f"[KORUNDU] {dizi_ad} "
                    f"S{key[1]} B{key[2]}",
                    flush=True
                )

                continue

            # Yeni gerçek yayın eski sayfa kaydını günceller
            birlesik[key] = yeni_rec

            print(
                f"[GÜNCELLENDİ] {dizi_ad} "
                f"S{key[1]} B{key[2]}",
                flush=True
            )

        else:

            sira.append(key)
            birlesik[key] = yeni_rec

            print(
                f"[YENİ EKLENDİ] {dizi_ad} "
                f"S{key[1]} B{key[2]}",
                flush=True
            )

    # Eski kayıtlar silinmez
    sirali_kayitlar = []

    for key in sorted(
        set(sira),
        key=lambda x: (
            x[0],
            x[1],
            x[2]
        )
    ):

        if key in birlesik:
            sirali_kayitlar.append(
                birlesik[key]
            )

    son_records = (
        [eski_info]
        + sirali_kayitlar
        + digerleri
    )

    sonuc = list(baslik)

    for record in son_records:
        sonuc.extend(record)

    yeni_metin = (
        newline.join(sonuc)
        + newline
    )

    if os.path.exists(M3U_FILE):

        shutil.copy2(
            M3U_FILE,
            M3U_FILE + ".bak"
        )

    temp = M3U_FILE + ".tmp"

    encoding = (
        "utf-8-sig"
        if bom
        else "utf-8"
    )

    with open(temp, "wb") as f:

        f.write(
            yeni_metin.encode(encoding)
        )

    os.replace(
        temp,
        M3U_FILE
    )

    print("\n===================================")
    print("SHOW TV TAMAMLANDI")
    print("Dosya:", M3U_FILE)
    print("Toplam eski + yeni kayıt:", len(sirali_kayitlar))
    print("===================================")

    return True


# ==================================================
# ANA PROGRAM
# ==================================================

async def main():

    print("===================================")
    print("MIRTI68 - SHOW TV")
    print("OTOMATİK DİZİ + TÜM BÖLÜMLER")
    print("===================================")

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        try:

            diziler = await dizileri_bul(
                browser
            )

            if not diziler:

                print(
                    "[HATA] Dizi listesi alınamadı."
                )

                return

            sonuclar = await asyncio.gather(
                *[
                    dizi_bul(browser, d)
                    for d in diziler
                ]
            )

        finally:

            await browser.close()

    yeni_tum = []
    bulunamayan = []

    for dizi, liste in zip(
        diziler,
        sonuclar
    ):

        if not liste:

            bulunamayan.append(
                dizi["name"]
            )

        else:

            yeni_tum.extend(liste)

    if not yeni_tum:

        print(
            "\nYeni bölüm bulunamadı."
        )

        print(
            "Eski M3U dosyası korunuyor."
        )

        return

    listeyi_guncelle(
        yeni_tum,
        bulunamayan
    )


if __name__ == "__main__":

    asyncio.run(main())
