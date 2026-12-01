import json
import os
import re
import sys
import urllib.request
import urllib.parse

YAML_DOSYA = "ytube.yml"
HEDEF = "mirti68.m3u"
WORKER_BASE = "https://muddy-breeze-3132.ipmirti68.workers.dev/?ID="

def yml_oku(dosya):
    kaynaklar = []
    cur = None
    with open(dosya, "r", encoding="utf-8", errors="ignore") as f:
        for ham in f:
            satir = ham.strip()
            if not satir or satir.startswith("#"):
                continue
            if satir.startswith("kaynaklar:"):
                continue
            if satir.startswith("- ad:"):
                if cur:
                    kaynaklar.append(cur)
                cur = {"ad": "", "grup": "", "logo": "", "kanal_id": "", "yedek_id": ""}
                cur["ad"] = temizle(satir[len("- ad:"):])
                continue
            if cur is None:
                continue
            if satir.startswith("grup:"):
                cur["grup"] = temizle(satir[len("grup:"):])
            elif satir.startswith("logo:"):
                cur["logo"] = temizle(satir[len("logo:"):])
            elif satir.startswith("kanal_id:"):
                cur["kanal_id"] = temizle(satir[len("kanal_id:"):])
            elif satir.startswith("yedek_id:"):
                cur["yedek_id"] = temizle(satir[len("yedek_id:"):])
    if cur:
        kaynaklar.append(cur)
    return kaynaklar

def temizle(v):
    v = v.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        v = v[1:-1]
    return v.strip()

def oembed_al(video_id):
    try:
        url = "https://www.youtube.com/oembed?url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}") + "&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"  oEmbed hata: {e}")
        return {}

