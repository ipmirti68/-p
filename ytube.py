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
    # Sadece logo + video yasiyor mu diye bak, kanal ID bulmak icin kullanma
    try:
        url = "https://www.youtube.com/oembed?url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}") + "&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"  oEmbed hata: {e}")
        return {}

def guncel_id_bul(kaynak):
    yedek_id = (kaynak.get("yedek_id") or "").strip()
    ad = kaynak.get("ad", "")
    # 7/24 icin RSS YOK, yedek ID korunur
    # Sadece logo bos ise oEmbed'den kapak al
    if not (kaynak.get("logo") or "").strip() and yedek_id:
        oe = oembed_al(yedek_id)
        if oe.get("thumbnail_url"):
            kaynak["logo"] = oe["thumbnail_url"]
            print(f"{ad} -> logo bulundu: {oe.get('author_name','')}")
        else:
            print(f"{ad} -> logo bulunamadi, yedek korunuyor")
    print(f"{ad} -> yedek ID korunuyor: {yedek_id}")
    return yedek_id

def m3u_satiri(kaynak, video_id):
    ad = kaynak.get("ad", "").strip()
    grup = kaynak.get("grup", "").strip()
    logo = (kaynak.get("logo") or "").strip()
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
    if not os.path.exists(HEDEF):
        with open(HEDEF, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for ad, grup, extinf, url in yeni_liste:
                f.write(extinf + "\n" + url + "\n")
        return

    with open(HEDEF, "r", encoding="utf-8", errors="ignore") as f:
        satirlar = f.read().splitlines()

    baslik_idx = 0
    for i, s in enumerate(satirlar):
        if s.startswith("#EXTINF"):
            baslik_idx = i
            break
    else:
        baslik_idx = len(satirlar)
    baslik = satirlar[:baslik_idx]
    govde = satirlar[baslik_idx:]

    # ADINDAN bul, grup bakma - eski grupta kalsa bile yeni gruba tasi
    yeni_govde = []
    i = 0
    guncellenen = set()
    while i < len(govde):
        satir = govde[i]
        if satir.startswith("#EXTINF"):
            eslesen = None
            for ad, grup, extinf, url in yeni_liste:
                if satir.rstrip().endswith(f",{ad}"):
                    eslesen = (ad, grup, extinf, url)
                    break
            if eslesen:
                ad, grup, extinf, url = eslesen
                yeni_govde.append(extinf)
                if i + 1 < len(govde) and govde[i+1].strip().startswith("http"):
                    i += 1
                yeni_govde.append(url)
                guncellenen.add(ad)
                i += 1
                continue
            yeni_govde.append(satir)
            if i + 1 < len(govde) and govde[i+1].strip().startswith("http"):
                yeni_govde.append(govde[i+1])
                i += 1
            i += 1
            continue
        yeni_govde.append(satir)
        i += 1

    kalanlar = [(ad, grup, extinf, url) for ad, grup, extinf, url in yeni_liste if ad not in guncellenen]

    for ad, grup, extinf, url in kalanlar:
        grup_idx = -1
        for idx, s in enumerate(yeni_govde):
            if s.startswith("#EXTINF") and f'group-title="{grup}"' in s:
                grup_idx = idx
                break
        if grup_idx != -1:
            ekle_idx = grup_idx
            j = grup_idx
            while j < len(yeni_govde):
                if yeni_govde[j].startswith("#EXTINF"):
                    if f'group-title="{grup}"' in yeni_govde[j]:
                        ekle_idx = j
                        if j + 1 < len(yeni_govde) and yeni_govde[j+1].strip().startswith("http"):
                            ekle_idx = j + 1
                    else:
                        break
                j += 1
            yeni_govde.insert(ekle_idx + 1, extinf)
            yeni_govde.insert(ekle_idx + 2, url)
            print(f"{ad} -> mevcut grup icine eklendi: {grup}")
        else:
            # grup yok, sari kutu sonrasina kur
            sari_son = -1
            for idx, s in enumerate(yeni_govde):
                if s.startswith("#EXTINF") and "🟨◆" in s:
                    sari_son = idx
            if sari_son != -1:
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
