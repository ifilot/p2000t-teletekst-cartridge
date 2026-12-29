"""@file screens.py
@brief Lay out PORT1 menus in a 40 by 24 grid and emit literal ROM rows.

Each screen lists its rows. Shared headers, icons and key strips are stored
once. Coordinates include the SAA5050 attributes, which occupy real cells.
SPDX-License-Identifier: GPL-3.0-only
"""

from pathlib import Path
import re

W, C, Y, G, B = "\x07", "\x06", "\x03", "\x02", "\x04"
RULE = (18, 2, "\x14" + "s" * 35)
BACK = "STOP Terug"
layouts = {}


def band(y, content):
    """@brief Construct one blue bar with inset edges.
    @param[in] y Display row.
    @param[in] content Coloured label.
    @return A positioned row.
    """
    return y, 0, B + "\x1d" + content.ljust(37) + "\x1c"


def center(y, text, colour=W):
    """@brief Center a message accounting for its colour byte.
    @param[in] y Display row.
    @param[in] text Visible characters.
    @param[in] colour Alpha colour.
    @return Positioned text.
    """
    return y, (40 - len(text)) // 2 - 1, colour + text


def icon(kind, y=7):
    """@brief Convert a 16 by 12 pixel symbol to contiguous SAA5050 mosaics.
    @param[in] kind Symbol name.
    @param[in] y First row.
    @return Four rows.
    """
    shapes = {
        "wifi": [
            0x07E0,
            0x1FF8,
            0x381C,
            0x6006,
            0xC3C3,
            0x0FF0,
            0x1818,
            0x300C,
            0x0180,
            0x03C0,
            0x0180,
            0,
        ],
        "ok": [0, 0, 3, 7, 14, 28, 0x6038, 0x7070, 0x38E0, 0x1DC0, 0xF80, 0x700],
        "alert": [
            0x0180,
            0x03C0,
            0x0660,
            0x0C30,
            0x1998,
            0x318C,
            0x6186,
            0xC183,
            0xC003,
            0xC183,
            0xFFFF,
            0xFFFF,
        ],
        "link": [
            0,
            0x0FF0,
            0x1818,
            0x1818,
            0x1818,
            0x7FFE,
            0x7FFE,
            0x6006,
            0x6186,
            0x6006,
            0x7FFE,
            0,
        ],
        "page": [
            0x3FFC,
            0x300C,
            0x37EC,
            0x300C,
            0x37EC,
            0x300C,
            0x37EC,
            0x300C,
            0x370C,
            0x300C,
            0x3FFC,
            0,
        ],
    }
    colour = {"alert": Y, "ok": G}.get(kind, C)
    return [
        (y + i, 15, row)
        for i, row in enumerate(mosaic([f"{v:016b}" for v in shapes[kind]], colour))
    ]


