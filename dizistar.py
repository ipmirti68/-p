import re, time, json
from urllib.parse import urljoin

DIZILER = [
    ("BASKALARININ HAYATI", "baskalarinin-hayati"),
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
]
CIKTI = "dizistar.m3u"
BASE = "https://www.startv.com.tr"

def bolum_listesi(page, slug):
    page.goto(f"{BASE}/dizi/{slug}/bolumler", timeout=60000)
    page.wait_for_timeout(2500)
    html = page.content()
    # /dizi/slug/bolumler/12-bolum  -> 12
    nums = sorted(set(int(x) for x in re.findall(rf"/dizi/{re.escape(slug)}/bolumler/(\d+)-bolum", html)), reverse=True)
    return nums

def logo_al(page, slug):
    html = page.content()
    # og:image öncelikli, banner / d(6).jpg gibi genel görselleri atla
    m = re.search(r'property="og:image" content="([^"]+)"', html)
    if m and "logo" not in m.group(1).lower():
        return m.group(1)
    imgs = re.findall(r'https://media\.startv\.com\.tr[^"\s]+\.(?:jpg|jpeg|png|webp)', html)
    for im in imgs:
        if any(x in im.lower() for x in ["banner", "logo", "icon"]):
            continue
        return im
    return imgs[0] if imgs else ""

def video_yakala(page, url):
    bulunan = []
    def yakala(resp):
        u = resp.url
        if (".m3u8" in u or ".mp4" in u) and "startv" not in u.lower() or (".m3u8" in u):
            # reklam / font değil, gerçek video
            if ".woff" not in u and "doubleclick" not in u and "googletag" not in u:
                bulunan.append(u)
    page.on("response", yakala)
    try:
        page.goto(url, timeout=60000)
        # player'ın API isteğini atması için bekle + play'e tıkla
        page.wait_for_timeout(6000)
        for sel in ["video", "button[class*='play']", "[class*='player']"]:
            try:
                page.click(sel, timeout=2000)
                page.wait_for_timeout(4000)
                break
            except Exception:
                pass
        page.wait_for_timeout(3000)
    except Exception:
        pass
    page.remove_listener("response", yakala)
    # en uzun / master olanı seç, reklamı ele
    aday = [u for u in dict.fromkeys(bulunan) if "ads" not in u and "preroll" not in u]
    if not aday:
        return ""
    aday.sort(key=lambda u: (".m3u8" in u, len(u)), reverse=True)
    return aday[0]

def main():
    from playwright.sync_api import sync_playwright
    out = ["#EXTM3U"]
    toplam = 0
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = br.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36")
        page = ctx.new_page()
        for ad, slug in DIZILER:
            print(f"[{ad}]", flush=True)
            try:
                nums = bolum_listesi(page, slug)
            except Exception as e:
                print(f"  liste alinamadi: {e}", flush=True)
                continue
            if not nums:
                print("  bolum bulunamadi", flush=True)
                continue
            logo = logo_al(page, slug)
            print(f"  Logo: {logo or 'YOK'} | Bolum: {len(nums)}", flush=True)
            yazilan = 0
            for n in sorted(nums):  # 1'den sona
                url = f"{BASE}/dizi/{slug}/bolumler/{n}-bolum"
                v = video_yakala(page, url)
                if not v:
                    print(f"  Bolum {n} video yok - ATLANDI", flush=True)
                    time.sleep(1.5)
                    continue
                grup = f"【entity-STAR TV¦canonical_name=STAR TV】 - {ad}"
                out.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{ad} {n}. BOLUM')
                out.append(v)
                yazilan += 1
                print(f"  Bolum {n} OK", flush=True)
                time.sleep(1)
            print(f"  -> {yazilan} bolum yazildi", flush=True)
            toplam += yazilan
        br.close()
    open(CIKTI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"✅ {CIKTI} olusturuldu! toplam {toplam} bolum")

if __name__ == "__main__":
    main()
