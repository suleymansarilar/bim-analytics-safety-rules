import csv
from pathlib import Path
import math
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "Results" / "rooms.csv"
OUTPUT = ROOT / "Results" / "hazards.csv"

# thresholds
MIN_CEILING_HEIGHT = 2.40
MAX_CEILING_HEIGHT = 4.00
MIN_BATHROOM_AREA = 3.00
MIN_KITCHEN_AREA = 7.00
MIN_CORRIDOR_WIDTH = 1.10  # meters (approx from sqrt(area))

SUSPICIOUS_NAMES = [
    "storage", "src", "archive", "void", "genel", "depo", "arsiv",
    "unkn", "corr", "default", "other"
]

# ---------------- normalization ----------------
def normalize_ascii(text: str) -> str:
    if not text:
        return ""
    s = str(text)

    # common mojibake quick fixes
    mojibake = {
        "Ã¶": "ö", "Ã–": "Ö",
        "Ã¼": "ü", "Ãœ": "Ü",
        "Ã§": "ç", "Ã‡": "Ç",
        "Ã°": "ğ", "ÃŸ": "ß",
        "Ã±": "ñ",
        "â€“": "-", "â€”": "-", "â€˜": "'", "â€™": "'", "â€œ": '"', "â€": '"',
        "Â": "", "â€": "", "™": "",
    }
    for k, v in mojibake.items():
        s = s.replace(k, v)

    s = s.lower()

    # unicode normalize -> strip accents
    # keep base letters, drop diacritics
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))

    # turkish letters to ascii
    s = s.translate(str.maketrans({
        "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
        "ß": "ss",
    }))

    # secondary fixes for words we care about
    # e.g. "asansör" -> "asansor"
    s = s.replace("asansör", "asansor")
    s = s.replace("ic mekan", "ic mekan")
    s = s.replace("iç mekan", "ic mekan")
    s = s.replace("mekan", "mekan")  # no-op but keeps token

    # collapse separators
    s = re.sub(r"[_\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

# ---------------- inference rules ----------------
def infer_type_from_name(name_raw: str) -> str | None:
    n = normalize_ascii(name_raw)

    # elevator
    if re.search(r"\b(asansor|elevator)\b", n):
        return "elevator"
    if "ic mekan asansor" in n or "mekan asansor" in n:
        return "elevator"

    # livingroom / salon
    if re.search(r"\b(salon|saloon|living|livingroom)\b", n):
        return "livingroom"

    # corridor / hol / hallway
    if re.search(r"\b(hol|hall|corridor|koridor)\b", n):
        return "corridor"

    # common area
    if re.search(r"(ortak alan|common area|commonarea|common)\b", n):
        return "common_area"

    # bathroom / wc
    if re.search(r"\b(banyo|lavabo|wc|toilet|restroom)\b", n):
        return "bathroom"

    # kitchen
    if re.search(r"\b(mutfak|kitchen)\b", n):
        return "kitchen"

    # stair
    if re.search(r"\b(merdiven|stair|staircase)\b", n):
        return "stair"

    # technical
    if re.search(r"\b(tech|mekanik|mechanical|elektrik|electric|hvac)\b", n):
        return "technical"

    # generic room
    if re.search(r"\b(oda|room)\b", n):
        return "room"

    return None

def to_float(x):
    try:
        return float(x)
    except:
        return None

hazard_rows = []
with open(INPUT, encoding="utf-8") as infile:
    reader = csv.DictReader(infile)
    for row in reader:
        room_id = row["room_id"]
        name_raw = row["name"] or ""
        level = row["level"]
        rtype_raw = (row["type"] or "").lower()
        area = to_float(row["area_m2"])
        height = to_float(row["height_m"])

        inferred = infer_type_from_name(name_raw)

        # upgrade type: if unknown/empty -> inferred
        if rtype_raw in ("", "unknown") and inferred:
            rtype = inferred
        else:
            # optional: upgrade 'room' to inferred if name strongly indicates a specific type
            rtype = inferred if inferred and rtype_raw == "room" else (rtype_raw or "unknown")

        name_norm = normalize_ascii(name_raw)

        # Rule 1: ceiling too low
        if height is not None and height < MIN_CEILING_HEIGHT:
            hazard_rows.append([room_id, name_raw, rtype, level, "low_ceiling", f"{height:.2f}", f"min={MIN_CEILING_HEIGHT}m"])

        # Rule 2: ceiling unusually high
        if height is not None and height > MAX_CEILING_HEIGHT:
            hazard_rows.append([room_id, name_raw, rtype, level, "extra_tall_ceiling", f"{height:.2f}", f"max={MAX_CEILING_HEIGHT}m"])

        # Rule 3: small bathroom
        if rtype == "bathroom" and area is not None and area < MIN_BATHROOM_AREA:
            hazard_rows.append([room_id, name_raw, rtype, level, "small_bathroom", f"{area:.2f}", f"min={MIN_BATHROOM_AREA}m2"])

        # Rule 4: small kitchen
        if rtype == "kitchen" and area is not None and area < MIN_KITCHEN_AREA:
            hazard_rows.append([room_id, name_raw, rtype, level, "small_kitchen", f"{area:.2f}", f"min={MIN_KITCHEN_AREA}m2"])

        # Rule 5: narrow corridor (approx width)
        if rtype in ("corridor", "hol", "hallway") and area is not None:
            width_approx = math.sqrt(area)
            if width_approx < MIN_CORRIDOR_WIDTH:
                hazard_rows.append([
                    room_id, name_raw, rtype, level,
                    "narrow_corridor_approx_width", f"{width_approx:.2f}", f"min={MIN_CORRIDOR_WIDTH}m (sqrt(area))"
                ])

        # Rule 6: unclassified rooms
        if rtype == "unknown":
            hazard_rows.append([room_id, name_raw, rtype, level, "unclassified_room", "", "advise to review"])

        # Rule 7: suspicious names
        if any(tok in name_norm for tok in SUSPICIOUS_NAMES):
            hazard_rows.append([room_id, name_raw, rtype, level, "suspicious_name", name_norm, "manual review"])

        # Rule 8: name/type mismatch
        if re.search(r"(bath|lavabo|wc|restroom|toilet)", name_norm) and rtype != "bathroom":
            hazard_rows.append([room_id, name_raw, rtype, level, "name_type_mismatch_bathroom", name_norm, "is this a bathroom?"])
        if re.search(r"(mutfak|kitchen)", name_norm) and rtype != "kitchen":
            hazard_rows.append([room_id, name_raw, rtype, level, "name_type_mismatch_kitchen", name_norm, "is this a kitchen?"])
        if re.search(r"(salon|saloon|living|livingroom)", name_norm) and rtype != "livingroom":
            hazard_rows.append([room_id, name_raw, rtype, level, "name_type_mismatch_living", name_norm, "is this a livingroom?"])
        if re.search(r"(asansor|elevator)", name_norm) and rtype != "elevator":
            hazard_rows.append([room_id, name_raw, rtype, level, "name_type_mismatch_elevator", name_norm, "is this an elevator?"])

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT, "w", newline="", encoding="utf-8") as outfile:
    writer = csv.writer(outfile)
    writer.writerow(["room_id", "name", "type", "level", "hazard", "value", "threshold"])
    writer.writerows(hazard_rows)

print(f"Wrote: {OUTPUT} ({len(hazard_rows)} findings)")