def mosaic(lines, colour):
    """@brief Pack horizontal raster lines into two by three cells.
    @param[in] lines Raster of zeroes and ones.
    @param[in] colour Foreground colour.
    @return Display strings including graphics mode.
    """
    for y in range(0, len(lines), 3):
        row = chr(16 + ord(colour))
        for x in range(0, len(lines[0]), 2):
            row += chr(
                32
                + sum(
                    weight
                    for i, weight in enumerate([1, 2, 4, 8, 16, 64])
                    if lines[y + i // 2].ljust(len(lines[0]) + 1, "0")[x + i % 2] == "1"
                )
            )
        yield row


def logo(word, y, colour):
    """@brief Draw one line of the opening logo.
    @param[in] word Uppercase lettering.
    @param[in] y First row.
    @param[in] colour Mosaic ink.
    @return Three blue rows.
    """
    letters = {
        "P": [126, 127, 99, 99, 127, 126, 96, 96, 96],
        "2": [62, 127, 99, 3, 30, 60, 112, 127, 127],
        "0": [62, 127, 99, 99, 99, 99, 99, 127, 62],
        "T": [63, 63, 12, 12, 12, 12, 12, 12, 12],
        "E": [127, 127, 96, 96, 124, 96, 96, 127, 127],
        "L": [96, 96, 96, 96, 96, 96, 96, 127, 127],
        "K": [99, 102, 108, 120, 124, 110, 103, 99, 99],
        "S": [63, 127, 96, 124, 62, 7, 3, 127, 126],
    }
    lines = [
        "0".join(format(letters[c][i], "06b" if c == "T" else "07b") for c in word)
        for i in range(9)
    ]
    return [
        band(y + i, " " * ((41 - len(row)) // 2 - 3) + row)
        for i, row in enumerate(mosaic(lines, colour))
    ]


def screen(name, title, rows, keys=(), section="WIFI"):
    """@brief Add the shared title and key strip to a layout.
    @param[in] name C identifier.
    @param[in] title Double-height title.
    @param[in] rows Body spans.
    @param[in] keys Space-delimited shortcut and action pairs.
    @param[in] section Header label.
    @return None.
    """
    head = band(1, W + "P2000T " + C + section + W + version.rjust(26 - len(section)))
    footer = (
        "  ".join(Y + k.replace(" ", W, 1).replace("_", " ") for k in keys)
        or W + " Even geduld..."
    )
    layouts[name] = [head, (3, 1, Y + "\r" + title), *rows, band(22, footer)]


def status(name, title, symbol, line1, line2, message, keys=(), section="WIFI"):
    """@brief Register a progress, confirmation or error page.
    @param[in] name C identifier.
    @param[in] title Heading.
    @param[in] symbol Status icon.
    @param[in] line1 First explanation.
    @param[in] line2 Second explanation.
    @param[in] message Status line.
    @param[in] keys Available shortcuts.
    @param[in] section Header label.
    @return None.
    """
    colour = {"alert": Y, "ok": G}.get(symbol, C)
    screen(
        name,
        title,
        [*icon(symbol), center(13, line1), center(15, line2), RULE, center(20, message, colour)],
        keys,
        section,
    )


version = (
    "v"
    + re.search(
        r'#define P2WP_CARTRIDGE_VERSION "(.*?)"',
        Path(__file__).with_name("version.h").read_text(),
    )[1]
)
layouts["OPENING"] = [
    center(1, "INTERNET TELETEKST", C),
    band(4, ""),
    *logo("P2000T", 5, C),
    band(8, ""),
    *logo("TELETEKST", 9, W),
    band(12, ""),
    center(16, "Druk op een toets", Y),
    center(18, "Verder over 60 seconden"),
    center(22, "P2000T   /   " + version, C),
]
status(
    "HELLO",
    "Cartridge controleren",
    "link",
    "Contact maken met de Pico",
    "in de tweede sleuf.",
    "P2WP verbinden...",
    section="OPSTARTEN",
)
for name, title, a, b in [
    ("ABSENT", "Geen verbinding", "De Pico reageert niet.", "Controleer de tweede cartridge."),
    (
        "PROTOCOL",
        "Versies verschillen",
        "Geen gedeelde P2WP-versie.",
        "Controleer beide firmwareversies.",
    ),
    (
        "INVALID",
        "Ongeldig antwoord",
        "De Pico stuurt ongeldige gegevens.",
        "Controleer de aansluiting.",
    ),
]:
    status(name, title, "alert", a, b, "Zet de P2000T eerst uit.", section="OPSTARTEN")
    layouts[name][-1] = band(22, W + " Start daarna opnieuw.")

status(
    "PROFILE",
    "Opnieuw verbinden",
    "wifi",
    "De Pico gebruikt het",
    "bewaarde wifi-profiel.",
    "Verbinding maken...",
)
screen(
    "RECOVER",
    "Verbinden mislukt",
    [
        (7, 2, W + "Het bewaarde profiel werkt niet."),
        (10, 2, C + "O     " + W + "Opnieuw proberen"),
        (12, 2, C + "N     " + W + "Ander netwerk kiezen"),
        (14, 2, C + "V     " + W + "Bewaard profiel wissen"),
        (17, 2, RULE[2]),
        (19, 2, W + "Na het wissen zoekt de Pico"),
        (20, 2, W + "opnieuw naar netwerken."),
    ],
    ["O Opnieuw", "N Nieuw", "V Wissen"],
)
status(
    "DELETE",
    "Profiel wissen",
    "link",
    "De Pico wist het wifi-profiel.",
    "Daarna zoekt hij naar netwerken.",
    "Profiel wissen...",
)
status(
    "SCAN",
    "Netwerken zoeken",
    "wifi",
    "De Pico zoekt naar",
    "wifi-netwerken in de buurt.",
    "Zoeken op 2,4 GHz...",
)
screen(
    "NETWORKS",
    "Kies een netwerk",
    [
        (6, 2, C + "Nr Wifi  Netwerk"),
        (17, 2, RULE[2]),
        (18, 2, Y + "*" + W + " Wachtwoord nodig"),
        (19, 2, Y + "!" + W + " Niet ondersteund"),
        (20, 2, W + " " + W + " Geen teken bij een open netwerk"),
    ],
    ["1-9 Kies netwerk", "STOP Annuleren"],
)
for name, title, a, b in [
    (
        "EMPTY",
        "Geen netwerk gevonden",
        "Controleer of de router aanstaat",
        "en een 2,4 GHz-netwerk aanbiedt.",
    ),
    (
        "UNSUPPORTED",
        "Niet ondersteund",
        "De Pico ondersteunt de",
        "beveiliging van dit netwerk niet.",
    ),
    ("CANCEL", "Instellen gestopt", "Er is geen nieuwe", "wifi-verbinding gemaakt."),
]:
    status(name, title, "alert", a, b, "Kies een ander netwerk.", ["O Opnieuw zoeken", BACK])
status(
    "FAILED",
    "Geen verbinding",
    "alert",
    "Na drie pogingen nog offline.",
    "",
    "Wifi-status 00",
    ["O Opnieuw zoeken", BACK],
)
screen(
    "VISIBILITY",
    "Wachtwoord invoeren",
    [
        (9, 2, W + "Wilt u het wachtwoord zien"),
        (10, 2, W + "tijdens het typen?"),
        (13, 2, C + "J     " + W + "Tekens tonen"),
        (15, 2, C + "N     " + W + "Sterretjes tonen"),
        RULE,
        center(20, "Gebruik 8 tot 63 tekens.", C),
    ],
    ["J Ja", "N Nee", BACK],
)
field = W + "\x1d" + B + " " * 33 + "\x1c"
screen(
    "PASSWORD",
    "Wachtwoord invoeren",
    [
        (10, 27, C + "  /63"),
        (12, 1, field),
        (13, 1, field),
        (16, 2, W + "Gebruik 8 tot 63 tekens."),
        RULE,
        center(20, "Druk op ENTER om te verbinden.", C),
    ],
    ["ENTER Verder", "BS Wis", BACK],
)
status(
    "CONNECT",
    "Verbinden",
    "wifi",
    "De Pico maakt verbinding",
    "met het gekozen netwerk.",
    "Poging 1 van 3",
)
screen(
    "SAVE",
    "Wifi verbonden",
    [
        *icon("ok", 6),
        center(11, "Wilt u het wifi-profiel bewaren?"),
        (14, 2, C + "J     " + W + "Bewaren op de Pico"),
        (16, 2, C + "N     " + W + "Alleen nu gebruiken"),
        RULE,
        center(20, "De Pico versleutelt het profiel.", C),
    ],
    ["J Bewaren", "N Niet bewaren"],
)
status(
    "SAVING", "Profiel bewaren", "link", "De Pico versleutelt", "uw wifi-profiel.", "Opslaan..."
)
status(
    "SAVED",
    "Profiel bewaard",
    "ok",
    "De Pico kan de volgende keer",
    "automatisch verbinden.",
    "Wifi verbonden",
)
status(
    "SAVE_ERROR",
    "Bewaren mislukt",
    "alert",
    "Uw wifi-verbinding werkt.",
    "Het profiel is niet bewaard.",
    "U kunt nu wel Teletekst lezen.",
)
status(
    "CONNECTED",
    "Wifi verbonden",
    "ok",
    "De verbinding is klaar.",
    "U kunt nu Teletekst lezen.",
    "Teletekst starten...",
)

screen(
    "SOURCES",
    "Kies een bron",
    [
        (7, 2, C + "1  " + W + "NOS Teletekst"),
        (9, 2, C + "2  " + W + "Teletekstarchief.nl"),
        (11, 2, C + "3  " + W + "Internationale zenders"),
        (13, 2, C + "0  " + W + "Eigen server"),
        (16, 2, RULE[2]),
        (18, 2, C + "A" + W + "  Autostart na 60 s" + Y),
        (20, 2, G + "Wifi verbonden"),
    ],
    ["1/2/3/0 Kies", "A Wijzig", "H Hulp"],
    "BRONNEN",
)
screen(
    "SERVER",
    "Eigen server",
    [
        (6, 2, W + "Basisadres"),
        (6, 29, C + "  /96"),
        *((y, 1, field) for y in range(8, 11)),
        (12, 2, W + "Bijv. http://terra:8080"),
        (15, 2, Y + "Let op bij HTTPS"),
        (16, 2, W + "De Pico controleert het certificaat"),
        (17, 2, W + "en de servernaam niet."),
        RULE,
        center(20, "Gebruik een vertrouwde server.", C),
    ],
    ["ENTER Bewaar", "BS Wis", BACK],
    "BRONNEN",
)
screen(
    "CHANNELS",
    "Kies een zender",
    [
        (6, 2, C + "PetsciiProxy.nl"),
        (6, 28, W + "Lijst 1/4"),
        RULE,
        (20, 2, C + "1-9" + W + "  Kies een zender"),
    ],
    ["P Vorige", "N Volgende", BACK],
    "INTERNATIONAAL",
)
status(
    "LOADING",
    "Pagina ophalen",
    "page",
    "De eerste pagina wordt geladen.",
    "Pagina 100",
    "Bezig met ophalen...",
    section="TELETEKST",
)
for name, title, line in [
    ("MISSING", "Pagina niet gevonden", "Pagina 000 bestaat hier niet."),
    ("ERROR", "Geen antwoord", "De bron reageert niet op tijd."),
    ("HTTP", "Serverfout", "De server meldt een fout."),
    ("OFFLINE", "Geen verbinding", "Controleer de wifi-verbinding."),
]:
    screen(
        name,
        title,
        [*icon("alert", 6), center(11, line), RULE, center(20, "Typ een nieuw paginanummer.", Y)],
        ["I Index", "W Wifi", "STOP Bronnen"],
        "TELETEKST",
    )
screen(
    "HELP",
    "Toetsen",
    [
        (6, 2, Y + "Pagina"),
        (12, 2, Y + "Subpagina"),
        (17, 2, Y + "Overige toetsen"),
        *(
            (y, 2, C + k.ljust(12) + W + t)
            for y, k, t in [
                (7, "100-899", "Pagina kiezen"),
                (8, "START / I", "Naar pagina 100"),
                (9, "[ P  /  ] N", "Vorige / volgende"),
                (10, "V", "Automatisch verder"),
                (13, "< / >", "Vorige / volgende"),
                (14, "S", "Subpagina kiezen"),
                (15, "A / L", "Pauzeren of hervatten"),
                (18, "? / R", "Tonen of verbergen"),
                (19, "W / STOP", "Wifi / andere bron"),
                (20, "A / H", "Bron: autostart / hulp"),
            ]
        ),
    ],
    ["2 Info", "Andere_toets Terug"],
    "HULP 1/2",
)
screen(
    "INFO",
    "Over dit programma",
    [
        (7, 2, Y + "P2000T Teletekst Cartridge"),
        (9, 2, C + "Versie      " + W + version[1:]),
        (10, 2, C + "Gebouwd     " + W),
        (11, 2, C + "Compiler    " + W + "Z88DK 2.4 / SDCC - Z80"),
        (14, 2, Y + "Broncode en nieuwe versies"),
        (16, 2, C + "github.com/ifilot/"),
        (17, 2, C + "p2000t-teletekst-cartridge"),
    ],
    ["1 Hulp", "Andere_toets Terug"],
    "INFO 2/2",
)


def emit():
    """@brief Emit shared literal row records and a list of row IDs per screen.
    @return None.
    """
    spans = {}
    pages = []
    for name, rows in layouts.items():
        ids = []
        for y, x, s in rows:
            if not (0 <= y < 24 and 0 <= x and x + len(s) <= 40 and s.isascii()):
                raise ValueError((name, y, x, s))
            # The display starts blank. Split wide gaps such as the space
            # between the section heading and the ROM version.
            pos = 0
            for gap in re.finditer(r" {6,}|$", s):
                if gap.start() > pos:
                    ids.append(
                        spans.setdefault((40 * y + x + pos, s[pos : gap.start()]), len(spans) + 1)
                    )
                pos = gap.end()
        pages.append(ids + [0])
    if len(spans) > 255:
        raise ValueError("Too many rows")
    print("enum { " + ", ".join("UI_" + k for k in layouts) + " };")
    print("#ifdef UI_IMPLEMENTATION")
    # The 960 destinations need ten bits, leaving six for a length of 1..40.
    blob = bytearray()
    offsets = []
    for offset, text in spans:
        offsets.append(len(blob))
        blob.extend((offset | len(text) << 10).to_bytes(2, "little"))
        blob.extend(text.encode("ascii"))
    print("static const uint8_t spans[] = {")
    for start in range(0, len(blob), 24):
        print(",".join(map(str, blob[start : start + 24])) + ",")
    print("};")
    print("static const uint16_t positions[] = {" + ",".join(map(str, offsets)) + "};")
    for i, ids in enumerate(pages):
        print(f"static const uint8_t layout{i}[] = {{" + ",".join(map(str, ids)) + "};")
    print(
        "static const uint8_t *const layouts[] = {"
        + ",".join(f"layout{i}" for i in range(len(pages)))
        + "};"
    )
    print("#endif")


if __name__ == "__main__":
    emit()