def handle_den_kanal_id_bul(author_url):
    if not author_url:
        return ""
    try:
        req = urllib.request.Request(author_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read().decode("utf-8", errors="ignore")
            m = re.search(r'"channelId":"(UC[\w-]{22})"', html)
            if m:
                return m.group(1)
            m = re.search(r'/channel/(UC[\w-]{22})', html)
            if m:
                return m.group(1)
    except Exception as e:
        print(f"  kanal ID bulunamadi: {e}")
    return ""

def rss_son_video_id(kanal_id):
    try:
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={kanal_id}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            xml = r.read().decode("utf-8")
            m = re.search(r"<yt:videoId>([^<]+)</yt:videoId>", xml)
            if m:
                return m.group(1).strip()
    except Exception as e:
        print(f"  RSS hata {kanal_id}: {e}")
    return ""

def guncel_id_bul(kaynak):
    kanal_id = (kaynak.get("kanal_id") or "").strip()
    yedek_id = (kaynak.get("yedek_id") or "").strip()
    ad = kaynak.get("ad", "")

    if not (kaynak.get("logo") or "").strip() and yedek_id:
        print(f"{ad} -> logo icin oEmbed bakiliyor...")
        oe = oembed_al(yedek_id)
        if oe.get("thumbnail_url"):
            kaynak["oto_logo"] = oe["thumbnail_url"]
            kaynak["logo"] = oe["thumbnail_url"]
            print(f"{ad} -> logo bulundu: {oe.get('author_name','')}")
        if (not kanal_id or "xxx" in kanal_id.lower()) and oe.get("author_url"):
            cid = handle_den_kanal_id_bul(oe["author_url"])
            if cid:
                kanal_id = cid
                kaynak["kanal_id"] = cid
                print(f"{ad} -> kanal bulundu: {cid}")

    if kanal_id and kanal_id.startswith("UC") and "xxx" not in kanal_id.lower():
        vid = rss_son_video_id(kanal_id)
        if vid:
            print(f"{ad} -> RSS son video bulundu: {vid}")
            if vid != yedek_id:
                kaynak["yedek_id"] = vid
            return vid

    print(f"{ad} -> yeni ID bulunamadi, yedek kullaniliyor: {yedek_id}")
    return yedek_id

def m3u_satiri(kaynak, video_id):
    ad = kaynak.get("ad", "").strip()
    grup = kaynak.get("grup", "").strip()
    logo = (kaynak.get("logo") or "").strip()
    if not logo and kaynak.get("oto_logo"):
        logo = kaynak.get("oto_logo")
    url = f"{WORKER_BASE}{video_id}"
    return (f'#EXTINF:-1 tvg-id="" tvg-logo="{logo}" group-title="{grup}",{ad}', url)

def yml_yeniden_yaz(kaynaklar):
    try:
        with open(YAML_DOSYA, "w", encoding="utf-8") as f:
            f.write("kaynaklar:\n")
            for k in kaynaklar:
                f.write(f'  - ad: "{k.get("ad","")}"\n')
                f.write(f'    grup: "{k.get("grup","")}"\n')
                f.write(f'    logo: "{k.get("logo","")}"\n')
                f.write(f'    kanal_id: "{k.get("kanal_id","")}"\n')
                f.write(f'    yedek_id: "{k.get("yedek_id","")}"\n')
                f.write("\n")
        print("ytube.yml guncellendi")
    except Exception as e:
        print(f"yml yazma hata: {e}")

def mirtiye_gom(yeni_liste):
    # yeni_liste: list of (ad, grup, extinf, url)
    if not os.path.exists(HEDEF):
        print(f"{HEDEF} yok, olusturuluyor")
        with open(HEDEF, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for ad, grup, extinf, url in yeni_liste:
                f.write(extinf + "\n" + url + "\n")
        return

    with open(HEDEF, "r", encoding="utf-8", errors="ignore") as f:
        satirlar = f.read().splitlines()

    # 1. Baslik (EPG) aynen koru: ilk #EXTINF'e kadar olan kisim
    baslik_idx = 0
    for i, s in enumerate(satirlar):
        if s.startswith("#EXTINF"):
            baslik_idx = i
            break
    else:
        baslik_idx = len(satirlar)
    baslik = satirlar[:baslik_idx]
    govde = satirlar[baslik_idx:]

    # 2. Mevcut kanallari yerinde guncelle
    # govde'yi EXTINF + URL ciftleri olarak tara
    yeni_govde = []
    i = 0
    guncellenen = set()
    while i < len(govde):
        satir = govde[i]
        if satir.startswith("#EXTINF"):
            # bu satir bizim kanallarimizdan mi?
            eslesen = None
            for ad, grup, extinf, url in yeni_liste:
                if f'group-title="{grup}"' in satir and satir.rstrip().endswith(f",{ad}"):
                    eslesen = (ad, grup, extinf, url)
                    break
            if eslesen:
                ad, grup, extinf, url = eslesen
                yeni_govde.append(extinf)
                # eski URL'yi atla, yenisini yaz
                if i + 1 < len(govde) and govde[i+1].strip().startswith("http"):
                    i += 1
                yeni_govde.append(url)
                guncellenen.add(ad)
                i += 1
                continue
            # degilse aynen birak
            yeni_govde.append(satir)
            if i + 1 < len(govde) and govde[i+1].strip().startswith("http"):
                yeni_govde.append(govde[i+1])
                i += 1
            i += 1
            continue
        # EXTINF disi satir (bosluk vs) aynen koru
        yeni_govde.append(satir)
        i += 1

    # 3. Olmayanlari grubunun icine ekle, grup yoksa grup olarak kur
    kalanlar = [(ad, grup, extinf, url) for ad, grup, extinf, url in yeni_liste if ad not in guncellenen]
    # ayni ad zaten govdede varsa tekrar ekleme
    kalanlar = [x for x in kalanlar if not any(x[0] == y[0] for y in []) and not any(f",{x[0]}" in s for s in yeni_govde)]

    for ad, grup, extinf, url in kalanlar:
        # grup govdede var mi?
        grup_idx = -1
        grup_son_idx = -1
        for idx, s in enumerate(yeni_govde):
            if s.startswith("#EXTINF") and f'group-title="{grup}"' in s:
                grup_idx = idx
                grup_son_idx = idx
        if grup_idx != -1:
            # grubun son EXTINF+URL ciftinden sonra ekle
            # grubun sonunu bul: grup_idx'den sonra farkli grup baslayana kadar tara
            ekle_idx = grup_son_idx
            j = grup_son_idx
            while j < len(yeni_govde):
                if yeni_govde[j].startswith("#EXTINF"):
                    if f'group-title="{grup}"' in yeni_govde[j]:
                        ekle_idx = j
                        # URL satiri da varsa onu da atla
                        if j + 1 < len(yeni_govde) and yeni_govde[j+1].strip().startswith("http"):
                            ekle_idx = j + 1
                    else:
                        break
                j += 1
            yeni_govde.insert(ekle_idx + 1, extinf)
            yeni_govde.insert(ekle_idx + 2, url)
            print(f"{ad} -> mevcut grup icine eklendi: {grup}")
        else:
            # grup yok, sari kutu (ULUSAL) sonrasina grup olarak kur, yoksa en alta
            sari_idx = -1
            sari_son = -1
            for idx, s in enumerate(yeni_govde):
                if s.startswith("#EXTINF") and "🟨◆" in s:
                    sari_idx = idx
                    sari_son = idx
            if sari_idx != -1:
                ekle_idx = sari_son
                j = sari_son
                while j < len(yeni_govde):
                    if yeni_govde[j].startswith("#EXTINF") and "🟨◆" in yeni_govde[j]:
                        ekle_idx = j
                        if j + 1 < len(yeni_govde) and yeni_govde[j+1].strip().startswith("http"):
                            ekle_idx = j + 1
                    elif yeni_govde[j].startswith("#EXTINF"):
                        break
                    j += 1
                yeni_govde.insert(ekle_idx + 1, extinf)
                yeni_govde.insert(ekle_idx + 2, url)
                print(f"{ad} -> yeni grup sari kutu altina kuruldu: {grup}")
            else:
                yeni_govde.append(extinf)
                yeni_govde.append(url)
                print(f"{ad} -> grup yok, en alta kuruldu: {grup}")

    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(baslik).strip() + "\n")
        f.write("\n".join(yeni_govde).strip() + "\n")
    print(f"{HEDEF} guncellendi, baslik/EPG korundu")

def main():
    if not os.path.exists(YAML_DOSYA):
        print(f"{YAML_DOSYA} bulunamadi")
        sys.exit(1)

    kaynaklar = yml_oku(YAML_DOSYA)
    print(f"Okunan kaynak: {len(kaynaklar)}")

    yeni_liste = []
    for k in kaynaklar:
        vid = guncel_id_bul(k)
        if not vid:
            continue
        extinf, url = m3u_satiri(k, vid)
        yeni_liste.append((k.get("ad","").strip(), k.get("grup","").strip(), extinf, url))

    mirtiye_gom(yeni_liste)
    yml_yeniden_yaz(kaynaklar)
    print("TAMAM: mirti68.m3u icine gomuldu")

if __name__ == "__main__":
    main()
