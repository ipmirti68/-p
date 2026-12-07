import requests
import re
import time

# ==================================================
# MIRTI68 - SADECE MUGE ANLI
# ==================================================

BASE_URL = "https://www.atv.com.tr"
SERIES_NAME = "Müge Anlı ile Tatlı Sert"
SERIES_SLUG = "muge-anli-ile-tatli-sert"
SERIES_URL = f"{BASE_URL}/{SERIES_SLUG}"
SERIES_LOGO = "https://i.tmgrup.com.tr/atv/vod/muge-anli-ile-tatli-sert.jpg"

OUTPUT_FILE = "atv3.m3u"
EPISODE_LIMIT = 30

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/121.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.atv.com.tr/"
}


def get_episodes():
    """Müge Anlı'nın bölüm sayfasından bölüm adreslerini al."""
    episodes = []
    url = f"{SERIES_URL}/bolumler"

    try:
        print("Müge Anlı bölüm sayfası taranıyor...")
        response = requests.get(url, headers=HEADERS, timeout=20)
        response.raise_for_status()

        pattern = r'<option[^>]*value="/([^/]+)/(\d+)-bolum/izle"[^>]*>'
        matches = re.findall(pattern, response.text)

        for slug, episode_number in matches:
            if slug == SERIES_SLUG:
                episode_url = (
                    f"{BASE_URL}/{slug}/{episode_number}-bolum/izle"
                )
                episodes.append((episode_url, int(episode_number)))

        # Aynı bölüm birden fazla kez geldiyse tekilleştir.
        unique = {}
        for episode_url, number in episodes:
            unique[number] = episode_url

        episodes = sorted(unique.items(), key=lambda item: item[0])

        if not episodes:
            print("Bölüm listesi sayfada bulunamadı.")
            print("Sayfa yapısı değişmiş olabilir.")
            return []

        # Yalnızca son 30 bölüm.
        episodes = episodes[-EPISODE_LIMIT:]

        print(f"Toplam {len(episodes)} bölüm işlenecek.")
        return [
            (episode_url, number)
            for number, episode_url in episodes
        ]

    except Exception as error:
        print(f"Bölüm listesi alınamadı: {error}")
        return []


def fix_fake_url(video_url):
    """ATV sahte video adreslerini mümkünse gerçek VOD adresine çevir."""
    if not video_url:
        return video_url

    if "i.tmgrup.com.trvideo/" in video_url:
        try:
            filename = video_url.split("/")[-1]
            match = re.match(r"([a-zA-Z0-9-]+)_(\d+)_", filename)

            if match:
                series_id = match.group(1)
                episode_number = int(match.group(2))

                real_url = (
                    f"https://atv-vod.ercdn.net/{series_id}/"
                    f"{episode_number:03d}/"
                    f"{series_id}_{episode_number:03d}."
                    f"smil/playlist.m3u8"
                )

                print(f"      Sahte URL dönüştürüldü: {real_url}")
                return real_url

        except Exception as error:
            print(f"      URL düzeltme hatası: {error}")

    fake_patterns = [
        (
            r"i\.tmgrup\.com\.trvideo/([^/]+)_(\d+)_",
            lambda match: (
                f"https://atv-vod.ercdn.net/{match.group(1)}/"
                f"{int(match.group(2)):03d}/"
                f"{match.group(1)}_{int(match.group(2)):03d}."
                f"smil/playlist.m3u8"
            )
        ),
        (
            r"//i\.tmgrup\.com\.tr/([^/]+)/(\d+)/",
            lambda match: (
                f"https://atv-vod.ercdn.net/{match.group(1)}/"
                f"{int(match.group(2)):03d}/"
                f"{match.group(1)}_{int(match.group(2)):03d}."
                f"smil/playlist.m3u8"
            )
        )
    ]

    for pattern, replacement in fake_patterns:
        match = re.search(pattern, video_url)
        if match:
            try:
                return replacement(match)
            except Exception:
                pass

    return video_url


