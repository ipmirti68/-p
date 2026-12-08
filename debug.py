import requests, re, html

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BASE = "https://www.kanald.com.tr"
slug = "uzak-sehir"

for url in [
    f"{BASE}/{slug}",
    f"{BASE}/{slug}/bolumler",
    f"{BASE}/diziler/{slug}",
    f"{BASE}/dizi/{slug}",
    f"{BASE}/diziler/{slug}/bolumler",
]:
    print(f"\n=== {url} ===")
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=15)
        print(f"status: {r.status_code} - uzunluk: {len(r.text)}")
        text = html.unescape(r.text)
        # sayfada bolum gecen tum linkler
        links = sorted(set(re.findall(r'href="([^"]*bolum[^"]*)"', text, re.I)))
        print(f"bolum linki: {len(links)} adet")
        for l in links[:20]:
            print(" ", l)
        # api / json var mi
        apis = sorted(set(re.findall(r'https?://[^"\s]*api[^"\s]*', text, re.I)))
        print(f"api linki: {len(apis)} adet")
        for a in apis[:10]:
            print(" ", a)
        # __NEXT_DATA__ var mi
        print("NEXT_DATA var mi:", "__NEXT_DATA__" in text)
        print("video / m3u8 / mp4 geciyor mu:", "m3u8" in text.lower(), "mp4" in text.lower())
        # ilk 1000 karakter
        print(text[:1000].replace("\n", " ")[:1000])
    except Exception as e:
        print(f"Hata: {e}")
