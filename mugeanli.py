
# ==========================================================
# MIRTI68 - SADECE MÜGE ANLI
# ATV BOLUM TARAMA - PLAYWRIGHT + ASAGI KAYDIRMA + SECENEKLER
# CIKTI: atv3.m3u
# ==========================================================

import re
import time
import html
import requests
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

BASE = "https://www.atv.com.tr"
SLUG = "muge-anli-ile-tatli-sert"
PAGE = f"{BASE}/{SLUG}/bolumler"
OUTPUT = "atv3.m3u"

GROUP = "🟪◆ HANIM PROGRAMLARI"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/121.0.0.0 Safari/537.36"
)

HEADERS = {
    "User-Agent": USER_AGENT,
    "Referer": BASE + "/",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

# 0 = Bulunan bütün bölümleri işle
LIMIT = 50

session = requests.Session()
session.headers.update(HEADERS)


# ----------------------------------------------------------
# BOLUM LINKLERINI HTML ICERIGINDEN TOPLA
# ----------------------------------------------------------

def extract_episode_links(page):
    found = {}

    try:
        links = page.locator("a[href]").evaluate_all(
            """els => els.map(a => ({
                href: a.href,
                text: (a.innerText || a.textContent || '').trim()
            }))"""
        )

        for item in links:
            href = item.get("href", "")
            match = re.search(
                rf"/{re.escape(SLUG)}/(\d+)-bolum/izle",
                href,
                re.I
            )

            if match:
                number = int(match.group(1))
                found[number] = urljoin(BASE, href.split("?")[0])

    except Exception as e:
        print("DOM bağlantı okuma uyarısı:", e)

    # Sayfanın ham HTML içeriğini de tara
    try:
        source = page.content()

        patterns = [
            rf"""["']([^"' ]*{re.escape(SLUG)}/(\d+)-bolum/izle[^"']*)["']""",
            rf"""\/{re.escape(SLUG)}\/(\d+)-bolum\/izle"""
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, source, re.I):
                try:
                    if len(match.groups()) == 2:
                        href = match.group(1)
                        number = int(match.group(2))
                    else:
                        number = int(match.group(1))
                        href = f"/{SLUG}/{number}-bolum/izle"

                    found[number] = urljoin(BASE, html.unescape(href))
                except Exception:
                    pass

    except Exception as e:
        print("HTML tarama uyarısı:", e)

    return found


# ----------------------------------------------------------
# SAYFAYI ASAGI KAYDIR VE YENI BOLUM VARSA TOPLA
# ----------------------------------------------------------

def scroll_and_collect(page, all_episodes, label=""):
    print(f"Kaydırma taraması: {label}")

    unchanged = 0
    previous_count = len(all_episodes)

    for step in range(1, 26):
        current = extract_episode_links(page)
        all_episodes.update(current)

        page.evaluate(
            """() => window.scrollTo(
                0,
                Math.max(
                    document.body.scrollHeight,
                    document.documentElement.scrollHeight
                )
            )"""
        )

        page.wait_for_timeout(1200)

        current = extract_episode_links(page)
        all_episodes.update(current)

        count = len(all_episodes)
        print(f"  Kaydırma {step}: toplam {count} bölüm")

        if count == previous_count:
            unchanged += 1
        else:
            unchanged = 0

        previous_count = count

        # Art arda 4 kaydırmada yeni bölüm gelmezse dur
        if unchanged >= 4:
            break

    # En üste dön
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(500)


# ----------------------------------------------------------
# SECIM ALANLARININ BUTUN SECENEKLERINI DENE
# ----------------------------------------------------------

def get_select_options(page, index):
    try:
        select = page.locator("select").nth(index)

        options = select.locator("option").evaluate_all(
            """els => els.map(o => ({
                value: o.value,
                text: (o.innerText || o.textContent || '').trim()
            }))"""
        )

        result = []

        for option in options:
            value = (option.get("value") or "").strip()
            text = (option.get("text") or "").strip()

            if value and value.lower() not in ("0", "all", "select"):
                result.append({
                    "value": value,
                    "text": text
                })

        return result

    except Exception:
        return []


def scan_all_periods(page, all_episodes):
    try:
        select_count = page.locator("select").count()
    except Exception:
        select_count = 0

    print(f"Bulunan seçim alanı: {select_count}")

    if select_count == 0:
        scroll_and_collect(page, all_episodes, "normal sayfa")
        return

    # İlk seçim alanındaki bütün seçenekleri al
    first_options = get_select_options(page, 0)

    print("İlk seçim alanı seçenek sayısı:", len(first_options))

    if not first_options:
        scroll_and_collect(page, all_episodes, "normal sayfa")
        return

    # İlk seçim alanındaki her dönemi ayrı ayrı aç
    for i, first in enumerate(first_options, 1):
        print(
            f"\nİLK SEÇİM [{i}/{len(first_options)}]: "
            f"{first['text']} - {first['value']}"
        )

        try:
            page.goto(PAGE, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1800)

            page.locator("select").nth(0).select_option(
                value=first["value"],
                timeout=10000
            )

            page.wait_for_timeout(1800)

            scroll_and_collect(
                page,
                all_episodes,
                f"ilk seçim: {first['text']}"
            )

            # İlk seçimden sonra ikinci alanın seçeneklerini al
            if page.locator("select").count() >= 2:
                second_options = get_select_options(page, 1)

                print(
                    "İkinci seçim alanı seçenek sayısı:",
                    len(second_options)
                )

                for j, second in enumerate(second_options, 1):
                    print(
                        f"  İKİNCİ SEÇİM [{j}/{len(second_options)}]: "
                        f"{second['text']}"
                    )

                    try:
                        page.locator("select").nth(1).select_option(
                            value=second["value"],
                            timeout=10000
                        )

                        page.wait_for_timeout(1500)

                        scroll_and_collect(
                            page,
                            all_episodes,
                            f"{first['text']} / {second['text']}"
                        )

                    except Exception as e:
                        print("İkinci seçim atlandı:", e)

        except Exception as e:
            print("İlk seçim atlandı:", e)

    # Son olarak ana sayfayı yeniden tara
    page.goto(PAGE, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(1500)
    scroll_and_collect(page, all_episodes, "son ana sayfa taraması")


# ----------------------------------------------------------
# BUTUN BOLUM NUMARALARINI BUL
# ----------------------------------------------------------

def get_episodes():
    print("Müge Anlı bölüm sayfası taranıyor...")
    print("Sayfa:", PAGE)

    all_episodes = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )

        page = browser.new_page(
            user_agent=USER_AGENT,
            locale="tr-TR",
            viewport={"width": 1365, "height": 900}
        )

        try:
            response = page.goto(
                PAGE,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if response:
                print("HTTP:", response.status)

            page.wait_for_timeout(2500)

            # İlk açılışta görünen bölümleri topla
            scroll_and_collect(
                page,
                all_episodes,
                "ilk sayfa"
            )

            # Seçim alanlarının bütün seçeneklerini dene
            scan_all_periods(page, all_episodes)

        finally:
            browser.close()

    episodes = sorted(
        all_episodes.items(),
        key=lambda item: item[0]
    )

    print("\n" + "=" * 50)
    print("TOPLAM TEKİL BÖLÜM:", len(episodes))
    print("=" * 50)

    if LIMIT > 0:
        episodes = episodes[-LIMIT:]

    return episodes


# ----------------------------------------------------------
# VIDEO ADRESINI DUZELT
# ----------------------------------------------------------

def fix_fake_url(url):
    if not url:
        return url

    url = html.unescape(url)
    url = url.replace("\\/", "/").replace("\\u0026", "&")

    if url.startswith("//"):
        url = "https:" + url

    return url


# ----------------------------------------------------------
# BOLUM SAYFASINDAN VIDEO ADRESINI BUL
# ----------------------------------------------------------

def extract_video_url(episode_url):
    try:
        response = session.get(
            episode_url,
            timeout=35
        )

        print("  Video sayfası HTTP:", response.status_code)

        if response.status_code != 200:
            return None

        source = response.text
        source = html.unescape(source)
        source = source.replace("\\/", "/")

        # Öncelik contentUrl alanında
        content_patterns = [
            r'"contentUrl"\s*:\s*"([^"]+)"',
            r"'contentUrl'\s*:\s*'([^']+)'",
            r'"file"\s*:\s*"([^"]+\.(?:mp4|m3u8)[^"]*)"',
        ]

        for pattern in content_patterns:
            match = re.search(pattern, source, re.I)

            if match:
                url = fix_fake_url(match.group(1))

                if url.startswith("http") and not any(
                    word in url.lower()
                    for word in ("fragman", "thumbnail", "poster")
                ):
                    return url

        # HTML içindeki doğrudan video adreslerini tara
        video_pattern = (
            r'https?:\\?/\\?/[^"\'\s<>]+?'
            r'\.(?:mp4|m3u8)(?:\?[^"\'\s<>]*)?'
        )

        matches = re.findall(video_pattern, source, re.I)

        for item in matches:
            url = fix_fake_url(item)

            if not any(
                word in url.lower()
                for word in ("fragman", "thumbnail", "poster")
            ):
                return url

        return None

    except Exception as e:
        print("  Video alma hatası:", e)
        return None


# ----------------------------------------------------------
# M3U DOSYASINI OLUSTUR
# ----------------------------------------------------------

def create_m3u(records):
    if not records:
        print("HİÇ VİDEO BULUNAMADI. Mevcut dosya korunuyor.")
        return False

    lines = ["#EXTM3U"]

    for number, video_url in records:
        title = f"MÜGE ANLI {number}. BÖLÜM"

        lines.append(
            f'#EXTINF:-1 group-title="{GROUP}",{title}'
        )
        lines.append(video_url)

    content = "\n".join(lines) + "\n"

    with open(OUTPUT, "w", encoding="utf-8") as file:
        file.write(content)

    print("\n" + "=" * 50)
    print("M3U OLUŞTURULDU:", OUTPUT)
    print("Bölüm sayısı:", len(records))
    print("Sadece MÜGE ANLI")
    print("=" * 50)

    return True


# ----------------------------------------------------------
# ANA ISLEM
# ----------------------------------------------------------

def main():
    print("=" * 50)
    print("MIRTI68 - SADECE MÜGE ANLI")
    print("=" * 50)

    episodes = get_episodes()

    if not episodes:
        print("Bölüm bulunamadı. Mevcut M3U dosyası korunuyor.")
        return

    print("İşlenecek bölüm:", len(episodes))

    records = []

    for index, (number, episode_url) in enumerate(episodes, 1):
        print(
            f"\n[{index}/{len(episodes)}] "
            f"MÜGE ANLI {number}. BÖLÜM"
        )

        video_url = extract_video_url(episode_url)

        if video_url:
            print("VIDEO BULUNDU:", video_url)
            records.append((number, video_url))
        else:
            print("VIDEO BULUNAMADI:", episode_url)

        time.sleep(0.4)

    create_m3u(records)


if __name__ == "__main__":
    main()