def extract_video_url(episode_url):
    """Bölüm sayfasından MP4 veya M3U8 video adresini çıkar."""
    try:
        response = requests.get(
            episode_url,
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()
        page = response.text

        # Önce schema contentUrl alanlarını kontrol et.
        content_matches = re.findall(
            r'"contentUrl"\s*:\s*"([^"]+)"',
            page
        )

        for video_url in content_matches:
            video_url = video_url.replace("\\/", "/")
            video_url = fix_fake_url(video_url)

            if (
                video_url.startswith("http")
                and any(ext in video_url.lower()
                        for ext in [".mp4", ".m3u8", ".smil"])
            ):
                if "fragman" not in video_url.lower():
                    return video_url

        # Sayfa içindeki olası video adresleri.
        patterns = [
            r'(https?://[^\s"\']+\.mp4[^\s"\']*)',
            r'(https?://[^\s"\']+\.m3u8[^\s"\']*)',
            r'src="(https?://[^"]+\.(?:mp4|m3u8)[^"]*)"',
            r'video-src="([^"]+)"'
        ]

        for pattern in patterns:
            matches = re.findall(pattern, page, re.IGNORECASE)

            for video_url in matches:
                if "fragman" in video_url.lower():
                    continue

                video_url = fix_fake_url(video_url)

                if video_url.startswith("http"):
                    return video_url

        # ATV VOD adreslerini ayrıca ara.
        ercdn_pattern = (
            r'(https?://atv-vod\.ercdn\.net/'
            r'[^\s"\']+\.(?:mp4|m3u8|smil)[^\s"\']*)'
        )

        ercdn_matches = re.findall(
            ercdn_pattern,
            page,
            re.IGNORECASE
        )

        for video_url in ercdn_matches:
            if "fragman" not in video_url.lower():
                return fix_fake_url(video_url)

    except Exception as error:
        print(f"      Video adresi alınamadı: {error}")

    return None


def create_m3u_file(episodes):
    """Yalnızca Müge Anlı bölümlerinden M3U oluştur."""
    lines = ["#EXTM3U"]

    for episode in episodes:
        episode_number = episode["number"]
        video_url = episode["link"]

        if not video_url:
            continue

        title = f"MÜGE ANLI İLE TATLI SERT - {episode_number}. BÖLÜM"

        lines.append(
            f'#EXTINF:-1 tvg-logo="{SERIES_LOGO}" '
            f'group-title="MÜGE ANLI",{title}'
        )
        lines.append(video_url)

    if len(lines) == 1:
        print("M3U oluşturulmadı: Geçerli video bağlantısı bulunamadı.")
        return False

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")

    print()
    print("=" * 50)
    print(f"BAŞARILI: {OUTPUT_FILE} oluşturuldu.")
    print(f"Eklenen Müge Anlı bölümü: {len(episodes)}")
    print("Başka dizi veya program eklenmedi.")
    print("=" * 50)

    return True


def main():
    print("=" * 50)
    print("MIRTI68 - SADECE MÜGE ANLI GÜNCELLEYİCİ")
    print("=" * 50)

    episode_list = get_episodes()

    if not episode_list:
        print("Bölüm bulunamadı. Mevcut listeye dokunulmadı.")
        return

    collected = []

    for index, (episode_url, episode_number) in enumerate(
        episode_list, 1
    ):
        print(
            f"\n[{index}/{len(episode_list)}] "
            f"Müge Anlı - {episode_number}. Bölüm"
        )

        video_url = extract_video_url(episode_url)

        if video_url:
            collected.append({
                "number": episode_number,
                "link": video_url
            })

            url_type = (
                "M3U8" if ".m3u8" in video_url.lower()
                else "MP4" if ".mp4" in video_url.lower()
                else "VOD"
            )

            print(f"      OK - {url_type}")
        else:
            print("      Video bağlantısı bulunamadı.")

        time.sleep(0.2)

    if not collected:
        print("\nHiç video bağlantısı alınamadı.")
        print("Mevcut M3U dosyasına dokunulmadı.")
        return

    create_m3u_file(collected)


if __name__ == "__main__":
    main()
