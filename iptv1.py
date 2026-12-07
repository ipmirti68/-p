        print(f"KANAL: {name}")
        url = link_al(name, info)
        if not url:
            url = eski_url_bul(records, info["marker"], name)
            if url:
                print("[ESKI YAYIN KORUNDU - SADECE KENDI KAYDIM]")
            else:
                print("[YAYIN BULUNAMADI] Eklenmeyecek")
                continue
        else:
            print(f"[YAYIN BULUNDU] {url[:100]}")
        results[name] = url

    if not results:
        print("\nHICBIR YAYIN BULUNAMADI. DOSYAYA DOKUNULMADI.")
        return

    # 1. KENDI KAYITLARIMI GUNCELLE
    # Önce kendi marker'li eski kayitlari listeden ayir,
    # guncellenmis halleriyle en basa koyacagiz.
    # Ayni isimli baska kayitlara dokunulmaz, onlar yerinde kalir.
    guncel_kendi_kayitlar = []
    silinen = 0
    degisen = 0
    eklenecek_yeni = []
    kalacak_diger_kayitlar = list(records)

    for name, info in CHANNELS.items():
        if name not in results:
            continue
        url = results[name]

        eski_indexler = benim_kayitlarimi_bul(kalacak_diger_kayitlar, info["marker"], name)
        eski_record = kalacak_diger_kayitlar[eski_indexler[0]] if eski_indexler else None
        yeni_record = yeni_kayit_olustur(name, info, url, eski_record)

        if eski_indexler:
            # Kendi eski kayitlarimi diger listesinden cikar
            for idx in reversed(eski_indexler):
                del kalacak_diger_kayitlar[idx]
                silinen += 1
            guncel_kendi_kayitlar.append(yeni_record)
            degisen += 1
            print(f"[EN BASTA GUNCELLENECEK] {name}")
        else:
            guncel_kendi_kayitlar.append(yeni_record)
            eklenecek_yeni.append(yeni_record)
            print(f"[EN BASA YENI EKLENECEK] {name}")

    # 2. SIRALAMA: EN BASTA KENDI KAYITLARIM, SONRA DIGERLERI
    # CHANNELS sirasina gore en basta dururlar.
    # Diger kayitlarin sirasi hic bozulmaz.
    son_records = guncel_kendi_kayitlar + kalacak_diger_kayitlar

    yeni_toplam = kayit_sayisi(son_records)
    beklenen = eski_toplam - silinen + len(guncel_kendi_kayitlar)
    # degisenler zaten guncel listede, yeni eklenenler de ayni listede
    # silinen = eski kendi tekrarlarim, onlar en basa tasindi
    print("\n[GUVENLIK KONTROLU - TEKRAR YOK]")
    print(f"Eski toplam          : {eski_toplam}")
    print(f"Tasinan / silinen eski kendi kaydi : {silinen}")
    print(f"En basta guncellenen: {degisen}")
    print(f"En basa yeni eklenen: {len(eklenecek_yeni)}")
    print(f"Beklenen toplam      : {beklenen}")
    print(f"Hazirlanan toplam    : {yeni_toplam}")

    if yeni_toplam != beklenen:
        print("\n[GUVENLIK HATASI] Sayi tutmadi. DOSYAYA DOKUNULMADI.")
        return

    print("\n[YEDEK] Olusturulmayacak (istek uzerine devre disi).")

    temp_file = OUTPUT_FILE + ".tmp"
    try:
        sonuc = list(baslik)
        for record in son_records:
            sonuc.extend(record)
        yeni_metin = newline.join(sonuc) + newline
        with open(temp_file, "w", encoding=encoding, newline="") as f:
            f.write(yeni_metin)
        with open(temp_file, "r", encoding="utf-8-sig") as f:
            kontrol = f.read()
        gercek_sayi = sum(1 for line in kontrol.splitlines() if extinf_satiri(line))
        if gercek_sayi != yeni_toplam:
            raise ValueError(f"Kanal sayisi uyusmuyor! Hazirlanan: {yeni_toplam}, Dosyadaki: {gercek_sayi}")
        if not kontrol.startswith("#EXTM3U"):
            raise ValueError("M3U basligi kontrolu basarisiz.")
        os.replace(temp_file, OUTPUT_FILE)
    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"\n[DOSYA YAZMA HATASI] {e}. Orijinal dosya korunuyor.")
        return

    print("\n" + "=" * 55)
    print("          EKSTRA GUNCELLEME TAMAMLANDI")
    print("=" * 55)
    print(f"Onceki toplam        : {eski_toplam}")
    print(f"Yeni toplam          : {gercek_sayi}")
    print(f"En basta guncellenen : {degisen}")
    print(f"En basa yeni eklenen : {len(eklenecek_yeni)}")
    print(f"DOSYA : {OUTPUT_FILE}")
    print("ANA LISTE : mirti68.m3u - DOKUNULMADI")
    print("=" * 55)

if __name__ == "__main__":
    main()
