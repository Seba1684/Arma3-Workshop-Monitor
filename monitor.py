#!/usr/bin/env python3
"""Check Steam Workshop item timestamps and email when an item changes."""
import json
import os
import smtplib
import sys
import time
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
MODS_FILE = ROOT / "mods.json"
STATE_FILE = ROOT / "state.json"
STEAM_DETAILS_URL = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"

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
            payload = json.loads(response.read().decode("utf-8"))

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
def send_email(changes):
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_APP_PASSWORD"]
    recipient = os.environ["ALERT_EMAIL"]
    msg = EmailMessage()
    msg["Subject"] = f"[Arma 3] {len(changes)} mod(s) actualizado(s) en Steam Workshop"
    msg["From"] = user
    msg["To"] = recipient
    lines = ["Se detectaron cambios en estos elementos de Steam Workshop:", ""]
    for mod, old, new in changes:
        lines += [
            f"- {mod['name']} (ID {mod['id']})",
            f"  Última modificación anterior: {old or 'sin registro'}",
            f"  Última modificación actual: {new}",
            f"  https://steamcommunity.com/sharedfiles/filedetails/?id={mod['id']}",
            ""
        ]
    lines += ["El monitor solo detecta publicaciones nuevas; no descarga ni actualiza mods."]
    msg.set_content("\n".join(lines))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)

def main():
    mods = json.loads(MODS_FILE.read_text(encoding="utf-8"))
    previous = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    ids = [m["id"] for m in mods]
    details = steam_details(ids)
    by_id = {str(d.get("publishedfileid")): d for d in details if d.get("result") == 1}

    changes = []
    new_state = dict(previous)
    missing = []
    for mod in mods:
        item_id = str(mod["id"])
        detail = by_id.get(item_id)
        if not detail:
            missing.append(f"{mod['name']} ({item_id})")
            continue
        updated = str(detail.get("time_updated", "0"))
        if item_id in previous and previous[item_id] != updated:
            changes.append((mod, previous[item_id], updated))
        new_state[item_id] = updated

    # Save state even when no changes. First successful run establishes baseline, no email.
    STATE_FILE.write_text(json.dumps(new_state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Checked {len(by_id)}/{len(mods)} Workshop items; changes: {len(changes)}.")
    if missing:
        print("Could not retrieve: " + ", ".join(missing), file=sys.stderr)
    if changes:
        send_email(changes)
        print("Notification email sent.")

if __name__ == "__main__":
    main()
