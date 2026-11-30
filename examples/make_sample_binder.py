"""Generate examples/sample-binder.pdf - a fictitious scanned binder.

Every name, address, number and amount in this file is invented. The PDF has
a text layer, so Sortify can be tried without Tesseract. Run from the repo
root with the backend's virtual environment:

    backend/.venv/bin/python examples/make_sample_binder.py
"""
from __future__ import annotations

from pathlib import Path

import pymupdf

OUT = Path(__file__).with_name("sample-binder.pdf")
FOOTER = "Fictitious sample document - no real data."

# (sender, address, heading lines, body lines, page label or None)
PAGES: list[tuple[str, str, list[str], list[str], str | None]] = [
    (
        "Stadt Musterstadt - Steueramt",
        "Rathausplatz 1, 12345 Musterstadt",
        ["Hundesteuerbescheid 2026"],
        [
            "Bescheiddatum: 09.02.2026",
            "Steuernummer: HSt-0042-2026",
            "",
            "Für das Kalenderjahr 2026 wird die Hundesteuer für einen",
            "Hund festgesetzt.",
            "",
            "Betrag: 132,00 EUR",
            "Fällig am: 15.03.2026",
        ],
        None,
    ),
    (
        "Musterbank eG",
        "Bankplatz 5, 12345 Musterstadt",
        ["Kontoauszug Nr. 7"],
        [
            "Girokonto",
            "Zeitraum: 01.04.2026 - 30.04.2026",
            "Alter Kontostand: 2.630,55 EUR",
            "",
            "03.04.2026  Überweisung Musikschule       -64,00",
            "09.04.2026  Kartenzahlung Buchhandlung    -18,70",
        ],
        "Seite 1 von 2",
    ),
    (
        "Musterbank eG",
        "Bankplatz 5, 12345 Musterstadt",
        ["Kontoauszug Nr. 7"],
        [
            "17.04.2026  Gutschrift Erstattung          41,20",
            "24.04.2026  Lastschrift Malerbetrieb       -4,15",
            "",
            "Neuer Kontostand: 2.584,90 EUR",
        ],
        "Seite 2 von 2",
    ),
    (
        "Stadtbibliothek Musterstadt",
        "Lesegasse 4, 12345 Musterstadt",
        ["Erinnerung: Leihfrist überschritten"],
        [
            "Datum: 21.04.2026",
            "Lesernummer: L-77812",
            "",
            "Folgende Medien sind seit dem 14.04.2026 überfällig:",
            "  Kochbuch \"Suppen der Welt\"",
            "",
            "Säumnisgebühr bisher: 3,60 EUR",
            "Bitte bis 05.05.2026 zurückgeben.",
        ],
        None,
    ),
    (
        "Musikschule Klangweg",
        "Klangweg 12, 23456 Beispielhausen",
        ["Gebührenrechnung Klavierunterricht"],
        [
            "Rechnungsdatum: 02.03.2026",
            "Rechnungsnummer: MU-2026-118",
            "Zeitraum: 2. Halbjahr Schuljahr 2025/26",
            "",
            "Einzelunterricht 30 Min., 20 Termine",
            "Gesamtbetrag: 312,00 EUR",
        ],
        "Seite 1 von 2",
    ),
    (
        "Musikschule Klangweg",
        "Klangweg 12, 23456 Beispielhausen",
        ["Gebührenrechnung Klavierunterricht"],
        [
            "Zahlungsplan:",
            "  6 Monatsraten zu je 52,00 EUR",
            "  erste Rate am 01.04.2026",
            "",
            "Bitte überweisen Sie unter Angabe der Rechnungsnummer.",
        ],
        "Seite 2 von 2",
    ),
    (
        "Fahrradwerkstatt Lindenallee",
        "Lindenallee 30, 12345 Musterstadt",
        ["Rechnung W-6093"],
        [
            "Rechnungsdatum: 11.05.2026",
            "",
            "Schaltzug erneuert, Bremsen eingestellt      44,30",
            "Arbeitszeit 0,5 h                            30,00",
            "Rechnungsbetrag inkl. MwSt.:                 74,30 EUR",
            "Bezahlt in bar.",
        ],
        None,
    ),
    (
        "Malerbetrieb Muster GmbH",
        "Farbgasse 2, 12345 Musterstadt",
        ["Rechnung 2026-0815"],
        [
            "Rechnungsdatum: 22.06.2026",
            "Objekt: Hobbyraum, Innenanstrich",
            "",
            "Material                                 380,00",
            "Arbeitszeit 15 h                         870,50",
            "Rechnungsbetrag inkl. MwSt.:           1.488,10 EUR",
            "Zahlbar bis: 06.07.2026",
        ],
        None,
    ),
]


def main() -> None:
    with pymupdf.open() as doc:
        for sender, address, heading, body, label in PAGES:
            page = doc.new_page(width=595, height=842)
            page.draw_rect(pymupdf.Rect(0, 0, 595, 6), color=None, fill=(0.75, 0.75, 0.72))
            page.insert_text((60, 80), sender, fontsize=16, fontname="hebo")
            page.insert_text((60, 98), address, fontsize=9, fontname="helv")
            page.draw_line((60, 110), (535, 110), color=(0.6, 0.6, 0.6), width=0.6)
            y = 170
            for line in heading:
                page.insert_text((60, y), line, fontsize=14, fontname="hebo")
                y += 20
            y += 14
            for line in body:
                page.insert_text((60, y), line, fontsize=10.5, fontname="cour")
                y += 16
            if label:
                page.insert_text((470, 800), label, fontsize=9, fontname="helv")
            page.insert_text((60, 800), FOOTER, fontsize=8, fontname="helv", color=(0.4, 0.4, 0.4))
        doc.save(OUT, garbage=4, deflate=True)
    print(f"wrote {OUT} ({len(PAGES)} pages)")


if __name__ == "__main__":
    main()
