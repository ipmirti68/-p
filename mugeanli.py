
# ==========================================================
# MIRTI68 - SADECE MÜGE ANLI
# ATV SON 50 BOLUM - HIZLI SEZON TARAMA
# PLAYWRIGHT + VIDEO URL
# CIKTI: atv3.m3u
# ==========================================================

import re
import time
import html
import requests

from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

# ==========================================================
# AYARLAR
# ==========================================================

BASE = "https://www.atv.com.tr"
SLUG = "muge-anli-ile-tatli-sert"
PAGE = f"{BASE}/{SLUG}/bolumler"

OUTPUT = "atv3.m3u"
GROUP = "🟪◆ HANIM PROGRAMLARI"

LIMIT = 50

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

session = requests.Session()
session.headers.update(HEADERS)


# ==========================================================
# BOLUM LINKLERINI TOPLA
# ==========================================================

def extract_episode_links(page):

    found = {}

    try:
        links = page.locator("a[href]").evaluate_all("""
            els => els.map(a => ({
                href: a.href,
                text: (a.innerText || a.textContent || '').trim()
            }))
        """)

        for item in links:

            href = item.get("href", "")

            match = re.search(
                rf"/{re.escape(SLUG)}/(\d+)-bolum/izle",
                href,
                re.I
            )

            if match:

                number = int(match.group(1))

                found[number] = urljoin(
                    BASE,
                    href.split("?")[0]
                )

    except Exception as e:
        print("DOM okuma uyarısı:", e)

    # Ham HTML kontrolü
    try:

        source = page.content()

        patterns = [
            rf"""["']([^"']*{re.escape(SLUG)}/(\d+)-bolum/izle[^"']*)["']""",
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

                        href = (
                            f"/{SLUG}/{number}-bolum/izle"
                        )

                    found[number] = urljoin(
                        BASE,
                        html.unescape(href)
                    )

                except Exception:
                    pass

    except Exception as e:
        print("HTML tarama uyarısı:", e)

    return found


# ==========================================================
# SAYFAYI KAYDIR
# ==========================================================

def scroll_and_collect(page, all_episodes, label=""):

    print("Kaydırma:", label)

    unchanged = 0

    for step in range(1, 16):

        current = extract_episode_links(page)
        all_episodes.update(current)

        if len(all_episodes) >= LIMIT:
            print("50 bölüm bulundu. Kaydırma durdu.")
            return

        before = len(all_episodes)

        page.evaluate("""
            () => window.scrollTo(
                0,
                document.documentElement.scrollHeight
            )
        """)

        page.wait_for_timeout(1000)

        current = extract_episode_links(page)
        all_episodes.update(current)

        after = len(all_episodes)

        print(
            f"Kaydırma {step}: {after} bölüm"
        )

        if after >= LIMIT:
            print("50 bölüm bulundu.")
            return

        if after == before:
            unchanged += 1
        else:
            unchanged = 0

        if unchanged >= 3:
            break


# ==========================================================
# SEZON SEÇENEKLERİNİ AL
# ==========================================================

def get_select_options(page):

    try:

        options = page.locator(
            "#season-combobox option"
        ).evaluate_all("""
            els => els.map(o => ({
                value: o.value,
                text: (o.innerText || o.textContent || '').trim(),
                disabled: o.disabled
            }))
        """)

        result = []

        for option in options:

            value = (option.get("value") or "").strip()
            text = (option.get("text") or "").strip()

            if not value:
                continue

            if option.get("disabled"):
                continue

            if value.lower() in (
                "0",
                "all",
                "sezon"
            ):
                continue

            result.append({
                "value": value,
                "text": text
            })

        return result

    except Exception as e:

        print("Sezon seçenek hatası:", e)
        return []


# ==========================================================
# SEZONLARI TARA
# ==========================================================

def scan_all_periods(page, all_episodes):

    print("\nSezonlar taranıyor...")

    first_options = get_select_options(page)

    print(
        "Bulunan sezon sayısı:",
        len(first_options)
    )

    for i, first in enumerate(first_options, 1):

        if len(all_episodes) >= LIMIT:
            print("50 bölüm tamamlandı.")
            break

        print(
            f"\nSEZON [{i}/{len(first_options)}]: "
            f"{first['text']}"
        )

        try:

            page.goto(
                PAGE,
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(1200)

            select = page.locator(
                "#season-combobox"
            )

            select.select_option(
                value=first["value"],
                timeout=10000,
                force=True
            )

            page.wait_for_timeout(1800)

            current = extract_episode_links(page)

            all_episodes.update(current)

            print(
                "Bu sezonda bulunan:",
                len(current)
            )

            print(
                "Toplam tekil bölüm:",
                len(all_episodes)
            )

            if len(all_episodes) >= LIMIT:
                break

            if len(current) == 0:

                scroll_and_collect(
                    page,
                    all_episodes,
                    first["text"]
                )

        except Exception as e:

            print(
                "Sezon tarama hatası:",
                e
            )


# ==========================================================
# SON 50 BOLUMU BUL
# ==========================================================

def get_episodes():

    print("=" * 50)
    print("MÜGE ANLI BÖLÜM TARAMASI")
    print("=" * 50)

    all_episodes = {}

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        page = browser.new_page(
            user_agent=USER_AGENT,
            locale="tr-TR",
            viewport={
                "width": 1365,
                "height": 900
            }
        )

        try:

            response = page.goto(
                PAGE,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if response:
                print("HTTP:", response.status)

            page.wait_for_timeout(2000)

            # İlk sayfa
            current = extract_episode_links(page)
            all_episodes.update(current)

            print(
                "İlk sayfada bulunan:",
                len(all_episodes)
            )

            # Sezon taraması
            if len(all_episodes) < LIMIT:

                scan_all_periods(
                    page,
                    all_episodes
                )

        finally:

            browser.close()

    # Bölüm numarasına göre büyükten küçüğe sırala
    episodes = sorted(
        all_episodes.items(),
        key=lambda item: item[0],
        reverse=True
    )

    print("\nToplam bulunan:", len(episodes))

    # En yeni 50 bölüm
    episodes = episodes[:LIMIT]

    print(
        "İşlenecek son bölüm sayısı:",
        len(episodes)
    )

    if episodes:

        print(
            "En yeni bölüm:",
            episodes[0][0]
        )

        print(
            "En eski bölüm:",
            episodes[-1][0]
        )

    return episodes


# ==========================================================
# VIDEO URL DUZELT
# ==========================================================

def fix_fake_url(url):

    if not url:
        return url

    url = html.unescape(url)

    url = url.replace("\\/", "/")
    url = url.replace("\\u0026", "&")

    if url.startswith("//"):
        url = "https:" + url

    return url


# ==========================================================
# VIDEO ADRESINI BUL
# ==========================================================

def extract_video_url(episode_url):

    try:

        response = session.get(
            episode_url,
            timeout=35
        )

        print(
            "  Video sayfası HTTP:",
            response.status_code
        )

        if response.status_code != 200:
            return None

        source = html.unescape(response.text)
        source = source.replace("\\/", "/")

        patterns = [
            r'"contentUrl"\s*:\s*"([^"]+)"',
            r"'contentUrl'\s*:\s*'([^']+)'",
            r'"file"\s*:\s*"([^"]+\.(?:mp4|m3u8)[^"]*)"'
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                source,
                re.I
            )

            if match:

                url = fix_fake_url(
                    match.group(1)
                )

                if (
                    url.startswith("http")
                    and not any(
                        word in url.lower()
                        for word in (
                            "fragman",
                            "thumbnail",
                            "poster"
                        )
                    )
                ):
                    return url

        video_pattern = (
            r'https?:\\?/\\?/[^"\'\s<>]+?'
            r'\.(?:mp4|m3u8)(?:\?[^"\'\s<>]*)?'
        )

        matches = re.findall(
            video_pattern,
            source,
            re.I
        )

        for item in matches:

            url = fix_fake_url(item)

            if not any(
                word in url.lower()
                for word in (
                    "fragman",
                    "thumbnail",
                    "poster"
                )
            ):
                return url

        return None

    except Exception as e:

        print("  Video alma hatası:", e)
        return None


# ==========================================================
# M3U OLUSTUR
# ==========================================================

def create_m3u(records):

    if not records:

        print(
            "Video bulunamadı. Mevcut dosya korunuyor."
        )

        return False

    lines = ["#EXTM3U"]

    for number, video_url in records:

        title = (
            f"MÜGE ANLI {number}. BÖLÜM"
        )

        lines.append(
            f'#EXTINF:-1 group-title="{GROUP}",{title}'
        )

        lines.append(video_url)

    content = "\n".join(lines) + "\n"

    with open(
        OUTPUT,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(content)

    print("\n" + "=" * 50)
    print("M3U OLUŞTURULDU:", OUTPUT)
    print("Bölüm sayısı:", len(records))
    print("Sadece MÜGE ANLI")
    print("=" * 50)

    return True


# ==========================================================
# ANA ISLEM
# ==========================================================

def main():

    print("=" * 50)
    print("MIRTI68 - SADECE MÜGE ANLI")
    print("SON 50 BÖLÜM")
    print("=" * 50)

    episodes = get_episodes()

    if not episodes:

        print("Bölüm bulunamadı.")
        return

    records = []

    for index, (number, episode_url) in enumerate(
        episodes,
        1
    ):

        print(
            f"\n[{index}/{len(episodes)}] "
            f"MÜGE ANLI {number}. BÖLÜM"
        )

        video_url = extract_video_url(
            episode_url
        )

        if video_url:

            print(
                "VIDEO BULUNDU:",
                video_url
            )

            records.append(
                (number, video_url)
            )

        else:

            print(
                "VIDEO BULUNAMADI:",
                episode_url
            )

        time.sleep(0.3)

    create_m3u(records)


if __name__ == "__main__":
    main()
