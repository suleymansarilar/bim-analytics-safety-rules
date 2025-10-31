import unicodedata
import re

def normalize_ascii(text: str) -> str:
    if not text:
        return ""
    s = str(text)

    # common mojibake fixes
    fixes = {
        "Ã¶":"ö","Ã–":"Ö","Ã¼":"ü","Ãœ":"Ü","Ã§":"ç","Ã‡":"Ç","Ã°":"ğ","ÃŸ":"ß","Ã±":"ñ",
        "â€“":"-","â€”":"-","â€˜":"'","â€™":"'","â€œ":'"',"â€":'"',
        "Â":"", "â€":"", "™":""
    }
    for k,v in fixes.items():
        s = s.replace(k, v)

    # unicode normalize & strip accents
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))

    # turkish to ascii
    s = s.translate(str.maketrans({
        "ç":"c","ğ":"g","ı":"i","ö":"o","ş":"s","ü":"u",
        "Ç":"c","Ğ":"g","İ":"i","Ö":"o","Ş":"s","Ü":"u",
        "ß":"ss"
    }))

    # normalize common words
    s = s.lower()
    s = s.replace("asansör","asansor").replace("iç mekan","ic mekan").replace("yatak odasi","bedroom")
    s = re.sub(r"[_\-]+"," ", s)
    s = re.sub(r"\s+"," ", s).strip()
    return s

def infer_type_from_name(name_raw: str) -> str:
    n = normalize_ascii(name_raw)

    # Turkish/English keywords
    if re.search(r"\b(asansor|elevator)\b", n): return "elevator"
    if re.search(r"\b(salon|oturma|living|livingroom)\b", n): return "livingroom"
    if re.search(r"\b(koridor|hol|hall|corridor|antre)\b", n): return "corridor"
    if re.search(r"\b(banyo|wc|toilet|restroom|lavabo)\b", n): return "bathroom"
    if re.search(r"\b(mutfak|kitchen)\b", n): return "kitchen"
    if re.search(r"\b(merdiven|stair)\b", n): return "stair"
    if re.search(r"\b(ortak alan|common)\b", n): return "common_area"
    if re.search(r"\b(yatak|bedroom)\b", n): return "bedroom"  # optional new type
    if re.search(r"\b(oda|room)\b", n): return "room"
    return "unknown"