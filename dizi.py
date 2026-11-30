import re, requests, html
from urllib.parse import quote

DDIZI = "https://www.ddizi.im"

def ddizi_son_bolum(dizi_adi):
    # ddizi'de ara: /diziler/.../dizi-adi-X-son-bolum-izle
    try:
        q = quote(dizi_adi.lower().replace(" ", "-"))
        # Site araması yerine direkt Google benzeri liste sayfasını dene
        r = requests.get(f"{DDIZI}/diziler", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        # Sayfadaki dizi linklerinden eşleşeni bul
        norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("ş","s").replace("ı","i").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c"))
        target = norm(dizi_adi)
        for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]+)</a>', r.text):
            href, title = m.group(1), m.group(2).strip()
            if "son-bolum" in href and target in norm(title):
                return DDIZI + href
    except Exception as e:
        print(f"  ddizi arama hata: {e}")
    return None
