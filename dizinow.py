                        )

                        break

            log(
                f"  {ad}: {len(bolumler)} bolum "
                f"{sorted(bolumler.keys())}"
            )

            if not bolumler:
                continue

            # --------------------------------------------------
            # DIZI LOGOSU
            # --------------------------------------------------

            logo = ""

            try:
                logo = logo_bul(
                    istek(f"{BASE}/{slug}")
                )

            except Exception:
                pass

            if not logo:
                try:
                    page.goto(
                        f"{BASE}/{slug}",
                        timeout=30000,
                        wait_until="domcontentloaded"
                    )

                    page.wait_for_timeout(2000)

                    logo = logo_bul(
                        page.content()
                    )

                except Exception:
                    pass

            log(f"  Logo: {logo}")

            # --------------------------------------------------
            # BOLUM VIDEOLARI
            # --------------------------------------------------

            for no in sorted(bolumler.keys()):

                bolum_url = bolumler[no]

                log(
                    f"\n  VIDEO ARANIYOR: "
                    f"{ad} {no}. BOLUM"
                )

                log(f"  URL: {bolum_url}")

                video = video_bul_sayfada(
                    page,
                    context,
                    bolum_url,
                    no,
                    slug,
                    ad
                )

                if not video:
                    log(
                        "    [ATLANDI] "
                        "Gercek video adresi bulunamadi"
                    )

                    continue

                log(
                    f"    [VIDEO OK] {video[:220]}"
                )

                tum_satirlar.append(
                    f'#EXTINF:-1 tvg-logo="{logo}" '
                    f'group-title="NOW TV - {ad}",'
                    f'{ad} S01E{no:02d}'
                )

                tum_satirlar.append(video)

        browser.close()

    # ------------------------------------------------------
    # M3U DOSYASINI YAZ
    # ------------------------------------------------------

    with open(
        CIKTI,
        "w",
        encoding="utf-8",
        newline="\n"
    ) as f:
        f.write(
            "\n".join(tum_satirlar) + "\n"
        )

    sayi = sum(
        1 for satir in tum_satirlar
        if satir.startswith("#EXTINF")
    )

    log("\n======================================")
    log(f"[BITTI] {CIKTI}")
    log(f"[TOPLAM] {sayi} video adresi yazildi")
    log("======================================")


if __name__ == "__main__":
    main()
