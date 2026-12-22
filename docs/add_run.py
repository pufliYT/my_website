"""Checks a speedrun submitted as a GitHub issue and adds it to docs/leaderboard.json."""

import datetime
import hashlib
import json
import os
import re
import sys

body = os.environ.get("ISSUE_BODY", "")
salt = os.environ.get("SPEEDRUN_SALT", "")
number = os.environ.get("ISSUE_NUMBER", "0")

LEADERBOARD = "docs/leaderboard.json"


def finish(message):
    """Writes the answer for the issue and stops."""
    with open("result.txt", "w", encoding="utf-8") as file:
        file.write(message)

    sys.exit(0)


def field(name):
    match = re.search(r"^%s:[ \t]*(.*)$" % re.escape(name), body, re.MULTILINE)
    return match.group(1).strip() if match else ""


if not salt:
    finish("Rejected: the repository has no SPEEDRUN_SALT secret yet.")

level = field("Level")
splits = field("Splits_ms")
check = field("Check")

try:
    time_ms = int(field("Time_ms"))
    deaths = int(field("Deaths"))
except ValueError:
    finish("Rejected: the time or the deaths are missing or not numbers.")

expected = hashlib.sha256(f"{level}|{time_ms}|{deaths}|{splits}|{salt}".encode("utf-8")).hexdigest()

if check != expected:
    finish("Rejected: the check code does not match, the numbers were changed.")

if time_ms < 1000 or time_ms > 24 * 3600 * 1000:
    finish("Rejected: that time is not possible.")

# The name is the only thing the player may edit
name = re.sub(r"[^\w .\-]", "", field("Name"))[:24].strip()

if not name or name == "YOUR_NAME_HERE":
    name = "Anonymous"

entry = {
    "name": name,
    "level": level,
    "time_ms": time_ms,
    "deaths": deaths,
    "splits_ms": [int(value) for value in splits.split(",") if value.strip().isdigit()],
    "date": datetime.date.today().isoformat(),
    "issue": int(number),
}

data = []

if os.path.exists(LEADERBOARD):
    with open(LEADERBOARD, encoding="utf-8") as file:
        data = json.load(file)

# Only a player's fastest time on each level stays
old = [e for e in data if e["name"].lower() == name.lower() and e["level"] == level]

if old and old[0]["time_ms"] <= time_ms:
    finish(f"Thanks {name}! This is not faster than your best time, so the leaderboard stays as it is.")

data = [e for e in data if e not in old] + [entry]
data.sort(key=lambda e: (e["level"], e["time_ms"]))

with open(LEADERBOARD, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=2)

finish(f"Added to the leaderboard: {name}. Thanks for playing!")
