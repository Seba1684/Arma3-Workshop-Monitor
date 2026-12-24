#!/usr/bin/env python3

import json
import os
import smtplib
import sys
import time

from email.message import EmailMessage
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs
from urllib.request import Request, urlopen

# CONFIG API OFICIAL DE STEAM

ROOT = Path(__file__).resolve().parent

HTML_FILE = ROOT / "exportados.html"
STATE_FILE = ROOT / "state.json"

STEAM_DETAILS_URL = (
    "https://api.steampowered.com/"
    "ISteamRemoteStorage/GetPublishedFileDetails/v1/"
)


# HTML PRESET LECTOR

class ArmaPresetParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.mods = []
        self.current_mod = None
        self.current_field = None

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "tr" and attrs.get("data-type") == "ModContainer":

            self.current_mod = {
                "name": "",
                "id": None
            }

        elif self.current_mod is not None:

            if tag == "td" and attrs.get("data-type") == "DisplayName":
                self.current_field = "name"

            elif tag == "a" and attrs.get("data-type") == "Link":

                url = attrs.get("href", "")
                params = parse_qs(urlparse(url).query)

                ids = params.get("id", [])

                if ids and ids[0].isdigit():
                    self.current_mod["id"] = ids[0]

    def handle_data(self, data):

        if self.current_mod is not None and self.current_field == "name":
            self.current_mod["name"] += data

    def handle_endtag(self, tag):

        if tag == "td":
            self.current_field = None

        elif tag == "tr" and self.current_mod is not None:

            name = self.current_mod["name"].strip()
            item_id = self.current_mod["id"]

            if name and item_id:
                self.mods.append({
                    "name": name,
                    "id": item_id
                })

            self.current_mod = None


def load_mods():

    if not HTML_FILE.exists():
        raise FileNotFoundError(
            f"No se encontró el preset: {HTML_FILE}"
        )

    parser = ArmaPresetParser()

    with HTML_FILE.open("r", encoding="utf-8-sig") as f:
        parser.feed(f.read())

    if not parser.mods:
        raise RuntimeError(
            "No se encontraron mods en el HTML. "
            "Verificá que sea un preset exportado por Arma 3 Launcher."
        )

    # Remove duplicate IDs, preserving original order.
    unique_mods = []
    seen = set()

    for mod in parser.mods:

        if mod["id"] not in seen:
            unique_mods.append(mod)
            seen.add(mod["id"])

    return unique_mods


# STEAM WORKSHOP API 

def steam_details(ids):

    all_details = []

    for item_id in ids:

        params = [
            ("itemcount", "1"),
            ("publishedfileids[0]", str(item_id)),
        ]

        body = urlencode(params).encode("utf-8")

        req = Request(
            STEAM_DETAILS_URL,
            data=body,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "Arma3WorkshopMonitor/1.0"
            }
        )

        with urlopen(req, timeout=30) as response:

            payload = json.loads(
                response.read().decode("utf-8")
            )

        result = payload.get("response", {})
        details = result.get("publishedfiledetails")

        if not isinstance(details, list) or not details:

            raise RuntimeError(
                f"Steam no devolvió detalles para ID {item_id}. "
                f"Respuesta: {json.dumps(payload)}"
            )

        all_details.extend(details)

        time.sleep(0.2)

    return all_details


# EMAIL A SEBA

def send_email(changes):

    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_APP_PASSWORD"]
    recipient = os.environ["ALERT_EMAIL"]

    msg = EmailMessage()

    msg["Subject"] = (
        f"[Arma 3] {len(changes)} mod(s) actualizado(s) "
        "en Steam Workshop"
    )

    msg["From"] = user
    msg["To"] = recipient

    lines = [
        "Se detectaron cambios en estos elementos "
        "de Steam Workshop:",
        ""
    ]

    for mod, old, new in changes:

        lines += [
            f"- {mod['name']} (ID {mod['id']})",
            f"  Última modificación anterior: {old or 'sin registro'}",
            f"  Última modificación actual: {new}",
            (
                "  https://steamcommunity.com/sharedfiles/"
                f"filedetails/?id={mod['id']}"
            ),
            ""
        ]

    msg.set_content("\n".join(lines))

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30
    ) as smtp:

        smtp.login(user, password)
        smtp.send_message(msg)


# MAIN

def main():

    # Carga del preset del launcher de arma 3
    mods = load_mods()

    # Carga el archivo del estado previo
    if STATE_FILE.exists():

        previous = json.loads(
            STATE_FILE.read_text(encoding="utf-8")
        )

    else:
        previous = {}

    # Obtiene IDs
    ids = [mod["id"] for mod in mods]

    # Pide fecha de update a steam
    details = steam_details(ids)

    by_id = {
        str(detail.get("publishedfileid")): detail
        for detail in details
        if detail.get("result") == 1
    }

    changes = []
    new_state = dict(previous)
    missing = []

    for mod in mods:

        item_id = str(mod["id"])

        detail = by_id.get(item_id)

        if not detail:

            missing.append(
                f"{mod['name']} ({item_id})"
            )

            continue

        updated = str(
            detail.get("time_updated", "0")
        )

        # Compara fechas
        if (
            item_id in previous
            and previous[item_id] != updated
        ):

            changes.append((
                mod,
                previous[item_id],
                updated
            ))

        # Update
        new_state[item_id] = updated

    # Por si falla steam
    if not by_id:

        raise RuntimeError(
            "Steam no devolvió ningún mod válido. "
            "Se conserva el state.json anterior."
        )

    # Save
    # No manda primer mail
    STATE_FILE.write_text(
        json.dumps(
            new_state,
            indent=2,
            sort_keys=True
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"Checked {len(by_id)}/{len(mods)} Workshop items; "
        f"changes: {len(changes)}."
    )

    if missing:

        print(
            "Could not retrieve: " + ", ".join(missing),
            file=sys.stderr
        )

    # Enviar mail si cambio algo
    if changes:

        send_email(changes)

        print("Notification email sent.")


# punto de entrada

if __name__ == "__main__":

    try:
        main()

    except Exception as e:

        print(
            f"ERROR: {e}",
            file=sys.stderr
        )

        sys.exit(1)
