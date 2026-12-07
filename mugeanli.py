
import requests
import re
import time
from urllib.parse import urljoin, unquote

# ==================================================
# MIRTI68 - SADECE MÜGE ANLI
# ==================================================

BASE = "https://www.atv.com.tr"
SLUG = "muge-anli-ile-tatli-sert"
PAGE = f"{BASE}/{SLUG}/bolumler"
LOGO = "https://i.tmgrup.com.tr/atv/vod/muge-anli-ile-tatli-sert.jpg"

OUTPUT = "atv3.m3u"
LIMIT = 100

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
    "Referer": "https://www.atv.com.tr/",
    "Accept-Language": "tr-TR,tr;q=0.9"
}

S = requests.Session()
S.headers.update(HEADERS)


def get_episodes():

    episodes = {}

    try:
        print("Müge Anlı bölüm sayfası taranıyor...")

        r = S.get(PAGE, timeout=30)

        print("HTTP:", r.status_code)
        r.raise_for_status()

        html = unquote(r.text)
        html = html.replace("\\/", "/").replace("&amp;", "&")

        # Müge Anlı bölüm bağlantıları
        pattern = (
            r'''href\s*=\s*["']([^"']*'''
            + re.escape(SLUG)
            + r'''/(\d+)-bolum/izle[^"']*)["']'''
        )

        for href, number in re.findall(
            pattern, html, re.I
        ):
            number = int(number)
            episodes[number] = urljoin(BASE, href).split("?")[0]

        # HTML veya JSON içindeki diğer bağlantılar
        pattern2 = (
            r"(?:https?://www\.atv\.com\.tr)?/"
            + re.escape(SLUG)
            + r"/(\d+)-bolum/izle"
        )

        for number in re.findall(pattern2, html, re.I):

            number = int(number)

            episodes[number] = (
                f"{BASE}/{SLUG}/{number}-bolum/izle"
            )

        if not episodes:
            print("Bölüm bağlantısı bulunamadı.")
            print("HTML uzunluğu:", len(html))
            return []

        result = sorted(episodes.items())[-LIMIT:]

        print("Bulunan bölüm:", len(episodes))
        print("İşlenecek bölüm:", len(result))

        return [
            (url, number)
            for number, url in result
        ]

    except Exception as e:

        print("Bölüm listesi hatası:", e)
        return []


def fix_fake_url(url):

    if not url:
        return url

    url = url.replace("\\/", "/").replace("&amp;", "&")

    if "i.tmgrup.com.trvideo/" in url:

        filename = url.split("/")[-1]

        match = re.match(
            r"([a-zA-Z0-9-]+)_(\d+)_",
            filename
        )

        if match:

            name = match.group(1)
            number = int(match.group(2))

            return (
                f"https://atv-vod.ercdn.net/{name}/"
                f"{number:03d}/{name}_{number:03d}."
                f"smil/playlist.m3u8"
            )

    return url


def extract_video_url(episode_url):

    try:

        r = S.get(episode_url, timeout=30)
        r.raise_for_status()

        html = r.text.replace("\\/", "/")
        html = html.replace("&amp;", "&")

        # contentUrl
        matches = re.findall(
            r'"contentUrl"\s*:\s*"([^"]+)"',
            html,
            re.I
        )

        for url in matches:

            url = fix_fake_url(url)

            if (
                url.startswith("http")
                and re.search(
                    r"\.(mp4|m3u8|smil)(?:[?#]|$)",
                    url,
                    re.I
                )
                and "fragman" not in url.lower()
            ):
                return url

        # MP4 / M3U8 / SMIL
        patterns = [
            r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)',
            r'(https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*)',
            r'(https?://[^\s"\'<>]+\.smil[^\s"\'<>]*)',
        ]

        for pattern in patterns:

            matches = re.findall(
                pattern, html, re.I
            )

            for url in matches:

                if "fragman" in url.lower():
                    continue

                url = fix_fake_url(url)

                if url.startswith("http"):
                    return url

    except Exception as e:

        print("Video hatası:", e)

    return None


def create_m3u(data):

    lines = ["#EXTM3U"]

    for item in data:

        number = item["number"]
        url = item["link"]

        title = (
            f"MÜGE ANLI İLE TATLI SERT - "
            f"{number}. BÖLÜM"
        )

        lines.append(
            f'#EXTINF:-1 tvg-logo="{LOGO}" '
            f'group-title="MÜGE ANLI",{title}'
        )

        lines.append(url)

    if len(lines) <= 1:

        print("Geçerli yayın yok.")
        print("Mevcut dosyaya dokunulmadı.")
        return

    with open(OUTPUT, "w", encoding="utf-8") as f:

        f.write("\n".join(lines) + "\n")

    print("=" * 50)
    print("M3U OLUŞTURULDU:", OUTPUT)
    print("Bölüm sayısı:", len(data))
    print("Sadece MÜGE ANLI")
    print("=" * 50)


def main():

    print("=" * 50)
    print("MIRTI68 - SADECE MÜGE ANLI")
    print("=" * 50)

    episodes = get_episodes()

    if not episodes:

        print("Bölüm bulunamadı.")
        print("Mevcut liste korunuyor.")
        return

    collected = []

    for index, (url, number) in enumerate(
        episodes, 1
    ):

        print(
            f"\n[{index}/{len(episodes)}] "
            f"MÜGE ANLI {number}. BÖLÜM"
        )

        video = extract_video_url(url)

        if video:

            collected.append({
                "number": number,
                "link": video
            })

            print("VIDEO BULUNDU:", video)

        else:

            print("Video bulunamadı.")

        time.sleep(0.2)

    if not collected:

        print("Hiç video bulunamadı.")
        print("Mevcut liste korunuyor.")
        return

    create_m3u(collected)


if __name__ == "__main__":
    main()
