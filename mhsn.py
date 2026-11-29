
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import sys
import tempfile

# ==================================================
# MIRTI68 - GUVENLI M3U GUNCELLEYICI
# ==================================================

OUTPUT_FILENAME = "mirt.m3u"
TARGET_GROUP = "🟨◆ ULUSALᴴᴰ"

print("=" * 50)
print("       MIRTI68 M3U GUNCELLEME SISTEMI")
print("=" * 50)


def read_playlist(filename):
    with open(filename, "r", encoding="utf-8-sig") as f:
        return f.read().splitlines()


def get_channel_name(entry):
    for line in entry.splitlines():
        if line.startswith("#EXTINF:") and "," in line:
            return line.split(",", 1)[1].strip().lower()
    return ""


def get_channel_url(entry):
    for line in reversed(entry.splitlines()):
        line = line.strip()
        if line.startswith(("http://", "https://")):
            return line
    return ""


def get_existing_data(lines):
    urls = set()
    names = set()

    for line in lines:

        line = line.strip()

        if line.startswith(("http://", "https://")):
            urls.add(line)

        if line.startswith("#EXTINF:") and "," in line:
            names.add(
                line.split(",", 1)[1].strip().lower()
            )

    return urls, names


def find_target_group(lines):

    indexes = []

    for index, line in enumerate(lines):

        if not line.startswith("#EXTINF:"):
            continue

        match = re.search(
            r'group-title="([^"]*)"',
            line
        )

        if match and match.group(1) == TARGET_GROUP:
            indexes.append(index)

    return indexes


def validate_entry(entry):

    lines = entry.strip().splitlines()

    if not lines:
        return False

    if not lines[0].startswith("#EXTINF:"):
        return False

    if not re.search(
        r'group-title="[^"]+"',
        lines[0]
    ):
        return False

    if not get_channel_url(entry):
        return False

    return True


def merge_playlist(new_entries):

    if not os.path.isfile(OUTPUT_FILENAME):
        print("HATA: mirt.m3u bulunamadi.")
        return False

    try:
        old_lines = read_playlist(OUTPUT_FILENAME)
    except Exception as error:
        print("Dosya okuma hatasi:", error)
        return False

    if not old_lines:
        print("HATA: Liste bos.")
        return False

    if not old_lines[0].startswith("#EXTM3U"):
        print("HATA: M3U basligi gecersiz.")
        return False

    group_indexes = find_target_group(old_lines)

    if not group_indexes:
        print("HATA: Hedef grup bulunamadi.")
        print("Grup:", TARGET_GROUP)
        print("Mevcut liste korunuyor.")
        return False

    old_urls, old_names = get_existing_data(old_lines)

    additions = []

    print("\nYeni kanallar kontrol ediliyor...")

    for entry in new_entries:

        if not validate_entry(entry):
            print("[GECERSIZ KAYIT] Atlandi.")
            continue

        url = get_channel_url(entry)
        name = get_channel_name(entry)

        if url in old_urls:
            print("[URL TEKRARI]", name)
            continue

        if name and name in old_names:
            print("[KANAL TEKRARI]", name)
            continue

        # Grup bilgisini hedef gruba sabitle
        entry_lines = entry.strip().splitlines()

        entry_lines[0] = re.sub(
            r'group-title="[^"]*"',
            f'group-title="{TARGET_GROUP}"',
            entry_lines[0],
            count=1
        )

        additions.extend(entry_lines)

        old_urls.add(url)

        if name:
            old_names.add(name)

        print("[YENI KANAL]", name)

    if not additions:
        print("\nEklenecek yeni kanal bulunamadi.")
        return True

    # Son hedef grup kanalinin bitisini bul
    last_index = group_indexes[-1]

    insert_at = last_index + 1

    while insert_at < len(old_lines):

        if old_lines[insert_at].startswith("#EXTINF:"):
            break

        insert_at += 1

    # Yalnizca hedef gruba ekleme
    final_lines = (
        old_lines[:insert_at]
        + additions
        + old_lines[insert_at:]
    )

    # Eski listeyi koruma kontrolu
    if final_lines[:insert_at] != old_lines[:insert_at]:
        print("GUVENLIK: Eski satir kontrolu basarisiz.")
        return False

    if len(final_lines) <= len(old_lines):
        print("GUVENLIK: Liste boyutu hatali.")
        return False

    # Ayni dizinde gecici dosya olustur
    temp_path = None

    try:

        fd, temp_path = tempfile.mkstemp(
            prefix="mirt_",
            suffix=".tmp",
            dir="."
        )

        with os.fdopen(
            fd,
            "w",
            encoding="utf-8"
        ) as f:

            f.write("\n".join(final_lines))
            f.write("\n")

        os.replace(temp_path, OUTPUT_FILENAME)
        temp_path = None

        print("\n" + "=" * 50)
        print("MIRTI68 GUNCELLEME BASARILI")
        print("=" * 50)
        print("Dosya:", OUTPUT_FILENAME)
        print("Grup:", TARGET_GROUP)
        print("Eklenen kanal:", len(additions))
        print("Eski liste korundu.")
        print("EPG bilgileri korundu.")
        print("Diger gruplara dokunulmadi.")
        print("=" * 50)

        return True

    except Exception as error:

        print("DOSYA YAZMA HATASI:", error)
        return False

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def main():

    print("\nIslem baslatildi.")

    # Yetkili kaynaklardan elde edilen yeni M3U
    # kayitlari bu listeye aktarilmalidir.
    channels_result = []

    if not channels_result:
        print("\nYeni kanal kaydi saglanmadi.")
        print("Mevcut mirt.m3u dosyasi degistirilmedi.")
        return

    merge_playlist(channels_result)


if __name__ == "__main__":
    main()
        
