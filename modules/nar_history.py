"""Restore known NAR start times from a previously generated JSON feed."""

import datetime as dt
import json
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

from modules.dataclass import LocationName

TOKYO = ZoneInfo("Asia/Tokyo")
RaceKey = tuple[dt.date, LocationName, str]
RaceTimes = dict[RaceKey, tuple[dt.datetime, int | None]]


def race_key(day: dt.date, location: LocationName, detail: str) -> RaceKey:
    return day, location, unicodedata.normalize("NFKC", detail).strip()


def load_nar_history(path: str | None) -> RaceTimes:
    if not path:
        return {}

    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    races = payload["races"]
    if not isinstance(races, list) or not races:
        raise ValueError("Previous NAR feed must contain a non-empty races list")

    history: RaceTimes = {}
    ambiguous: set[RaceKey] = set()
    for race in races:
        start = dt.datetime.fromtimestamp(race["start_at"], TOKYO)
        if start.time() == dt.time():
            # The published JSON encodes all-day dates as midnight in Tokyo.
            continue
        key = race_key(start.date(), LocationName(race["festival_location"]), race["detail"])
        value = (start, race.get("race_number"))
        if key in history and history[key] != value:
            ambiguous.add(key)
        history[key] = value
    return {key: value for key, value in history.items() if key not in ambiguous}
