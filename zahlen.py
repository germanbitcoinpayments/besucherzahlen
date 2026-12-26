"""Rechnet Lovable-Auswertungen in besucher.json um.

Aufruf: python3 zahlen.py STAND ankaplatz=a.json[,b.json] liquixcore=c.json[,d.json]
STAND ist der letzte vollstaendige Tag (JJJJ-MM-TT). Mehrere Dateien je Seite
(hoechstens 365 Tage je Abruf, ohne Ueberschneidung) werden addiert.
"""
import datetime
import json
import pathlib
import sys

ZIEL = pathlib.Path(__file__).with_name("besucher.json")
SEIT = {"ankaplatz": "2026-04-20", "liquixcore": "2026-11-09"}


def lies(dateien, seit, stand):
    besuche = google = direkt = handy = geraete = 0
    tage = set()
    for datei in dateien:
        d = json.loads(pathlib.Path(datei).read_text())
        for x in d["timeSeries"]["visitors"]["data"]:
            tag = x["date"][:10]
            if x["value"] and not seit <= tag <= stand:
                sys.exit(f"{datei}: Besuche am {tag} liegen ausserhalb von {seit} bis {stand}")
            if tag in tage:
                sys.exit(f"{datei}: {tag} kommt doppelt vor")
            tage.add(tag)
            besuche += int(x["value"])
        quelle = {x["label"]: x["value"] for x in d["lists"]["source"]["data"]}
        google += int(quelle.get("google.com", 0))
        direkt += int(quelle.get("Direct", 0))
        for x in d["lists"]["device"]["data"]:
            geraete += x["value"]
            handy += x["value"] if x["label"] == "mobile" else 0
    if stand not in tage:
        sys.exit(f"Der Tag {stand} fehlt in den Daten")
    return {"seit": seit, "besuche": besuche, "google": google, "direkt": direkt, "handy": round(100 * handy / geraete)}


def main():
    stand = datetime.date.fromisoformat(sys.argv[1]).isoformat()
    neu = {"stand": stand}
    for arg in sys.argv[2:]:
        name, dateien = arg.split("=", 1)
        neu[name] = lies(dateien.split(","), SEIT[name], stand)
    if set(neu) != {"stand", *SEIT}:
        sys.exit("Es fehlt eine Seite")
    alt = json.loads(ZIEL.read_text()) if ZIEL.exists() else None
    for name in SEIT:
        n = neu[name]
        if n["google"] + n["direkt"] > n["besuche"]:
            sys.exit(f"{name}: Quellen ergeben mehr als die Gesamtzahl")
        if alt and not alt[name]["besuche"] <= n["besuche"] <= alt[name]["besuche"] + 20000:
            sys.exit(f"{name}: {alt[name]['besuche']} -> {n['besuche']} ist unplausibel, nichts geaendert")
    ZIEL.write_text(json.dumps(neu, indent=2) + "\n")
    print(ZIEL.read_text())


if __name__ == "__main__":
    main()
