import argparse
import asyncio
import base64
import datetime
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
import functools
import http.server
import threading
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import pytz
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFilter, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

IST = pytz.timezone("Asia/Kolkata")
ASSETS_DIR = Path("assets")
STRATEGY_FILE = ASSETS_DIR / "strategy.json"
CTA_PILL_GIF = ASSETS_DIR / "cta" / "subscribe_pill.gif"
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

MARATHI_MONTHS = {
    1: "जानेवारी", 2: "फेब्रुवारी", 3: "मार्च", 4: "एप्रिल",
    5: "मे", 6: "जून", 7: "जुलै", 8: "ऑगस्ट",
    9: "सप्टेंबर", 10: "ऑक्टोबर", 11: "नोव्हेंबर", 12: "डिसेंबर",
}

MARATHI_DAYS = {
    0: "सोमवार", 1: "मंगळवार", 2: "बुधवार", 3: "गुरुवार",
    4: "शुक्रवार", 5: "शनिवार", 6: "रविवार",
}

WEEKDAY_TEMPLATE_FILES = {
    0: "MONDAY.jpeg",
    1: "TUESDAY.jpeg",
    2: "WEDNESDAY.jpeg",
    3: "THURSDAY.jpeg",
    4: "FRIDAY.jpeg",
    5: "SATURDAY.jpeg",
    6: "SUNDAY.jpeg",
}

GOD_NAME_MAPPING = {
    0: ("भगवान शंकर", "monday_shiva.png"),
    1: ("श्री हनुमानजी", "tuesday_hanuman.png"),
    2: ("श्री कृष्ण", "wednesday_krishna.png"),
    3: ("श्री स्वामी समर्थ", "thursday_swami.png"),
    4: ("महालक्ष्मी माता", "friday_lakshmi.png"),
    5: ("श्री शनिदेव", "saturday_shani.png"),
    6: ("सूर्यदेव", "sunday_surya.png"),
}

WEEKDAY_DEVOTION_MAPPING = {
    0: ("आजचा दिवस सोमवार हा भगवान शंकराला समर्पित असतो", "हर हर महादेव"),
    1: ("आजचा दिवस मंगळवार हा श्री हनुमानजींना समर्पित असतो", "जय बजरंग बली"),
    2: ("आजचा दिवस बुधवार हा श्री कृष्णाला समर्पित असतो", "जय श्री कृष्ण"),
    3: ("आजचा दिवस गुरुवार हा श्री स्वामी समर्थांना समर्पित असतो", "श्री स्वामी समर्थ"),
    4: ("आजचा दिवस शुक्रवार हा महालक्ष्मी मातेला समर्पित असतो", "जय महालक्ष्मी"),
    5: ("आजचा दिवस शनिवार हा श्री शनिदेवांना समर्पित असतो", "जय शनिदेव"),
    6: ("आजचा दिवस रविवार हा सूर्यदेवांना समर्पित असतो", "ओम सूर्याय नमः"),
}

ZODIAC_FILES = [
    "01_mesh.png", "02_vrishabh.png", "03_mithun.png", "04_kark.png",
    "05_singh.png", "06_kanya.png", "07_tula.png", "08_vrishchik.png",
    "09_dhanu.png", "10_makar.png", "11_kumbh.png", "12_meen.png",
]

ZODIAC_ICON_FILES = [
    "01_mesh_icon.png", "02_vrishabh_icon.png", "03_mithun_icon.png", "04_kark_icon.png",
    "05_singh_icon.png", "06_kanya_icon.png", "07_tula_icon.png", "08_vrishchik_icon.png",
    "09_dhanu_icon.png", "10_makar_icon.png", "11_kumbh_icon.png", "12_meen_icon.png",
]

RASHI_MR_NAMES = [
    "मेष राशी", "वृषभ राशी", "मिथुन राशी", "कर्क राशी",
    "सिंह राशी", "कन्या राशी", "तूळ राशी", "वृश्चिक राशी",
    "धनु राशी", "मकर राशी", "कुंभ राशी", "मीन राशी",
]

AUDIO_MASTER_FILTER = (
    "highpass=f=80,"
    "equalizer=f=180:t=q:w=1.2:g=2.5,"
    "equalizer=f=3200:t=q:w=1.5:g=1.5,"
    "aecho=0.85:0.88:42|85:0.20|0.10,"
    "acompressor=threshold=-18dB:ratio=3:attack=15:release=150,"
    "loudnorm=I=-16:TP=-1.5:LRA=9"
)


def clean_marathi_text(text: str) -> str:
    """Strips English letters/emojis so NotoSansDevanagari never renders missing-glyph boxes."""
    if not text:
        return ""
    cleaned = re.sub(r"[A-Za-z]+", "", text)
    cleaned = re.sub(r"[^\u0900-\u097F0-9\s.,!?:;\-–—/|()\'\"]+", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def sanitize_marathi_narration(text: str) -> str:
    """Fixes common LLM Hindi/typo slips in Marathi narration before TTS."""
    if not text:
        return ""
    replacements = [
        ("दिवस ऑफ राहुकाळ", "आजचा राहुकाळ"),
        ("आंख बंद करून", "डोळे झाकून"),
        ("पैशांची योग्य विल्हेवाट लावा", "पैशांचे योग्य नियोजन करा"),
        ("पैशांची योग्य विलहेवाट लावा", "पैशांचे योग्य नियोजन करा"),
        ("विल्हेवाट लावा", "योग्य नियोजन करा"),
        ("विलहेवाट लावा", "योग्य नियोजन करा"),
        ("मूर्तीस मोर दिवा", "मूर्तीसमोर दिवा"),
        ("उच्च शिक्षक करणाऱ्या", "उच्च शिक्षण घेणाऱ्या"),
        ("उच्च शिक्षणा विद्यार्थ्यांसाठी", "उच्च शिक्षण घेणाऱ्या विद्यार्थ्यांसाठी"),
        ("सदस्यांस काळ घालवण्याची", "सदस्यांसोबत वेळ घालवण्याची"),
        ("अचानक परक मिळाल्यामुळे", "अचानक परत मिळाल्यामुळे"),
        ("भाग्यचक्र भाग्यचक्र", "भाग्यचक्र"),
        ("भावनिक नव्हता व्यावहारिक", "भावनिक न होता व्यावहारिक"),
        ("तुमच्या तुमच्या समोर", "तुमच्या समोर"),
        ("प्रेम आणि आद्रयुक्त", "प्रेमळ आणि आदरयुक्त"),
        (" ३ वाजून दो ", " तीन वाजून दोन "),
    ]
    out = text
    for bad, good in replacements:
        out = out.replace(bad, good)
    out = re.sub(r"\bदो\s+मिनिट", "दोन मिनिट", out)
    out = re.sub(r"\b0?4\s*मिनिट", "चार मिनिट", out)
    out = re.sub(r"\b0?2\s*मिनिट", "दोन मिनिट", out)
    return out


def prepare_tts_text(text: str) -> str:
    """Applies phonetic Marathi adjustments ONLY for TTS audio clarity (not on-screen cards)."""
    if not text:
        return ""
    tts_map = [
        ("श्री स्वामी समर्थ", "श्री स्वामी समर्थ! "),
        ("राहुकाळ", "राहू काळ"),
        ("अभिजीत", "अभिजित"),
        ("नक्षत्र", "नक्षत्र,"),
        ("मार्गशीर्ष", "मार्ग-शीर्ष"),
        ("वृश्चिक", "वृश्चिक,"),
        ("धनु", "धनु,"),
        ("मिथुन", "मिथुन,"),
        ("कन्या", "कन्या,"),
    ]
    out = text
    for k, v in tts_map:
        out = out.replace(k, v)
    try:
        pron_file = Path(__file__).resolve().parent / "assets" / "pronunciation_mr.json"
        if pron_file.exists():
            pron_data = json.loads(pron_file.read_text(encoding="utf-8"))
            for k, v in (pron_data.get("replacements") or {}).items():
                out = out.replace(k, v)
    except Exception:
        pass
    return out


def find_devanagari_font() -> str:
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


RASHI_SHORT_NAMES = [
    "मेष", "वृषभ", "मिथुन", "कर्क",
    "सिंह", "कन्या", "तूळ", "वृश्चिक",
    "धनु", "मकर", "कुंभ", "मीन",
]




def parse_rashi_index(raw_val) -> int:
    """Safely converts int/numeric-string/Marathi rashi name to 0..12 index (never crashes)."""
    if isinstance(raw_val, bool) or raw_val is None:
        return 0
    if isinstance(raw_val, int):
        return raw_val if 0 <= raw_val <= 12 else 0
    s = str(raw_val).strip()
    if not s:
        return 0
    # Convert Devanagari digits to ASCII digits
    dev_map = str.maketrans("०१२३४५६७८९", "0123456789")
    s_ascii = s.translate(dev_map)
    try:
        v = int(s_ascii)
        return v if 0 <= v <= 12 else 0
    except ValueError:
        pass
    for idx_0, name in enumerate(RASHI_SHORT_NAMES):
        if name in s:
            return idx_0 + 1
    for idx_0, name in enumerate(RASHI_MR_NAMES):
        if name in s:
            return idx_0 + 1
    return 0


def resolve_auto_series_queue(ref_dt: datetime.date) -> tuple[str, str, int] | None:
    """Maps Dec 15, 2026 .. Jan 8, 2027 to 1 video/day (Jan 2027 Monthly -> 2027 Annual -> Jan 8 Maha Video)."""
    m_start = datetime.date(2026, 12, 15)
    m_end = datetime.date(2026, 12, 26)
    a_start = datetime.date(2026, 12, 27)
    a_end = datetime.date(2027, 1, 7)
    maha_day = datetime.date(2027, 1, 8)

    if m_start <= ref_dt <= m_end:
        idx = (ref_dt - m_start).days
        return ("monthly_rashi", RASHI_SHORT_NAMES[idx], 14500)
    if a_start <= ref_dt <= a_end:
        idx = (ref_dt - a_start).days
        return ("annual_2027", RASHI_SHORT_NAMES[idx], 14500)
    if ref_dt == maha_day:
        return ("mahavideo_2027", "", 34000)
    return None


def get_target_date(mode: str) -> datetime.datetime:
    now_ist = datetime.datetime.now(IST)
    if mode in ("long", "short_1liner", "suvichar_post"):
        return now_ist + datetime.timedelta(days=1)
    return now_ist


def pick_voice(mode: str, target_date: datetime.datetime) -> tuple[str, str]:
    """Returns (gemini_voice_name, edge_tts_voice). Always Male voice (Gacrux primary) per user preference."""
    return ("Gacrux", "mr-IN-ManoharNeural")


def get_shuffled_background_pool() -> list[Path]:
    bg_dir = ASSETS_DIR / "backgrounds"
    candidates = sorted(bg_dir.glob("*.mp4"))
    pix_candidates = sorted(ASSETS_DIR.rglob("*pixabay*.mp4"))
    all_cands = candidates + [p for p in pix_candidates if p not in candidates]
    if not all_cands:
        fallback = bg_dir / "celestial.mp4"
        return [fallback]
    pool = list(all_cands)
    random.shuffle(pool)
    return pool


def pick_background_video() -> Path:
    return get_shuffled_background_pool()[0]


def pick_swami_image() -> Path | None:
    glow_p = ASSETS_DIR / "deities" / "swami_thumb_glow.png"
    if glow_p.exists():
        return glow_p
    sw_dir = ASSETS_DIR / "swami"
    if not sw_dir.exists():
        return None
    candidates = sorted(
        [p for p in sw_dir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    )
    if candidates:
        return candidates[0]
    return None


FESTIVAL_PIXABAY_QUERY_MAP = {
    "एकादशी": "sacred temple diya lamp oil spiritual",
    "गीता": "bhagavad gita holy book temple light",
    "दत्त": "hindu temple golden light spiritual sunrise",
    "संकष्टी": "ganesha idol flowers diya temple",
    "गणेश": "ganesha festival lamps flowers india",
    "संक्रांत": "makar sankranti kite sky sunrise festival",
    "महाशिवरात्री": "shiva temple lamps night india spiritual",
    "होळी": "holi colors festival india celebration",
    "गुढीपाडवा": "indian new year marigold flowers kalash diya",
    "रामनवमी": "hindu temple bells lamps golden light",
    "हनुमान": "saffron flag temple diya sunrise spiritual",
    "अक्षय्य तृतीया": "gold coins diya lamps kalash prosperity",
    "गुरुपौर्णिमा": "guru lamp diya spiritual meditation light",
    "नागपंचमी": "indian temple flowers milk offering spiritual",
    "रक्षाबंधन": "rakhi festival sweets diya india",
    "जन्माष्टमी": "krishna flute peacock feather lamp spiritual",
    "नवरात्री": "navratri diya lamps marigold flowers temple",
    "दसरा": "dussehra marigold garland temple diya gold",
    "दिवाळी": "diwali oil lamps rangoli golden lights",
    "लक्ष्मी": "diwali diya lotus flowers gold coins",
    "मार्गशीर्ष": "lakshmi kalash coconut diya lotus flowers",
}


def get_festival_pixabay_query(fest_name: str) -> str:
    for kw, eng_q in FESTIVAL_PIXABAY_QUERY_MAP.items():
        if kw in (fest_name or ""):
            return eng_q
    return "indian temple diya marigold flowers festival spiritual"


def smart_truncate_title(title: str, max_len: int = 98) -> str:
    t = re.sub(r"\s+", " ", (title or "").strip())
    if len(t) <= max_len:
        return t
    cut = t[:max_len]
    for sep in (" | ", " - ", " — ", " "):
        idx = cut.rfind(sep)
        if idx >= 40:
            return cut[:idx].rstrip(" |-—•")
    return cut.rstrip(" |-—•")


def fetch_cloudflare_flux_image(prompt: str, out_png: Path) -> Path | None:
    """Optional free Cloudflare Workers AI (FLUX.1 [schnell]) 16:9 background generator for Festival Special."""
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        return None
    try:
        import base64, requests
        url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        headers = {"Authorization": f"Bearer {api_token}", "Content-Type": "application/json"}
        payload = {"prompt": prompt, "num_steps": 4}
        r = requests.post(url, headers=headers, json=payload, timeout=45)
        r.raise_for_status()
        b64_img = (r.json().get("result") or {}).get("image", "")
        if not b64_img:
            return None
        out_png.write_bytes(base64.b64decode(b64_img))
        print(f"Cloudflare FLUX generated fresh festival background: {out_png.name}")
        return out_png
    except Exception as e:
        print(f"Cloudflare FLUX skipped (falling back to Pixabay): {e}")
        return None


def load_festivals() -> list[dict]:
    fpath = ASSETS_DIR / "festivals.json"
    if fpath.exists():
        try:
            return json.loads(fpath.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def get_upcoming_festival(ref_date: datetime.date, min_days: int = 1, max_days: int = 3) -> dict | None:
    for item in load_festivals():
        try:
            fdate = datetime.date.fromisoformat(item["date"])
            diff = (fdate - ref_date).days
            if min_days <= diff <= max_days:
                return {**item, "days_left": diff, "date_obj": fdate}
        except Exception:
            continue
    return None


def load_strategy_notes() -> str:
    if STRATEGY_FILE.exists():
        try:
            data = json.loads(STRATEGY_FILE.read_text(encoding="utf-8"))
            return f"Weekly Analytics Guidance: {json.dumps(data, ensure_ascii=False)}"
        except Exception:
            pass
    return ""


def get_amanta_month(target_dt: datetime.date) -> tuple[str, str]:
    """Returns exact Maharashtra Amanta Marathi lunar month & Shaka from panchang_months.json."""
    mpath = ASSETS_DIR / "panchang_months.json"
    if mpath.exists():
        try:
            for item in json.loads(mpath.read_text(encoding="utf-8")):
                s = datetime.date.fromisoformat(item["start"])
                e = datetime.date.fromisoformat(item["end"])
                if s <= target_dt <= e:
                    return item["month"], item["shaka"]
        except Exception:
            pass
    return ("", "शके १९४८")


def fetch_verified_panchang(client: genai.Client, date_str: str, weekday_mr: str, target_dt: datetime.date | None = None) -> str:
    """Uses Gemini Google Search grounding to retrieve accurate Maharashtra Amanta Panchang details."""
    amanta_month, shaka = get_amanta_month(target_dt) if target_dt else ("", "शके १९४८")
    month_rule = f"Verified Maharashtra Amanta Lunar Month: {amanta_month} ({shaka}). STRICTLY use {amanta_month}, NOT North Indian Purnimanta month." if amanta_month else ""
    print(f"Fetching verified Amanta Panchang for {date_str} ({weekday_mr}) | Month={amanta_month}...")
    query = (
        f"Give exact Maharashtra Amanta (अमांत) Marathi Hindu Panchang for {date_str} ({weekday_mr}) in Mumbai/Pune Maharashtra (IST). "
        f"{month_rule} "
        f"Include Paksha, Tithi with end time, Nakshatra, Yoga, Sunrise, Sunset, Abhijit Muhurat, Rahu Kaal, "
        f"and any Ekadashi/Sankashti/Festival. Keep it concise in pure Marathi."
    )
    for model_name in ("gemini-3.5-flash", "gemini-3.5-flash-lite"):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=query,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())]
                ),
            )
            txt = (resp.text or "").strip()
            if txt:
                print(f"Verified Panchang fetched via {model_name}.")
                return f"{month_rule}\n{txt}" if month_rule else txt
        except Exception as e:
            print(f"Panchang search note ({model_name}): {e}")
    return month_rule


def generate_content_with_gemini(
    mode: str,
    date_str: str,
    weekday_mr: str,
    god_name: str,
    target_chars: int = 13500,
    dedication_line: str = "",
    deity_chant: str = "",
    upcoming_festival_note: str = "",
    special_title_hint: str = "",
    rashi_focus: str = "",
    target_dt: datetime.date | None = None,
) -> dict:
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=120000))
    panchang_facts = fetch_verified_panchang(client, date_str, weekday_mr, target_dt=target_dt)
    strategy_context = load_strategy_notes()

    daily_hooks_by_weekday = {
        0: "सोमवारचा खास प्रश्न: आज महादेवाच्या कृपेने कोणत्या ३ राशींची रखडलेली कामे सुटणार आणि कोणी प्रवासात सावध राहावे?",
        1: "मंगळवारचा धक्कादायक इशारा: आज आर्थिक व्यवहारात या २ राशींनी घाई टाळावी, तर या ३ राशींना मोठी संधी चालून येणार!",
        2: "बुधवारचा व्यावसायिक वेध: आज नोकरी-धंद्यात कोणत्या ३ राशींना अनपेक्षित लाभ आणि कोणाला गुप्त शत्रूंपासून जपावे लागेल?",
        3: "गुरुवारचा स्वामी संदेश: आज कोणत्या ३ राशींवर विशेष गुरुकृपा बरसणार आणि आजचा सर्वात प्रभावी उपाय कोणता?",
        4: "शुक्रवारचा धनयोग अलर्ट: महालक्ष्मीच्या कृपेने आज कोणत्या ३ राशींच्या हाती अचानक पैसा येणार आणि कोणी खर्च नियंत्रित ठेवावा?",
        5: "शनिवारचा सावधगिरीचा इशारा: आज शनिदेवांच्या कृपेने कोणाचे नशीब बदलणार आणि कोणत्या २ राशींनी वादविवाद टाळावेत?",
        6: "रविवारचा आत्मविश्वास व यश योग: आज सूर्यदेवांच्या तेजाने कोणत्या ३ राशींना मान-सन्मान व यश मिळणार?",
    }
    daily_hook_style = daily_hooks_by_weekday.get(
        target_dt.weekday() if target_dt else datetime.datetime.now(IST).weekday(),
        "आज कोणत्या ३ राशींचे नशीब चमकणार आणि कोणत्या २ राशींनी सावध राहावे?",
    )
    if mode == "long":
        prompt = f"""
तुम्ही एक अनुभवी वैदिक ज्योतिषी आणि 'भाग्यचक्र' (Bhagya Chakra) YouTube चॅनेलचे स्क्रिप्ट लेखक आहात.
दिनांक: {date_str} | वार: {weekday_mr} | आजचे विशेष दैवत: {god_name}
एकूण स्क्रिप्टची लांबी अंदाजे {target_chars} अक्षरे असावी (१४ ते १६ मिनिटांचा वेगवान, पकड घेणारा व उच्च-AVP व्हिडिओ — प्रस्तावना व पंचांग छोटे, राशी स्पष्ट व Outro फक्त १०-१५ सेकंद).

खालील अधिकृत पंचांग माहितीचाच वापर करा (अंदाजे आकडे लिहू नका):
{panchang_facts}

{strategy_context}

भाषा व नैसर्गिक शैलीचे कडक नियम:
1. संपूर्ण मजकूर शुद्ध, नैसर्गिक आणि संवादात्मक मराठीत असावा (हिंदी किंवा इंग्रजी शब्द जसे 'जिससे', 'कारोबार', 'टोटका', 'बहुत', 'आंख बंद करून', 'दो', 'ऑफ' अजिबात वापरू नका; 'डोळे झाकून', 'दोन' असे शुद्ध मराठी लिहा). 'पैशांची विल्हेवाट लावा' असे कधीही लिहू नका — त्याऐवजी 'पैशांचे योग्य नियोजन करा' असे लिहा.
2. मराठी उच्चाराप्रमाणे वेळ व संख्या पूर्ण शब्दांत लिहा (उदा. "07:04" ऐवजी "सात वाजून चार मिनिटे", "03:02" ऐवजी "तीन वाजून दोन मिनिटे", "%" ऐवजी "टक्के"). 'भाग्यचक्र' हे नाव एका वाक्यात दोनदा सलग लिहू नका.
3. कृत्रिम किंवा यांत्रिक (robotic) वाटणारे एकाच साच्यातले वाक्य प्रत्येक राशीत पुन्हा वापरू नका; प्रत्येक राशीची सुरुवात वेगळ्या, जिवंत आणि नैसर्गिक पद्धतीने करा.
4. heading मध्ये तारीख नेहमी अंकातच ({date_str}) लिहा (शब्दांत नको), आणि heading व highlights मध्ये कोणतेही इमोजी किंवा विशेष चिन्हे वापरू नका.

खालील १५ भागांच्या अचूक JSON फॉरमॅटमध्येच माहिती द्या:
- Part 1 (id: "intro"): सुरुवात कधीही "नमस्कार" किंवा "स्वागत" ने करू नका! थेट **"श्री स्वामी समर्थ!"** या उद्घोषणेने सुरुवात करा आणि प्रेक्षकांना सांगा **"आत्ताच कमेंटमध्ये 'श्री स्वामी समर्थ' नक्की लिहा!"**. त्यानंतर लगेच १० ते १५ सेकंदांचा आजच्या वाराशी सुसंगत, दररोज वेगळ्या शैलीतला दमदार Hook द्या (फक्त शैलीचा संदर्भ: "{daily_hook_style}" — **हे वाक्य जसेच्या तसे कधीही कॉपी किंवा रिपीट करू नकोस!** आजच्या खऱ्या तिथी, नक्षत्र, योग व वारानुसार दररोज पूर्णपणे नवीन, नैसर्गिक शब्दांत Hook लिही) आणि सांगा की प्रत्येक राशीच्या अखेरीस अचूक उपाय दिला आहे. पहिल्या भागात "उद्याचे राशीभविष्य" असा उल्लेख करू नका — थेट पंचांगाकडे वळा (वेळ वाचवून AVD वाढवा).
- Part 2 (id: "panchang"): अतिशय आटोपशीर व वेगवान (फक्त २५-३५ सेकंद — थेट मुख्य माहिती, प्रस्तावना नको) — वरील सत्यापित पंचांगानुसार आजचा अमांत महिना, पक्ष, **नेमकी तिथी (नावासह), नेमके नक्षत्र (नावासह), नेमका योग (नावासह)**, सूर्योदय-सूर्यास्त, अभिजीत मुहूर्त आणि **आजचा राहुकाळ** ("दिवस ऑफ राहुकाळ" असे अजिबात लिहू नका) स्पष्ट सांगा. "तिथी, नक्षत्र आणि योग प्रभावी आहेत" असे मोघम वाक्य टाळा, प्रत्यक्षात त्यांची नावे घ्या.
- Part 3 ते 14 (id: "rashi_1" ते "rashi_12"): मेष ते मीन १२ राशी — व्हिडिओची संपूर्ण लांबी अचूक १४ ते १६ मिनिटांचा व्हिडिओ होण्यासाठी प्रत्येक राशी मोजक्या व प्रभावी शब्दांत (सुमारे ५५ ते ६५ सेकंद, म्हणजेच प्रत्येक राशीसाठी १,२०० ते १,३८० अक्षरे; उगाच लांबवू नका!) लिहा. मराठी भाषा नैसर्गिक, बोलकी आणि धावती ठेवा (छोटी वाक्ये, शब्दांची पुनरावृत्ती टाळा आणि लिंग-वचन/क्रियापद अचूक वापरा):
  * प्रत्येक राशीच्या narration मध्ये आधी करिअर, नोकरी-व्यवसाय, आर्थिक स्थिती, आरोग्य व कौटुंबिक/प्रेमजीवन नैसर्गिक ओघवत्या भाषेत सांगा आणि **अगदी शेवटी (त्या राशीचे भविष्य संपतानाच, संपूर्ण व्हिडिओच्या शेवटी नाही!) त्या राशीसाठीचे खास वैयक्तिक मार्गदर्शन (Rashi-specific guidance) आणि १ अचूक विशेष उपाय द्या** — जेणेकरून प्रत्येक राशीचे प्रेक्षक शेवटपर्यंत व्हिडिओ पाहतील.
  * प्रत्येक राशीच्या "highlights" (कार्डवरील ३ मुद्दे) मध्ये नेमके ३ मुद्दे ठेवा: (१) करिअर/आर्थिक मुख्य मुद्दा, (२) आरोग्य/नातेसंबंध/शुभ रंग व अंक, आणि **(३) तिसरा मुद्दा अनिवार्यपणे त्या राशीसाठीचा विशेष उपाय दर्शवणारा असावा** (उदा. "विशेष उपाय: श्री हनुमानजींना लाल फूल अर्पण करा").
  * ६व्या राशीत (कन्या) शेवटी मध्यावर स्पष्टपणे सांगा: "मित्रांनो व्हिडिओला लाईक करा, {dedication_line}, तर कमेंटमध्ये लिहा {deity_chant} आणि नवीन असाल तर सबस्क्राईब जरूर करा".
- Part 15 (id: "extro"): फक्त १० ते १५ सेकंदांचा अतिशय छोटा शेवट (फक्त आभार, सबस्क्राईब आवाहन व जयघोष — अजिबात लांबवू नका!) — व्हिडिओ पूर्ण पाहिल्याबद्दल आभार, उद्याचे राशीभविष्य सर्वात आधी पाहण्यासाठी चॅनेल नक्की सबस्क्राईब व शेअर करण्याची विनंती, {upcoming_festival_note} आणि शेवटी "{deity_chant}" चा जयघोष.

JSON फॉरमॅट:
{{
  "title": "{date_str} आजचे राशीभविष्य मराठी | {weekday_mr} पंचांग व १२ राशींचे भविष्य | Bhagya Chakra",
  "festival_badge": "सण/एकादशी/संकष्टी असल्यास छोटे नाव, अन्यथा रिकामा ठेवा",
  "description": "YouTube साठी सविस्तर SEO-friendly मराठी वर्णन (सुमारे २०० शब्द + हॅशटॅग्स)",
  "tags": ["आजचे राशीभविष्य", "मराठी राशीभविष्य", "Bhagya Chakra", "Daily Horoscope Marathi", "Aajche Rashibhavishya", "{weekday_mr} राशीभविष्य"],
  "parts": [
    {{
      "id": "intro",
      "rashi_index": 0,
      "heading": "{date_str} ({weekday_mr}) विशेष राशीभविष्य",
      "highlights": ["{dedication_line}", "या राशींना आज मोठा धनलाभ", "१२ राशींचे संपूर्ण पंचांग व उपाय"],
      "narration": "..."
    }}
  ]
}}
टीप:
- "rashi_index" हा intro/panchang/extro साठी 0 ठेवा आणि मेष (1) ते मीन (12) साठी अनुक्रमे 1 ते 12 ठेवा. एकूण १५ parts असलेच पाहिजेत.
- प्रत्येक राशीच्या part मध्ये Remotion व्हिज्युअल्ससाठी हे फील्ड्सही द्या:
  "topics": ["money", "career", "remedy"] (फक्त यांपैकी १-३ निवडा: money, career, business, travel, education, family, health, property, warning, remedy),
  "scores": {{"health": 82, "wealth": 88, "love": 80}},
  "lucky_color_name": "केशरी",
  "lucky_color_hex": "#FF9800",
  "lucky_number": "९"
"""
    elif mode == "weekly":
        prompt = f"""
तुम्ही एक अनुभवी वैदिक ज्योतिषी आणि 'भाग्यचक्र' YouTube चॅनेलचे स्क्रिप्ट लेखक आहात.
दिनांक: {date_str} पासून येणाऱ्या संपूर्ण ७ दिवसांचे (साप्ताहिक) राशीभविष्य बनवायचे आहे.
एकूण स्क्रिप्टची लांबी अंदाजे {target_chars} अक्षरे असावी (२० ते २५+ मिनिटांचा सविस्तर साप्ताहिक विशेष व्हिडिओ (किमान २० मिनिटे पूर्ण झालीच पाहिजेत)).
पंचांग व ग्रहस्थिती संदर्भ: {panchang_facts}
{strategy_context}

भाषा नियम: शुद्ध नैसर्गिक मराठी (हिंदी शब्द नकोत), संख्या व तारखा उच्चाराप्रमाणे मराठीत, वेगवेगळी जिवंत वाक्यरचना, आणि heading/highlights मध्ये इमोजी नकोत.
१५ भागांचा JSON फॉरमॅट द्या:
- Part 1 (id: "intro"): ३० सेकंद — सुरुवात "नमस्कार" ऐवजी थेट **"श्री स्वामी समर्थ!"** ने करा व कमेंटमध्ये "श्री स्वामी समर्थ" लिहिण्यास सांगा; मग येणाऱ्या आठवड्याचे महत्त्व, आठवड्यातील **टॉप ३ भाग्यवान राशी** आणि सबस्क्राईब आवाहन द्या.
- Part 2 (id: "panchang"): १ मिनिट — येणाऱ्या ७ दिवसांतील महत्त्वाचे सण, एकादशी/प्रदोष, शुभ मुहूर्त आणि ग्रहबदल.
- Part 3 ते 14 (id: "rashi_1" ते "rashi_12"): मेष ते मीन १२ राशी — प्रत्येक राशीसाठी **सुमारे २ मिनिटे (१,४०० ते १,५५० अक्षरे)**: आठवड्याची सुरुवात कशी असेल, कोणते दिवस शुभ आणि कोणत्या दिवशी काळजी घ्यावी, करिअर/व्यवसाय, धनलाभ, आरोग्य, कौटुंबिक जीवन आणि **त्या राशीच्या शेवटी आठवड्याचा खास उपाय व मार्गदर्शन**. प्रत्येक राशीच्या highlights मध्ये ३ मुद्दे ठेवा ज्यातील ३रा मुद्दा `"विशेष उपाय: ..."` असावा.
- Part 15 (id: "extro"): २५ सेकंद — आभार, सबस्क्राईब आवाहन, {upcoming_festival_note} आणि "{deity_chant}" चा जयघोष.

JSON फॉरमॅट:
{{
  "title": "साप्ताहिक राशीभविष्य मराठी | {date_str} पासून पुढचे ७ दिवस १२ राशींसाठी कसे राहतील? | Bhagya Chakra",
  "festival_badge": "साप्ताहिक विशेष",
  "description": "येणाऱ्या आठवड्याचे १२ राशींचे सविस्तर साप्ताहिक भविष्य व उपाय. #साप्ताहिकराशीभविष्य #BhagyaChakra #marathirashibhavishya",
  "tags": ["साप्ताहिक राशीभविष्य", "Weekly Horoscope Marathi", "Bhagya Chakra", "मराठी राशीभविष्य"],
  "parts": [
    {{"id": "intro", "rashi_index": 0, "heading": "साप्ताहिक राशीभविष्य विशेष", "highlights": ["येणाऱ्या ७ दिवसांचे संपूर्ण भविष्य", "आठवड्यातील ३ भाग्यवान राशी", "विशेष ग्रहयोग व महाउपाय"], "narration": "..."}}
  ]
}}
"""
    elif mode in ("festival", "festival_auto"):
        fest_name = special_title_hint or "विशेष सण व शुभ योग"
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी '{fest_name}' या सणावर आधारित ६ ते ७.५ मिनिटांचा अतिशय खिळवून ठेवणारा, भक्ती व पंचांग विशेष व्हिडिओ लिहीत आहात.
सणाची अचूक तारीख: {date_str} ({weekday_mr}) | आराध्य दैवत: {god_name}
पंचांग व संदर्भ: {panchang_facts}

महत्त्वाचे नियम:
- या फेस्टिव्ह व्हिडिओमध्ये **१२ राशींचे भविष्य किंवा राशींचे लोगो अजिबात ठेवू नका!**
- पूर्ण व्हिडिओ फक्त सणाचे महत्त्व, कथा, अचूक मुहूर्त, पूजा विधी, नियम, जीवन-प्रभाव (धन, नोकरी/व्यवसाय, प्रवास, कुटुंब, आरोग्य) आणि खास उपाय/मंत्र यावरच ठेवा.
- वाक्ये छोटी, जिवंत आणि गोष्ट सांगितल्यासारखी ठेवा — कोणत्याही वाक्याची पुनरावृत्ती नको.
- वेळ व तिथी शब्दांत लिहा; heading/highlights मध्ये इमोजी नकोत.

१० भागांच्या JSON फॉरमॅटमध्ये माहिती द्या (प्रत्येक भागात अचूक `topics` यादी द्या: "money", "career", "travel", "family", "health", "remedy" यापैकी योग्य):
- Part 1 (`id: "intro"`): ३०–४० सेकंद — दमदार हुक ("ही १ चूक अजिबात टाळा / हा दुर्मिळ योग") व सबस्क्राईब आवाहन.
- Part 2 (`id: "story_1"`): ५०–६० सेकंद — '{fest_name}' ची रोचक पौराणिक कथा (भाग १).
- Part 3 (`id: "story_2"`): ५०–६० सेकंद — कथेचा मुख्य संदेश व आजच्या काळातील अर्थ (भाग २).
- Part 4 (`id: "panchang"`): ४५–५५ सेकंद — अचूक तारीख ({date_str}), तिथी, शुभ मुहूर्त व पारणा वेळ.
- Part 5 (`id: "puja"`): ४५–५५ सेकंद — पायरी-पायरीने पूजा विधी व आवश्यक साहित्य.
- Part 6 (`id: "dos_donts"`): ४०–५० सेकंद — काय करावे आणि काय अजिबात टाळावे.
- Part 7 (`id: "life_money_job"`): ४०–५० सेकंद — आर्थिक प्रगती (`money`), नोकरी/व्यवसाय (`career`) यांसाठी या सणाचे खास मार्गदर्शन.
- Part 8 (`id: "life_travel_family"`): ४०–५० सेकंद — प्रवास (`travel`), कुटुंब सुख (`family`) व आरोग्य (`health`) नियम.
- Part 9 (`id: "remedies"`): ४०–५० सेकंद — ३ शक्तिशाली सण-विशेष उपाय व मुख्य मंत्र.
- Part 10 (`id: "extro"`): २०–२५ सेकंद — शुभेच्छा, सबस्क्राईब आवाहन आणि "{deity_chant}" चा जयघोष.

JSON फॉरमॅट:
{{
  "title": "{fest_name} {date_str} | शुभ मुहूर्त, कथा व अचूक उपाय | Bhagya Chakra",
  "festival_badge": "{fest_name[:16]}",
  "description": "{fest_name} ({date_str}) शुभ मुहूर्त, पौराणिक कथा, पूजा विधी आणि विशेष उपाय. #BhagyaChakra #मराठीसण",
  "tags": ["{fest_name}", "मराठी सण उपाय", "शुभ मुहूर्त", "Bhagya Chakra"],
  "parts": [
    {{"id": "intro", "rashi_index": 0, "topics": ["remedy", "family"], "heading": "{fest_name} विशेष मार्गदर्शन", "highlights": ["अचूक शुभ मुहूर्त व तिथी", "रोचक पौराणिक कथा व विधी", "काय करावे आणि काय टाळावे"], "narration": "..."}}
  ]
}}
"""
    elif mode == "annual_2027":
        r_label = rashi_focus or "सर्व १२ राशी"
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी 'वार्षिक राशीभविष्य २०२७' सिरीजमधील सविस्तर व्हिडिओ ({r_label}) लिहीत आहात.
एकूण लांबी किमान {target_chars} ते {int(target_chars * 1.15)} अक्षरे (११ ते १४ मिनिटे, यापेक्षा कमी अजिबात नको). महत्त्वाचा कडक नियम: फक्त narration (बोलण्यासाठी) मध्येच आकडे शब्दांत लिहा; title, description, festival_badge, heading आणि highlights मध्ये नेहमी अंकांमध्येच (उदा. 2027 / २०२७) लिहा! इमोजी वापरू नका.
जर "{rashi_focus}" ही एखादी एक राशी असेल तर त्या एका राशीचे २०२७ चे १२ महिन्यांचे / तिमाहीचे सविस्तर भविष्य (करिअर, धन, आरोग्य, विवाह, शनी-गुरू गोचर आणि शेवटी महाउपाय) ८–१० भागांत विभागून द्या; आणि जर "सर्व १२ राशी" असेल तर १५ भागांत (intro, 2027 ग्रहस्थिती, मेष ते मीन १२ राशी आणि शेवटी विशेष उपाय, extro) द्या.
खालील अचूक JSON फॉरमॅटमध्येच उत्तर द्या (`rashi_index` हा नेहमीच पूर्णांक 0 ते 12 असावा — उदा. intro साठी 0, मेष=1, वृषभ=2, मिथुन=3, कर्क=4, सिंह=5, कन्या=6, तूळ=7, वृश्चिक=8, धनु=9, मकर=10, कुंभ=11, मीन=12; कधीही मराठी नाव वापरू नका):
{{
  "title": "वार्षिक राशीभविष्य २०२७ {r_label} | शनी-गुरू गोचर व महाउपाय | Bhagya Chakra",
  "festival_badge": "२०२७ वार्षिक",
  "description": "{r_label} २०२७ चे संपूर्ण वार्षिक भविष्य आणि अचूक उपाय.",
  "tags": ["वार्षिक राशीभविष्य २०२७", "{r_label}", "Bhagya Chakra"],
  "parts": [
    {{"id": "intro", "rashi_index": 0, "topics": ["luck", "spiritual"], "heading": "{r_label} २०२७ विशेष आढावा", "highlights": ["शनी-गुरू गोचर प्रभाव", "करिअर व धन योग", "विशेष महाउपाय"], "narration": "..."}}
  ]
}}
"""
    elif mode == "short_morning":
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी ३० ते ४० सेकंदांचा अत्यंत ऊर्जावान (FB Reels स्टाईल) सकाळचा YouTube Short लिहीत आहात.
दिनांक: {date_str} | वार: {weekday_mr} | दैवत: {god_name}
पंचांग संदर्भ: {panchang_facts}
{strategy_context}

महत्त्वाचे:
- स्क्रिप्ट, टायटल किंवा कार्डवर तारीख (Date) अजिबात लिहू किंवा बोलू नका — फक्त '{weekday_mr}' असा वाराचाच उल्लेख करा!
- सुरुवात "नमस्कार" ने न करता **"श्री स्वामी समर्थ! आज {weekday_mr} या तीन राशींचे नशीब चमकणार आहे!"** अशी दमदार करा.
- ३ही भाग्यवान राशी वेगवेगळ्या भागांत (rashi_1, rashi_2, rashi_3) द्या आणि प्रत्येकीला तिचा अचूक `rashi_index` (मेष=1 .. मीन=12) द्या जेणेकरून प्रत्येक राशीचा वेगळा लोगो दिसेल!
- प्रत्येक part मध्ये अचूक `topics` यादी अनिवार्यपणे द्या (उदा. hook साठी ["luck"], राशींसाठी त्या राशीच्या मुख्य संकेतानुसार money, career, business, travel, health, family, education, property, warning, remedy यांपैकी १-२, आणि cta साठी ["remedy"]).

खालील ५ भागांच्या JSON फॉरमॅटमध्येच पूर्ण मराठीत स्क्रिप्ट द्या (heading/highlights मध्ये इमोजी वापरू नका):
{{
  "title": "आज {weekday_mr} या ३ राशींचे नशीब चमकणार! | मराठी राशीभविष्य #shorts #marathi",
  "description": "श्री स्वामी समर्थ! आजच्या ३ भाग्यवान राशी. संपूर्ण १२ राशींचे भविष्य पाहण्यासाठी संबंधित व्हिडिओ पहा. #shorts #marathi #rashibhavishya #bhagyachakra",
  "tags": ["shorts", "आजचे राशीभविष्य", "मराठी राशीभविष्य", "Bhagya Chakra"],
  "parts": [
    {{
      "id": "hook",
      "rashi_index": 0,
      "heading": "आजच्या ३ भाग्यवान राशी",
      "highlights": ["श्री स्वामी समर्थ", "{weekday_mr} विशेष: {god_name}"],
      "narration": "श्री स्वामी समर्थ! आज {weekday_mr} च्या दिवशी या तीन राशींचे नशीब चमकणार आहे, तुमची रास यात आहे का पहा!"
    }},
    {{
      "id": "rashi_1",
      "rashi_index": 1,
      "heading": "१. मेष राशी",
      "highlights": ["अचानक धनलाभाचे प्रबळ योग", "शुभ रंग: केशरी | शुभ अंक: ९"],
      "narration": "पहिली राशी आहे मेष. आज रखडलेले पैसे परत मिळतील आणि कामात मोठे यश लाभेल."
    }},
    {{
      "id": "rashi_2",
      "rashi_index": 5,
      "heading": "२. सिंह राशी",
      "highlights": ["नोकरी व व्यवसायात मोठी संधी", "शुभ रंग: सोनेरी | शुभ अंक: १"],
      "narration": "दुसरी राशी आहे सिंह. नोकरीत कौतुक होईल आणि नवीन जबाबदारी मिळू शकते."
    }},
    {{
      "id": "rashi_3",
      "rashi_index": 9,
      "heading": "३. धनु राशी",
      "highlights": ["कुटुंबात आनंदाची बातमी", "शुभ रंग: पिवळा | शुभ अंक: ३"],
      "narration": "तिसरी राशी आहे धनु. आजचा दिवस तुमच्यासाठी सकारात्मक आणि आनंदाचा जाईल."
    }},
    {{
      "id": "cta",
      "rashi_index": 0,
      "heading": "संपूर्ण राशीभविष्य पहा",
      "highlights": ["कमेंटमध्ये श्री स्वामी समर्थ लिहा", "सबस्क्राईब नक्की करा"],
      "narration": "कमेंटमध्ये श्री स्वामी समर्थ नक्की लिहा, संपूर्ण भविष्य पाहण्यासाठी खालील लिंकवर क्लिक करा आणि सबस्क्राईब करा!"
    }}
  ]
}}
"""
    elif mode == "monthly":
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी 'मासिक राशीभविष्य' (३०+ मिनिटांचा सविस्तर व्हिडिओ, अंदाजे {target_chars} अक्षरे) लिहीत आहात.
संदर्भ दिनांक: {date_str} | पंचांग: {panchang_facts}
शुद्ध नैसर्गिक मराठीत, सस्पेन्स हुक (१५-२० सेकंद) + या महिन्याचे प्रमुख ग्रहबदल/सण + मेष ते मीन १२ राशी (प्रत्येक राशी किमान २.५ मिनिटे व शेवटी विशेष उपाय, highlights मध्ये ३रा मुद्दा 'विशेष उपाय: ...') + extro अशा १५ भागांत JSON द्या.
"""
    elif mode == "monthly_rashi":
        r_label = rashi_focus or "मेष"
        next_m_dt = (target_dt or datetime.date.today()).replace(day=28) + datetime.timedelta(days=5)
        next_m_name = f"{MARATHI_MONTHS[next_m_dt.month]} {next_m_dt.year}"
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी '{r_label} राशीचे {next_m_name} मासिक राशीभविष्य' हा **किमान १० ते १३ मिनिटांचा** सखोल, सविस्तर स्वतंत्र व्हिडिओ (एकूण किमान {max(target_chars, 14500)} अक्षरे) लिहीत आहात.
महत्त्वाचे लांबीचे नियम:
- हा व्हिडिओ ७–८ मिनिटांत संपू नये; एकूण १० ते १३ मिनिटे पूर्ण होण्यासाठी **भाग २ ते भाग ७ या प्रत्येक भागात किमान १,७५० ते २,००० अक्षरे (सुमारे ९०–११० सेकंद बोलण्याइतका सविस्तर, उदाहरणांसह मराठी मजकूर)** लिहा.
- सुरुवात "नमस्कार" ने न करता थेट **"श्री स्वामी समर्थ!"** ने करा व कमेंटमध्ये "श्री स्वामी समर्थ" लिहिण्यास सांगा.
- शुद्ध नैसर्गिक मराठीत, संख्या व तारखा उच्चाराप्रमाणे पूर्ण शब्दांत लिहून ८ भागांत JSON द्या (heading/highlights मध्ये इमोजी नकोत):
1. intro (६० सेकंद — सस्पेन्स हुक: {next_m_name} मध्ये {r_label} राशीसाठी सर्वात मोठा बदल व ३ महत्त्वाचे संकेत),
2. graha_sthiti (९५ सेकंद — या महिन्यातील सूर्य, मंगळ, बुध, गुरू, शुक्र, शनी व राहू-केतू गोचर आणि {r_label} राशीवरील प्रभाव),
3. career_business (१०० सेकंद — नोकरीतील संधी, पदोन्नती, बदली, नवीन व्यवसाय, भागीदारी व कोणत्या तारखांना सावध राहावे),
4. money_property (१०० सेकंद — आर्थिक स्थिती, अचानक धनलाभ, अडकलेले पैसे, जमीन/घर/वाहन खरेदी व गुंतवणुकीचे नियम),
5. family_love (९५ सेकंद — कौटुंबिक वातावरण, जोडीदाराशी नाते, प्रेमजीवन, विवाह योग व संवादाचे महत्त्व),
6. health_education (९० सेकंद — आरोग्य, दिनचर्या, आहार, विद्यार्थी व स्पर्धा परीक्षा देणाऱ्यांसाठी मार्गदर्शन),
7. lucky_dates_upay (९५ सेकंद — या महिन्यातील शुभ तारखा, अशुभ तारखा आणि {r_label} राशीसाठी ३ अत्यंत प्रभावी विशेष उपाय),
8. extro (३० सेकंद — आभार व सबस्क्राईब आवाहन + "{deity_chant}").
JSON मध्ये title ("{r_label} राशी {next_m_name} मासिक राशीभविष्य | मोठा बदल व उपाय | Bhagya Chakra"), festival_badge ("{next_m_name}"), description, tags, parts (प्रत्येक part मध्ये id, rashi_index=0, heading, highlights [३ मुद्दे], topics [यांपैकी २-३: money, career, business, travel, education, family, health, property, warning, remedy], narration) द्या.
"""
    elif mode == "margashirsha_guruvar":
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी 'मार्गशीर्ष गुरुवार महालक्ष्मी व्रत विशेष' हा **किमान ४.५ ते ६ मिनिटांचा** अत्यंत प्रभावी व प्रेक्षकांना खिळवून ठेवणारा व्हिडिओ (एकूण किमान ५,८०० ते ६,८०० अक्षरे) लिहीत आहात.
संदर्भ दिनांक: {date_str} | पंचांग: {panchang_facts}
महत्त्वाचे लांबीचे नियम: हा व्हिडिओ २.५–३ मिनिटांत संपू नये; ४.५ ते ६ मिनिटे पूर्ण होण्यासाठी **भाग २ ते भाग ५ या प्रत्येक भागात किमान १,०५० ते १,२५० अक्षरे (सुमारे ५५–६५ सेकंद बोलण्याइतका सविस्तर मराठी मजकूर)** लिहा.
सुरुवात "नमस्कार" ने न करता थेट **"श्री स्वामी समर्थ!"** ने करा व कमेंटमध्ये "श्री स्वामी समर्थ" तसेच "जय महालक्ष्मी" लिहिण्यास सांगा.
शुद्ध नैसर्गिक मराठीत, ६ भागांत JSON द्या:
1. intro (४० सेकंद — सस्पेन्स हुक: या मार्गशीर्ष गुरुवारी महालक्ष्मी पूजेत ही एक चूक अजिबात करू नका, अन्यथा व्रताचे पूर्ण फळ मिळत नाही),
2. sthapana_vidhi (६० सेकंद — सकाळची स्वच्छता, चौरंग, तांदूळ/गहू रास, तांब्याचा कलश, आंब्याची पाने, नारळ व महालक्ष्मी स्थापनेची संपूर्ण पद्धत),
3. phool_naivedya (६० सेकंद — या गुरुवारी महालक्ष्मी मातेला कोणते फूल, फळ व नैवेद्य अर्पण केल्यास अखंड लक्ष्मी कृपा होते आणि संध्याकाळची आरती कशी करावी),
4. stotra_niyam (६० सेकंद — महालक्ष्मी अष्टक, श्री सूक्त आणि महालक्ष्मी व्रत कथा कधी व कोणत्या नियमाने वाचावी),
5. vishesh_upay (६० सेकंद — गुरुवारचा अत्यंत प्रभावी धनलाभ व कर्जमुक्ती उपाय, सुवासिनींना हळदी-कुंकू व काय टाळावे),
6. extro (२५ सेकंद — आभार, शेअर आवाहन व "जय महालक्ष्मी" जयघोष).
JSON मध्ये title ("मार्गशीर्ष गुरुवार महालक्ष्मी व्रत संपूर्ण विधी व खास उपाय | ही चूक टाळा | Bhagya Chakra"), festival_badge ("मार्गशीर्ष गुरुवार"), description, tags, parts (rashi_index=0, heading, highlights [३ मुद्दे], topics ["remedy", "family", "money"], narration) द्या.
"""
    elif mode == "mahavideo_2027":
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी '२०२७ संपूर्ण वर्ष महा-राशीभविष्य' (३५ ते ४५ मिनिटांचा महाव्हिडिओ, अंदाजे {target_chars} अक्षरे) लिहीत आहात.
शुद्ध नैसर्गिक मराठीत, १५ भागांच्या JSON फॉरमॅटमध्ये (सस्पेन्स हुक, २०२७ चे मोठे शनी-गुरू-राहू गोचर, मेष ते मीन प्रत्येक राशी सविस्तर ३ मिनिटे व शेवटी विशेष उपाय, highlights मध्ये ३रा मुद्दा 'विशेष उपाय: ...', extro) माहिती द्या.
"""
    elif mode == "short_1liner":
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी ४५ ते ५५ सेकंदांचा 'एकाच व्हिडिओत १२ राशींचे १-ओळीचे आजचे भविष्य' हा YouTube Short लिहीत आहात.
दिनांक: {date_str} | वार: {weekday_mr}
पंचांग संदर्भ: {panchang_facts}

नियम:
- सुरुवातीला ३ सेकंदांचा हुक (उदा. "{date_str} आजच्या १२ राशींचे भविष्य एकाच मिनिटात पहा!").
- मेष ते मीन प्रत्येक राशीसाठी नेमकी १ अतिशय छोटी, धारदार मराठी ओळ (**कडकपणे ५ ते ७ शब्दांतच**, शब्दांची पुनरावृत्ती नको, इमोजी नको) जेणेकरून पूर्ण Short ५० ते ६० सेकंदांत संपेल.
- शेवटी स्पष्ट CTA: "संपूर्ण सविस्तर राशीभविष्य पाहण्यासाठी खालील लिंकवर क्लिक करा, आणि व्हिडिओला लाईक, शेअर व सबस्क्राईब नक्की करा!"

फक्त खालील JSON फॉरमॅटमध्ये द्या:
{{
  "title": "{date_str} आजचे राशीभविष्य एका मिनिटात | १२ राशींचे भविष्य #shorts #marathi",
  "description": "{date_str} ({weekday_mr}) सर्व १२ राशींचे एका ओळीत भविष्य. संपूर्ण व्हिडिओ पाहण्यासाठी चॅनेलला भेट द्या. #shorts #marathi #rashibhavishya #bhagyachakra",
  "tags": ["shorts", "आजचे राशीभविष्य", "मराठी राशीभविष्य", "Bhagya Chakra"],
  "intro_hook": "{date_str} {weekday_mr} आजचे राशीभविष्य एकाच मिनिटात पहा.",
  "lines": [
    {{"rashi": "मेष", "text": "आज घाईघाईत निर्णय घेऊ नका, आर्थिक फायदा होईल."}}
  ],
  "outro_cta": "संपूर्ण सविस्तर राशीभविष्य पाहण्यासाठी खालील लिंकवर क्लिक करा, लाईक, शेअर आणि सबस्क्राईब नक्की करा."
}}
"""
    else:
        prompt = f"""
तुम्ही 'भाग्यचक्र' YouTube चॅनेलसाठी दुपारचा ३० ते ४० सेकंदांचा YouTube Short लिहीत आहात.
वार: {weekday_mr} | दैवत: {god_name}
पंचांग संदर्भ: {panchang_facts}
{strategy_context}

महत्त्वाचे: स्क्रिप्ट, टायटल किंवा कार्डवर तारीख (Date) अजिबात लिहू किंवा बोलू नका — फक्त '{weekday_mr}' असा वाराचाच उल्लेख करा!
विषय: पहिल्या ३ सेकंदांत सस्पेन्स हुक ("आज {weekday_mr} ला ही एक चूक अजिबात करू नका!"), त्यानंतर मोघम वाक्ये न वापरता **नेमकी १ टाळायची ठोस चूक + १ अचूक करण्यासारखा उपाय + त्यातून मिळणारा प्रत्यक्ष फायदा** स्पष्ट सांगा (एकूण ३० ते ४० सेकंद). प्रत्येक part मध्ये अचूक `topics` यादी द्या (hook: ["warning"], remedy: ["remedy"], cta: ["luck"]).
खालील ३ भागांच्या JSON फॉरमॅटमध्येच पूर्ण मराठीत स्क्रिप्ट द्या (heading/highlights मध्ये इमोजी वापरू नका):

JSON फॉरमॅट:
{{
  "title": "{weekday_mr} ला ही चूक टाळा आणि हा उपाय करा! | ज्योतिष टिप्स #shorts #marathi",
  "description": "{weekday_mr} विशेष ज्योतिषीय माहिती आणि सकारात्मक उपाय. #shorts #marathi #bhagyachakra",
  "tags": ["shorts", "ज्योतिष उपाय", "मराठी सण उत्सव", "Bhagya Chakra"],
  "parts": [
    {{
      "id": "hook",
      "rashi_index": 0,
      "heading": "{weekday_mr} विशेष उपाय",
      "highlights": ["{god_name}", "आजचा शुभ संकेत"],
      "narration": "आज {weekday_mr} च्या दिवशी ही एक चूक अजिबात करू नका, अन्यथा कामात अडथळे येऊ शकतात."
    }},
    {{
      "id": "remedy",
      "rashi_index": 0,
      "heading": "आज नक्की काय करावे?",
      "highlights": ["सोपा व प्रभावी उपाय", "सकारात्मक ऊर्जा लाभेल"],
      "narration": "आज सकाळी किंवा संध्याकाळी हा सोपा उपाय करा ज्यामुळे घरात सुख-शांती लाभेल."
    }},
    {{
      "id": "cta",
      "rashi_index": 0,
      "heading": "संपूर्ण राशीभविष्य पहा",
      "highlights": ["खालील व्हिडिओवर क्लिक करा", "चॅनेलला सबस्क्राईब करा"],
      "narration": "संपूर्ण १२ राशींचे आजचे भविष्य पाहण्यासाठी खालील लिंकवर क्लिक करा आणि सबस्क्राईब करा!"
    }}
  ]
}}
"""

    def _call_openai_compat_json(url: str, api_key: str, model_id: str, extra_headers: dict | None = None) -> dict:
        hdrs = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; BhagyaChakraBot/10.7)",
        }
        if extra_headers:
            hdrs.update(extra_headers)
        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": "Return ONLY a valid JSON object strictly following the requested schema in Marathi Devanagari."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "response_format": {"type": "json_object"},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=hdrs,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        raw = body["choices"][0]["message"]["content"].strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE | re.DOTALL).strip()
        return json.loads(raw)

    models_to_try = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash"]
    last_error = None
    for model_name in models_to_try:
        for attempt in range(3):
            try:
                print(f"Trying text model: {model_name} (attempt {attempt + 1})")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json"},
                )
                return json.loads(response.text)
            except Exception as e:
                last_error = e
                print(f"Model {model_name} failed: {e}")
                time.sleep(15)

    # V10.7 Fallback Chain Tier 2: Groq Free API (GROQ_API_KEY)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        for g_model in ("llama-3.3-70b-versatile", "llama-3.1-8b-instant"):
            try:
                print(f"Trying Groq fallback model: {g_model}")
                return _call_openai_compat_json(
                    "https://api.groq.com/openai/v1/chat/completions",
                    groq_key,
                    g_model,
                )
            except Exception as e:
                last_error = e
                print(f"Groq {g_model} failed: {e}")

    # V10.7 Fallback Chain Tier 3: OpenRouter Free API (optional OPENROUTER_API_KEY)
    or_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if or_key:
        try:
            print("Trying OpenRouter free fallback model: meta-llama/llama-3.3-70b-instruct:free")
            return _call_openai_compat_json(
                "https://openrouter.ai/api/v1/chat/completions",
                or_key,
                "meta-llama/llama-3.3-70b-instruct:free",
                extra_headers={"HTTP-Referer": "https://github.com/harshalpgreenyourbills-tech/bhagyachakra-bot", "X-Title": "BhagyaChakra"},
            )
        except Exception as e:
            last_error = e
            print(f"OpenRouter failed: {e}")

    print(f"All LLM providers failed ({last_error}); building safe fallback structure (upload guard will block short dummy long-form videos).")
    fallback_parts = []
    if mode == "margashirsha_guruvar":
        titles = [
            "श्री स्वामी समर्थ आणि जय महालक्ष्मी",
            "घटस्थापना व महालक्ष्मी पूजन विधी",
            "प्रिय फुले, नैवेद्य व संध्याकाळची आरती",
            "श्री सूक्त, अष्टक व व्रतकथा नियम",
            "कर्जमुक्ती व सुवासिनी हळदी-कुंकू उपाय",
            "आभार व जय महालक्ष्मी जयघोष",
        ]
        for pi, t_lbl in enumerate(titles):
            fallback_parts.append({
                "id": f"part_{pi+1}",
                "rashi_index": 0,
                "heading": t_lbl,
                "highlights": ["मार्गशीर्ष गुरुवार व्रत सेवा", "श्रद्धा व संयमाने पूजा करा", "जय महालक्ष्मी"],
                "topics": ["remedy", "family", "money"],
                "narration": (
                    f"श्री स्वामी समर्थ! {date_str} या {weekday_mr} दिवशी मार्गशीर्ष गुरुवार महालक्ष्मी व्रताच्या संदर्भात {t_lbl} हा भाग आपण पाहत आहोत. "
                    "मार्गशीर्ष गुरुवारी सकाळी लवकर उठून घर स्वच्छ करावे, दारात रांगोळी काढून चौरंगावर कलश व महालक्ष्मी मातेची स्थापना करावी. "
                    "पूजेनंतर घट हलवू नये, महालक्ष्मी अष्टक किंवा श्री सूक्ताचे पठण करावे आणि संध्याकाळी तुपाचा दिवा लावून आरती करावी. "
                    "सुवासिनींना हळदी-कुंकू व वाण देऊन घरातील वातावरण शांत व प्रसन्न ठेवावे. जय महालक्ष्मी!"
                ),
            })
        return {
            "title": "मार्गशीर्ष गुरुवार महालक्ष्मी व्रत संपूर्ण विधी व खास उपाय | ही चूक टाळा | Bhagya Chakra",
            "festival_badge": "मार्गशीर्ष गुरुवार",
            "description": "मार्गशीर्ष गुरुवार महालक्ष्मी व्रत विधी, नियम व विशेष उपाय. #BhagyaChakra #मार्गशीर्षगुरुवार",
            "tags": ["मार्गशीर्ष गुरुवार", "महालक्ष्मी व्रत", "Bhagya Chakra", "मराठी उपाय"],
            "parts": fallback_parts,
        }
    for pi in range(5 if mode == "short_morning" else (3 if mode == "short_afternoon" else 15)):
        r_i = pi - 2 if (mode not in ("short_morning", "short_afternoon") and 3 <= pi <= 14) else (
            [(target_dt.weekday() + 1) % 12 or 12, (target_dt.weekday() + 5) % 12 or 12, (target_dt.weekday() + 9) % 12 or 12][pi - 1] if (mode == "short_morning" and 1 <= pi <= 3) else 0
        )
        h_lbl = RASHI_MR_NAMES[r_i - 1] if 1 <= r_i <= 12 else f"{date_str} ({weekday_mr}) विशेष"
        fallback_parts.append({
            "id": f"seg_{pi+1}",
            "rashi_index": r_i,
            "heading": h_lbl,
            "highlights": ["श्री स्वामी समर्थ", "सकारात्मक ऊर्जा व संयम", "विशेष उपाय: स्वामी नामस्मरण करा"],
            "topics": ["money", "career", "remedy"],
            "narration": f"श्री स्वामी समर्थ! {h_lbl} साठी आजचा दिवस संयम, सकारात्मक विचार आणि प्रामाणिक प्रयत्नांचा आहे. {deity_chant}.",
        })
    return {
        "title": f"{date_str} राशीभविष्य व मार्गदर्शन | {weekday_mr} | Bhagya Chakra",
        "festival_badge": "",
        "description": f"{date_str} ({weekday_mr}) भाग्यचक्र मार्गदर्शन. #BhagyaChakra #मराठीराशीभविष्य",
        "tags": ["आजचे राशीभविष्य", "मराठी राशीभविष्य", "Bhagya Chakra"],
        "parts": fallback_parts,
    }


def _extract_pcm_from_wav(raw_bytes: bytes) -> bytes:
    if len(raw_bytes) > 44 and raw_bytes[:4] == b"RIFF":
        offset = 12
        while offset + 8 <= len(raw_bytes):
            chunk_id = raw_bytes[offset:offset + 4]
            chunk_size = int.from_bytes(raw_bytes[offset + 4:offset + 8], "little")
            if chunk_id == b"data":
                return raw_bytes[offset + 8:offset + 8 + chunk_size]
            offset += 8 + chunk_size + (chunk_size % 2)
    return raw_bytes


def _split_text_chunks(text: str, max_len: int = 750) -> list[str]:
    sentences = re.split(r"(?<=[।.!?\n])\s*", text.strip())
    chunks, current = [], ""
    for sent in sentences:
        if not sent:
            continue
        if len(current) + len(sent) + 1 <= max_len:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current)
            current = sent
    if current:
        chunks.append(current)
    return chunks or [text]


async def _edge_tts_save(text: str, voice: str, pitch: str, out_mp3: Path, rate: str = "+9%") -> None:
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_mp3))


def _apply_audio_mastering(raw_audio: Path, out_audio: Path) -> None:
    subprocess.run(
        [FFMPEG_EXE, "-y", "-i", str(raw_audio), "-af", AUDIO_MASTER_FILTER, "-b:a", "192k", str(out_audio)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


ASTRO_TTS_STYLE = (
    "calm, authoritative, and reassuring Indian astrologer with clear Marathi diction and steady pacing"
)


def _extract_audio_bytes_from_interaction(interaction) -> tuple[bytes, str]:
    """Extracts raw audio bytes and format ('wav' or 'pcm') from a v1beta interactions.create response."""
    outputs = getattr(interaction, "outputs", None) or []
    for item in outputs:
        data = getattr(item, "data", None)
        mime = (getattr(item, "mime_type", "") or "").lower()
        if data:
            raw = data if isinstance(data, bytes) else base64.b64decode(data)
            fmt = "wav" if ("wav" in mime or raw[:4] == b"RIFF") else "pcm"
            return raw, fmt
    raise ValueError("No audio payload found in Gemini interaction outputs")


def _extract_audio_bytes_from_generate_response(resp) -> bytes:
    """Extracts inline audio bytes from a generate_content response."""
    candidates = getattr(resp, "candidates", None) or []
    for cand in candidates:
        content = getattr(cand, "content", None)
        for part in (getattr(content, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None) if inline else None
            if data:
                return data if isinstance(data, bytes) else base64.b64decode(data)
    raise ValueError("No inline audio data found in Gemini generate_content response")


_LOCKED_TTS_ENGINE = None  # V10.1: lock one voice per video run

def _synthesize_gemini_interaction_audio(
    tts_client: genai.Client, tts_text: str, gemini_voice: str, out_audio: Path
) -> float:
    """Synthesizes speech using Gemini native AUDIO modality with voice_name (fallback gemini-3.8-flash-lite-tts)."""
    chunks = _split_text_chunks(tts_text, 2600)
    pcm_parts = []
    last_err = None
    for chunk in chunks:
        chunk_ok = False
        for tts_model in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
            for attempt in range(3):
                try:
                    resp = tts_client.models.generate_content(
                        model=tts_model,
                        contents=chunk,
                        config=types.GenerateContentConfig(
                            response_modalities=["AUDIO"],
                            speech_config=types.SpeechConfig(
                                voice_config=types.VoiceConfig(
                                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                        voice_name=gemini_voice,
                                    )
                                )
                            ),
                        ),
                    )
                    raw = _extract_audio_bytes_from_generate_response(resp)
                    pcm_parts.append(_extract_pcm_from_wav(raw))
                    chunk_ok = True
                    break
                except Exception as exc:
                    last_err = exc
                    print(f"Gemini TTS ({tts_model}) attempt {attempt + 1}/3 note: {exc}")
                    if attempt < 2:
                        time.sleep(15)
            if chunk_ok:
                break
        if not chunk_ok:
            raise RuntimeError(f"Gemini TTS chunk failed across models: {last_err}")

    wav_tmp = out_audio.with_suffix(".wav")
    with wave.open(str(wav_tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(b"".join(pcm_parts))
    _apply_audio_mastering(wav_tmp, out_audio)
    wav_tmp.unlink(missing_ok=True)
    return float(MP3(str(out_audio)).info.length)


def _synthesize_edge_tts_audio(tts_text: str, edge_voice: str, out_audio: Path, rate: str = "+9%") -> float:
    pitch = "-3Hz" if "Aarohi" in edge_voice else "-4Hz"
    raw_mp3 = out_audio.with_name(f"{out_audio.stem}_raw.mp3")
    for attempt in range(3):
        try:
            asyncio.run(_edge_tts_save(tts_text, edge_voice, pitch, raw_mp3, rate=rate))
            _apply_audio_mastering(raw_mp3, out_audio)
            raw_mp3.unlink(missing_ok=True)
            return float(MP3(str(out_audio)).info.length)
        except Exception as e:
            print(f"Edge TTS attempt {attempt + 1}/3 failed: {e}")
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError("Edge TTS failed after 3 attempts")


def generate_segment_audio(
    text: str,
    gemini_voice: str,
    edge_voice: str,
    out_audio: Path,
    rate: str = "+9%",
    force_edge: bool = False,
) -> tuple[float, bool]:
    """Primary: Gemini interactions.create (Gacrux); Uniform fallback: Edge TTS (mr-IN-ManoharNeural)."""
    tts_text = prepare_tts_text(text)
    if not force_edge:
        try:
            api_key = os.environ["GEMINI_API_KEY"]
            tts_client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(api_version="v1beta", timeout=60000),
            )
            dur = _synthesize_gemini_interaction_audio(tts_client, tts_text, gemini_voice, out_audio)
            return dur, False
        except Exception as e:
            print(f"Gemini TTS primary failed ({e}); switching entire video uniformly to Edge TTS ({edge_voice})...")

    dur = _synthesize_edge_tts_audio(tts_text, edge_voice, out_audio, rate=rate)
    return dur, True


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_staggered_card_layers(
    heading: str,
    highlights: list[str],
    layer_prefix: Path,
    is_vertical: bool,
    font_path: str,
) -> tuple[list[Path], tuple[int, int]]:
    """Renders compact cropped transparent PNG layers (much faster in FFmpeg than full 1080p) + (ox, oy)."""
    if is_vertical:
        ox, oy, cw, ch = 50, 930, 880, 410
        title_size, body_size = 50, 38
    else:
        ox, oy, cw, ch = 60, 585, 1210, 340
        title_size, body_size = 44, 34

    font_title = ImageFont.truetype(font_path, title_size) if font_path else ImageFont.load_default()
    font_body = ImageFont.truetype(font_path, body_size) if font_path else ImageFont.load_default()

    # Layer 0: Card Frame
    bg_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    bg_draw = ImageDraw.Draw(bg_img)
    bg_draw.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=28, fill=(10, 14, 35, 215), outline=(235, 185, 65, 245), width=4)
    bg_path = Path(f"{layer_prefix}_bg.png")
    bg_img.save(str(bg_path), "PNG")

    # Layer 1: Card Title + Divider
    title_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    t_draw = ImageDraw.Draw(title_img)
    clean_heading = clean_marathi_text(heading)
    cy = 22
    for line in wrap_text(t_draw, clean_heading, font_title, cw - 60):
        t_draw.text((32, cy), line, fill=(255, 222, 110, 255), font=font_title)
        cy += title_size + 10
    t_draw.line([(32, cy + 4), (cw - 32, cy + 4)], fill=(235, 185, 65, 200), width=3)
    cy += 20
    title_path = Path(f"{layer_prefix}_title.png")
    title_img.save(str(title_path), "PNG")

    layers = [bg_path, title_path]

    # Layers 2+: Line-by-line highlights
    for idx, h in enumerate(highlights[:3], start=1):
        clean_h = clean_marathi_text(h).lstrip(".- ").strip()
        if not clean_h:
            continue
        line_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        l_draw = ImageDraw.Draw(line_img)
        for li, line in enumerate(wrap_text(l_draw, f"{idx}. {clean_h}", font_body, cw - 70)):
            px = 34 if li == 0 else 66
            l_draw.text((px, cy), line, fill=(245, 248, 255, 255), font=font_body)
            cy += body_size + 10
        cy += 6
        l_path = Path(f"{layer_prefix}_line_{idx}.png")
        line_img.save(str(l_path), "PNG")
        layers.append(l_path)

    return layers, (ox, oy)


def _make_radiant_glow(size, center, max_r, colors):
    """Creates a smooth, bright warm golden/saffron radial glow with zero chakra lines."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx, cy = center
    steps = 44
    for i in range(steps, 0, -1):
        t = i / steps
        r = int(max_r * t)
        alpha = int(((1 - t) ** 1.7) * 235)
        if t < 0.35:
            rgb = colors[0]
        elif t < 0.7:
            rgb = colors[1]
        else:
            rgb = colors[2]
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(rgb[0], rgb[1], rgb[2], alpha))
    return layer.filter(ImageFilter.GaussianBlur(radius=28))


def _draw_glow_text(base_img, pos, text, font, fill, stroke_fill, stroke_width, glow_color=(60, 220, 60), glow_radius=12, anchor="mm"):
    glow = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.text(
        pos, text, font=font,
        fill=(glow_color[0], glow_color[1], glow_color[2], 220),
        stroke_width=stroke_width + 6,
        stroke_fill=(glow_color[0], glow_color[1], glow_color[2], 180),
        anchor=anchor,
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=glow_radius))
    base_img.alpha_composite(glow)
    draw = ImageDraw.Draw(base_img)
    draw.text(pos, text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill, anchor=anchor)


def _fit_thumb_font(draw, text: str, font_path: str, max_w: int, start_size: int, min_size: int = 26, pad: int = 18):
    sz = start_size
    safe_w = max(120, max_w - pad)
    while sz >= min_size:
        f = ImageFont.truetype(font_path, sz) if font_path else ImageFont.load_default()
        if not font_path:
            return f
        try:
            bbox = draw.textbbox((0, 0), text, font=f, stroke_width=8)
            tw = bbox[2] - bbox[0]
        except Exception:
            tw = draw.textlength(text, font=f)
        if tw <= safe_w:
            return f
        sz -= 3
    return ImageFont.truetype(font_path, min_size) if font_path else ImageFont.load_default()



MARATHI_SHORT_MONTHS = {
    1: "जाने.", 2: "फेब्रु.", 3: "मार्च", 4: "एप्रिल",
    5: "मे", 6: "जून", 7: "जुलै", 8: "ऑग.",
    9: "सप्टें.", 10: "ऑक्टो.", 11: "नोव्हें.", 12: "डिसें.",
}


def _to_devanagari_digits(text: str) -> str:
    return str(text).translate(str.maketrans("0123456789", "०१२३४५६७८९"))


def _format_weekly_range_mr(start_dt: datetime.date) -> str:
    end_dt = start_dt + datetime.timedelta(days=6)
    s_m = MARATHI_SHORT_MONTHS[start_dt.month]
    e_m = MARATHI_SHORT_MONTHS[end_dt.month]
    return f"{start_dt.day} {s_m} ते {end_dt.day} {e_m}"


def _compute_deity_chakra_geometry(deity_img: Path, deity_h: int = 820, chk_size: int = 760, right_pad: int = 40) -> tuple[int, int, int, int]:
    """Computes exact pixel coordinates so rotating chakra is dead-center behind deity/Swami."""
    try:
        with Image.open(deity_img) as _im:
            _w, _h = _im.size
            deity_w = int(round((_w / max(1, _h)) * deity_h))
    except Exception:
        deity_w = int(round(deity_h * 0.72))
    deity_x = 1920 - deity_w - right_pad
    deity_y = 1080 - deity_h
    chk_cx = deity_x + deity_w // 2
    chk_cy = deity_y + int(deity_h * 0.42)
    chk_x = max(900, min(1920 - chk_size // 2, chk_cx - chk_size // 2))
    chk_y = max(-40, min(1080 - chk_size // 2, chk_cy - chk_size // 2))
    return deity_x, deity_y, chk_x, chk_y


def render_marathi_thumbnail(
    date_str: str,
    weekday_idx: int,
    weekday_mr: str,
    deity_png: Path,
    chakra_png: Path,
    out_png: Path,
    font_path: str,
    festival_badge: str = "",
    mode: str = "long",
    special_heading: str = "",
    hook_line: str = "",
) -> None:
    """
    V10 Unified Brand Thumbnail (Daily Long pattern across ALL Longs):
    - Pure black background
    - NO chakra behind Swami — bright radiant golden-saffron glow
    - Swami Samarth enlarged ~145% (600px) with soft bottom fade (never hides text)
    - Large '॥ श्री स्वामी समर्थ ॥' text with NO background pill/strip
    - Weekly supports a concise hook line below 'साप्ताहिक'
    """
    from PIL import ImageFilter  # local safe import

    width, height = 1280, 720
    img = Image.new("RGBA", (width, height), (0, 0, 0, 255))

    # 1. Radiant warm golden-saffron glow (NO chakra)
    outer_glow = _make_radiant_glow(
        (width, height),
        center=(295, 290),
        max_r=360,
        colors=[(255, 248, 195), (255, 195, 45), (235, 105, 10)],
    )
    img.alpha_composite(outer_glow)
    core_glow = _make_radiant_glow(
        (width, height),
        center=(290, 250),
        max_r=190,
        colors=[(255, 255, 230), (255, 225, 110), (255, 155, 20)],
    )
    img.alpha_composite(core_glow)

    # 2. Clean Swami Samarth portrait (~145% -> 600px, NO baked chakra)
    swami_clean = ASSETS_DIR / "deities" / "thursday_swami.png"
    swami_src = swami_clean if swami_clean.exists() else (
        deity_png if deity_png and deity_png.exists() else ASSETS_DIR / "deities" / "swami_thumb_glow.png"
    )
    if swami_src.exists():
        swami = Image.open(swami_src).convert("RGBA")
        swami.thumbnail((600, 600), Image.Resampling.LANCZOS)
        alpha = swami.split()[3]
        ah = swami.height
        fade_start = int(ah * 0.78)
        for y in range(fade_start, ah):
            factor = max(0.0, 1.0 - (y - fade_start) / max(1, ah - fade_start))
            for x in range(swami.width):
                a = alpha.getpixel((x, y))
                if a > 0:
                    alpha.putpixel((x, y), int(a * factor))
        swami.putalpha(alpha)
        img.alpha_composite(swami, (295 - swami.width // 2, 8))

    # 3. Determine unified text slots per mode
    parts = date_str.split()
    short_date = f"{parts[0]} {parts[1]}" if len(parts) >= 2 else date_str
    clean_fest = clean_marathi_text(festival_badge or special_heading)
    sub_hook = clean_marathi_text(hook_line)

    if mode == "weekly":
        # V10.3: Weekly thumbnail MUST show date range (e.g. '25 डिसें. ते 31 डिसें.')
        if "ते" in date_str:
            top_red = date_str
        else:
            try:
                _p = date_str.split()
                _m_rev = {v: k for k, v in MARATHI_MONTHS.items()}
                _d_val = int(_p[0])
                _m_val = _m_rev.get(_p[1], 1)
                _y_val = int(_p[2]) if len(_p) >= 3 else datetime.date.today().year
                top_red = _format_weekly_range_mr(datetime.date(_y_val, _m_val, _d_val))
            except Exception:
                top_red = short_date
        mid_green = "साप्ताहिक"
        bottom_banner = "साप्ताहिक राशी-भविष्य"
        if not sub_hook:
            sub_hook = "७ दिवस १२ राशींचा वेग"
    elif mode in ("monthly", "monthly_rashi"):
        top_red = short_date if len(parts) < 3 else f"{parts[1]} {parts[2]}"
        mid_green = clean_fest[:16] if clean_fest else "मासिक विशेष"
        bottom_banner = "मासिक राशी-भविष्य"
    elif mode in ("annual_2027", "mahavideo_2027"):
        # V10.3: NO 'वर्ष' prefix — bold & bigger '२०२७' only!
        top_red = "२०२७"
        _r_clean = clean_marathi_text(special_heading)
        if any(w in _r_clean for w in ("दोन हजार", "२०२७", "2027", "वार्षिक")):
            _r_clean = ""
        if _r_clean:
            mid_green = _r_clean if "राशी" in _r_clean else f"{_r_clean} राशी"
        else:
            mid_green = clean_fest[:14] if clean_fest and "दोन हजार" not in clean_fest else "संपूर्ण वर्ष"
        bottom_banner = "वार्षिक राशी-भविष्य"
    elif mode in ("festival", "festival_auto", "margashirsha_guruvar"):
        top_red = short_date
        mid_green = clean_fest[:16] if clean_fest else "विशेष पर्व"
        bottom_banner = "विशेष राशी-भविष्य"
    else:
        # Daily Long
        top_red = short_date
        mid_green = weekday_mr
        bottom_banner = "आजचे राशी-भविष्य"
        if clean_fest and not sub_hook:
            sub_hook = clean_fest[:20]

    draw = ImageDraw.Draw(img)
    rcx = 925

    # Right top red text with thick white stroke
    _top_start = 178 if mode in ("annual_2027", "mahavideo_2027") else (96 if mode == "weekly" else 122)
    f_top = _fit_thumb_font(draw, top_red, font_path, max_w=650, start_size=_top_start)
    _draw_glow_text(
        img, (rcx, 122), top_red, f_top,
        fill=(235, 15, 15, 255),
        stroke_fill=(255, 255, 255, 255),
        stroke_width=12 if mode in ("annual_2027", "mahavideo_2027") else 9,
        glow_color=(255, 60, 40),
        glow_radius=10,
        anchor="mm",
    )

    # Right middle neon-green outlined black text (matches SUNDAY.jpeg)
    mid_y = 320 if sub_hook else 345
    f_mid = _fit_thumb_font(draw, mid_green, font_path, max_w=650, start_size=148)
    _draw_glow_text(
        img, (rcx, mid_y), mid_green, f_mid,
        fill=(0, 0, 0, 255),
        stroke_fill=(0, 245, 35, 255),
        stroke_width=10,
        glow_color=(0, 210, 30),
        glow_radius=14,
        anchor="mm",
    )

    # Optional smaller hook line right below middle text (great for Weekly!)
    if sub_hook:
        f_hook = _fit_thumb_font(draw, sub_hook, font_path, max_w=620, start_size=52)
        _draw_glow_text(
            img, (rcx, 438), sub_hook, f_hook,
            fill=(255, 232, 95, 255),
            stroke_fill=(20, 10, 0, 255),
            stroke_width=6,
            glow_color=(255, 180, 30),
            glow_radius=8,
            anchor="mm",
        )

    # Large "॥ श्री स्वामी समर्थ ॥" text with NO background pill/strip
    sw_lbl = "॥ श्री स्वामी समर्थ ॥"
    f_sw = _fit_thumb_font(draw, sw_lbl, font_path, max_w=560, start_size=58)
    _draw_glow_text(
        img, (295, 488), sw_lbl, f_sw,
        fill=(255, 230, 85, 255),
        stroke_fill=(40, 10, 0, 255),
        stroke_width=6,
        glow_color=(255, 165, 20),
        glow_radius=12,
        anchor="mm",
    )

    # Bottom full-width banner sitting cleanly on top of faded Swami bottom edge
    f_ban = _fit_thumb_font(draw, bottom_banner, font_path, max_w=1180, start_size=142)
    _draw_glow_text(
        img, (width // 2, 615), bottom_banner, f_ban,
        fill=(205, 12, 12, 255),
        stroke_fill=(255, 255, 255, 255),
        stroke_width=9,
        glow_color=(85, 180, 75),
        glow_radius=18,
        anchor="mm",
    )

    img.convert("RGB").save(str(out_png), "PNG", quality=95)


def prepare_smooth_background(raw_bg: Path, smooth_bg: Path, is_vertical: bool) -> None:
    """4-tier safe background generator: 1) Slowed MP4 BG, 2) Existing smooth_bg, 3) Thumbnail photo Ken Burns, 4) Pillow cosmic fallback."""
    width, height = (1080, 1920) if is_vertical else (1920, 1080)

    # Tier 1: Slowed MP4 background video
    if raw_bg and raw_bg.exists():
        res = subprocess.run(
            [
                FFMPEG_EXE, "-y", "-t", "90", "-i", str(raw_bg),
                "-vf",
                f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,"
                f"setpts=1.25*PTS,fade=t=in:st=0:d=1.5,fade=t=out:st=109.5:d=1.5",
                "-an",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "24",
                str(smooth_bg),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if res.returncode == 0 and smooth_bg.exists():
            return

    # Tier 2: Reuse already-built smooth_bg if present
    if smooth_bg.exists():
        return

    # Tier 3: Photo-to-Video Ken Burns slow zoom from thumbnail templates (safe empty check)
    tpl_dir = ASSETS_DIR / "thumbnail_templates"
    photo_candidates = sorted(tpl_dir.glob("*.*")) if tpl_dir.exists() else []
    if photo_candidates:
        photo_bg = random.choice(photo_candidates)
        res_p = subprocess.run(
            [
                FFMPEG_EXE, "-y", "-loop", "1", "-i", str(photo_bg), "-t", "30",
                "-vf", f"scale={width*2}:{height*2}:force_original_aspect_ratio=increase,crop={width*2}:{height*2},zoompan=z='min(zoom+0.001,1.15)':d=720:s={width}x{height}:fps=24",
                "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", str(smooth_bg),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if res_p.returncode == 0 and smooth_bg.exists():
            return

    # Tier 4: Guaranteed Pillow cosmic gradient fallback so IndexError never happens even if assets are empty
    fb_img = smooth_bg.with_name(f"{smooth_bg.stem}_cosmic_fallback.png")
    img = Image.new("RGB", (width, height), (10, 14, 38))
    draw = ImageDraw.Draw(img)
    for y in range(0, height, 8):
        t = y / max(1, height)
        r = int(10 + 26 * t)
        g = int(14 + 16 * (1.0 - abs(t - 0.5) * 2.0))
        b = int(38 + 34 * (1.0 - t))
        draw.rectangle([0, y, width, y + 8], fill=(r, g, b))
    rng = random.Random(42)
    for _ in range(90):
        sx = rng.randint(15, width - 15)
        sy = rng.randint(15, height - 15)
        sr = rng.randint(2, 4)
        draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 215, 110))
    img.save(str(fb_img), "PNG")

    subprocess.run(
        [
            FFMPEG_EXE, "-y", "-loop", "1", "-i", str(fb_img), "-t", "20",
            "-vf", f"scale={width}:{height},setsar=1,format=yuv420p",
            "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "24",
            str(smooth_bg),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


_ASSET_SERVER_URL = None


def ensure_local_asset_server() -> str:
    """Serves repo root over localhost so Remotion headless Chromium loads assets reliably."""
    global _ASSET_SERVER_URL
    if _ASSET_SERVER_URL:
        return _ASSET_SERVER_URL
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(Path(".").resolve()))
    # Silence HTTP server logs
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(Path(".").resolve()), **kwargs)
        def log_message(self, format, *args):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    _ASSET_SERVER_URL = f"http://127.0.0.1:{port}"
    return _ASSET_SERVER_URL


def mix_segment_sfx(
    voice_mp3: Path,
    out_mp3: Path,
    duration: float,
    is_intro: bool,
    rashi_idx: int,
    is_vertical: bool,
    show_cta_pill: bool,
) -> Path:
    """Mixes subtle zero-copyright SFX (temple bell, whoosh, sparkle, pop, chime) onto voice track."""
    sfx_dir = ASSETS_DIR / "sfx"
    events: list[tuple[Path, int, float]] = []
    if is_intro and (sfx_dir / "bell_swami.wav").exists():
        events.append((sfx_dir / "bell_swami.wav", 0, 0.20))

    if not events:
        return voice_mp3

    inputs = ["-i", str(voice_mp3)]
    fc_parts = ["[0:a]volume=1.0[va]"]
    mix_labels = ["[va]"]
    for i, (spath, delay_ms, vol) in enumerate(events, start=1):
        inputs.extend(["-i", str(spath)])
        lbl = f"s{i}"
        fc_parts.append(f"[{i}:a]adelay={delay_ms}|{delay_ms},volume={vol:.2f}[{lbl}]")
        mix_labels.append(f"[{lbl}]")
    fc = ";".join(fc_parts) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]"
    try:
        subprocess.run(
            [FFMPEG_EXE, "-y", *inputs, "-filter_complex", fc, "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return out_mp3
    except Exception as e:
        print(f"SFX mix note (fallback to dry voice): {e}")
        return voice_mp3


def remotion_is_available() -> bool:
    rem_dir = Path("remotion")
    return (rem_dir / "node_modules").exists() and shutil.which("npx") is not None


def _to_http_url(base_url: str, p: Path | None) -> str:
    if not p or not p.exists():
        return ""
    try:
        rel = p.resolve().relative_to(Path(".").resolve()).as_posix()
        return f"{base_url}/{rel}"
    except Exception:
        return ""


TOPIC_BADGE_LABELS = {
    "money": ("धनलाभ व गुंतवणूक", (255, 200, 45)),
    "career": ("नोकरी व करिअर", (90, 200, 255)),
    "business": ("व्यवसाय व प्रगती", (110, 235, 165)),
    "travel": ("प्रवास व परदेश योग", (140, 190, 255)),
    "education": ("शिक्षण व स्पर्धा परीक्षा", (255, 175, 95)),
    "family": ("कुटुंब व प्रेमजीवन", (255, 135, 175)),
    "health": ("आरोग्य व मानसिक शांतता", (120, 240, 180)),
    "property": ("वास्तू व वाहन खरेदी", (235, 195, 110)),
    "warning": ("विशेष सावधगिरी", (255, 115, 115)),
    "remedy": ("अचूक विशेष उपाय", (255, 215, 75)),
}



# V9.4 Narration-Synced Dynamic Topic Visuals (24 Marathi topic categories)
V94_TOPIC_SPECS = [
    ("remedy", "विशेष उपाय", "#FFE082", (42, 34, 16), ["उपाय", "अर्पण", "दान", "मंत्र", "जप", "दिवा", "बेलपत्र", "फूल"]),
    ("warning", "सावधान राहा", "#FF7043", (48, 22, 16), ["सावधान", "काळजी", "टाळा", "चूक", "धोका", "वाद", "तणाव", "रागावर"]),
    ("money", "धनलाभ योग", "#FFD54F", (42, 36, 14), ["धनलाभ", "पैसे", "पैशा", "आर्थिक", "उत्पन्न", "कमाई", "लाभ", "लक्ष्मी"]),
    ("investment", "गुंतवणूक संधी", "#A5D6A7", (18, 38, 22), ["गुंतवणूक", "शेअर", "बचत", "सोने", "मालमत्ता खरेदी"]),
    ("expense", "खर्च नियंत्रण", "#EF9A9A", (46, 20, 22), ["खर्च", "बजेट", "नुकसान", "कर्ज", "उधार"]),
    ("career", "नोकरी व प्रगती", "#64B5F6", (16, 30, 48), ["नोकरी", "करिअर", "पदोन्नती", "वरिष्ठ", "ऑफिस", "कामकाज", "प्रगती", "संधी"]),
    ("business", "व्यवसाय वृद्धी", "#81C784", (18, 38, 24), ["व्यवसाय", "व्यापार", "धंदा", "ग्राहक", "भागीदारी", "करार"]),
    ("govt", "शासकीय कामकाज", "#9FA8DA", (22, 24, 46), ["शासकीय", "सरकारी", "प्रशासन", "अधिकारी"]),
    ("court", "कायदा व निर्णय", "#B0BEC5", (28, 32, 38), ["कोर्ट", "कचेरी", "कायदेशीर", "खटला", "कागदपत्रे"]),
    ("travel", "प्रवास / परदेश", "#4DD0E1", (14, 38, 44), ["प्रवास", "परदेश", "यात्रा", "तीर्थयात्रा", "दौरा", "सहल"]),
    ("vehicle", "वाहन योग / काळजी", "#4FC3F7", (14, 34, 46), ["वाहन", "गाडी", "ड्रायव्हिंग", "वाहन चालव"]),
    ("property", "घर व मालमत्ता", "#FFB74D", (46, 30, 14), ["मालमत्ता", "जमीन", "फ्लॅट", "बांधकाम", "प्रॉपर्टी"]),
    ("home", "गृहसौख्य", "#FFCCBC", (46, 28, 22), ["घरात", "गृहसौख्य", "सजावट", "घरगुती"]),
    ("marriage", "विवाह योग", "#FFAB91", (46, 26, 20), ["विवाह", "लग्न", "मंगळ", "जोडीदार शोध", "संसार"]),
    ("love", "प्रेमसंबंध", "#F06292", (48, 18, 32), ["प्रेम", "नातेसंबंध", "प्रियकर", "प्रेयसी", "रोमँटिक"]),
    ("family", "कुटुंब सौख्य", "#F48FB1", (46, 22, 32), ["कुटुंब", "कौटुंबिक", "आई", "वडील", "मुले", "भावंड", "नातेवाईक"]),
    ("health", "आरोग्य काळजी", "#AED581", (24, 38, 18), ["आरोग्य", "तब्येत", "प्रकृती", "झोप", "आहार", "व्यायाम", "दुखणे", "पोट", "थकवा"]),
    ("peace", "मनःशांती", "#80DEEA", (14, 36, 40), ["मनःशांती", "शांती", "ध्यान", "योगा", "समाधान", "मन शांत"]),
    ("exam", "परीक्षा व स्पर्धा", "#CE93D8", (34, 20, 42), ["परीक्षा", "स्पर्धा", "निकाल", "मुलाखत", "अभ्यासक्रम"]),
    ("education", "शिक्षण यश", "#BA68C8", (32, 18, 42), ["शिक्षण", "विद्यार्थी", "अभ्यास", "कॉलेज", "शाळा", "ज्ञान"]),
    ("spiritual", "अध्यात्म व भक्ती", "#FFCC80", (46, 30, 14), ["अध्यात्म", "पूजा", "देव", "मंदिर", "भक्ती", "दर्शन", "कृपा", "आशीर्वाद"]),
    ("friendship", "मित्र व सहकार्य", "#90CAF9", (18, 30, 46), ["मित्र", "सहकारी", "मैत्री", "मदत", "सहकार्य"]),
    ("energy", "उत्साह व आत्मविश्वास", "#FFB300", (44, 30, 10), ["आत्मविश्वास", "उत्साह", "ऊर्जा", "हिंमत", "धाडस"]),
    ("luck", "भाग्यवृद्धी", "#FFE57F", (44, 38, 14), ["भाग्य", "नशीब", "शुभ अंक", "शुभ रंग", "चमत्कार"]),
]
_V94_META_MAP = {k: (lbl, hx, bg) for k, lbl, hx, bg, _ in V94_TOPIC_SPECS}


def extract_topic_timeline(narration: str, duration: float, fallback_topics: list[str] | None = None) -> list[tuple[str, float, float]]:
    """Scan Marathi narration sentences and return time-synced (topic_key, start_sec, end_sec) spans."""
    if not narration or duration < 6.0:
        return []
    import re
    raw_sents = [s.strip() for s in re.split(r"[।.!?\n]+", narration) if s.strip()]
    if not raw_sents:
        raw_sents = [narration.strip()]
    total_chars = max(1, sum(len(s) for s in raw_sents))
    spans: list[tuple[str, float, float]] = []
    cur_t = 0.0
    for s in raw_sents:
        seg_d = max(1.0, (len(s) / total_chars) * duration)
        matched_key = None
        for key, _lbl, _hx, _bg, kws in V94_TOPIC_SPECS:
            if any(kw in s for kw in kws):
                matched_key = key
                break
        if matched_key:
            end_t = min(duration, cur_t + seg_d)
            if spans and spans[-1][0] == matched_key:
                spans[-1] = (matched_key, spans[-1][1], end_t)
            else:
                spans.append((matched_key, cur_t, end_t))
        cur_t += seg_d
    # Keep spans crisp (at least 3.5s each, merge tiny flicker spans, fill gaps cleanly)
    if not spans:
        fb = [t for t in (fallback_topics or ["money", "career", "remedy"]) if t in _V94_META_MAP]
        if not fb:
            return []
        chunk = duration / len(fb)
        return [(k, round(i * chunk, 2), round((i + 1) * chunk, 2)) for i, k in enumerate(fb)]
    merged: list[tuple[str, float, float]] = []
    for k, st, en in spans:
        if en - st < 3.0 and merged:
            pk, pst, _pen = merged[-1]
            merged[-1] = (pk, pst, en)
        else:
            merged.append((k, st, en))
    # Cap at 6 clean transitions per rashi to avoid visual fatigue
    if len(merged) > 6:
        step = len(merged) / 6.0
        picked = [merged[int(i * step)] for i in range(6)]
        merged = picked
    # Ensure seamless continuous timing across the full rashi
    out: list[tuple[str, float, float]] = []
    for i, (k, _st, _en) in enumerate(merged):
        st_n = 0.8 if i == 0 else merged[i][1]
        en_n = (duration - 0.8) if i == len(merged) - 1 else merged[i + 1][1]
        if en_n > st_n + 1.0:
            out.append((k, round(st_n, 2), round(en_n, 2)))
    return out


def render_topic_spotlight_png(topic_key: str, out_png: Path, font_path: str) -> Path:
    """Fast Pillow renderer for a clean glowing V9.4 Narration-Synced Topic Spotlight card (transparent RGBA)."""
    meta = _V94_META_MAP.get(topic_key, ("विशेष संकेत", "#FFD54F", (42, 34, 16)))
    label, accent_hex, bg_rgb = meta
    w, h = 470, 96
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r_c = int(accent_hex[1:3], 16)
    g_c = int(accent_hex[3:5], 16)
    b_c = int(accent_hex[5:7], 16)
    # Soft outer shadow + dark royal pill + crisp accent border
    draw.rounded_rectangle((4, 6, w - 4, h - 4), radius=24, fill=(bg_rgb[0], bg_rgb[1], bg_rgb[2], 232), outline=(r_c, g_c, b_c, 255), width=4)
    # Left glowing icon medallion with real topic icon PNG (V9.5)
    cx, cy, rad = 52, h // 2, 28
    draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(r_c, g_c, b_c, 45), outline=(r_c, g_c, b_c, 235), width=3)
    icon_png = ASSETS_DIR / "topic_icons" / f"{topic_key}.png"
    if icon_png.exists():
        try:
            ic = Image.open(icon_png).convert("RGBA").resize((40, 40), Image.Resampling.LANCZOS)
            img.alpha_composite(ic, (cx - 20, cy - 20))
        except Exception:
            draw.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(r_c, g_c, b_c, 255))
    else:
        draw.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(r_c, g_c, b_c, 255))
    # Devanagari text label
    try:
        sub_font = ImageFont.truetype(font_path, 20)
        lbl_font = ImageFont.truetype(font_path, 34)
    except Exception:
        sub_font = ImageFont.load_default()
        lbl_font = ImageFont.load_default()
    draw.text((98, 16), "सध्याचा मुख्य विषय", font=sub_font, fill=(r_c, g_c, b_c, 235))
    draw.text((98, 42), label, font=lbl_font, fill=(255, 255, 255, 255))
    img.save(out_png, "PNG")
    return out_png


def build_topic_visual_png(topics: list[str], out_png: Path, font_path: str) -> Path:
    """Renders clean golden-bordered topic motion-style visual badge when deity photo is omitted in series videos."""
    w, h = 540, 540
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = w // 2, h // 2
    draw.ellipse([cx - 215, cy - 215, cx + 215, cy + 215], fill=(12, 18, 44, 215), outline=(235, 185, 65, 245), width=6)
    draw.ellipse([cx - 182, cy - 182, cx + 182, cy + 182], outline=(255, 225, 120, 160), width=3)

    active = [t for t in (topics or []) if t in TOPIC_BADGE_LABELS][:3] or ["money", "career", "remedy"]
    f_hdr = ImageFont.truetype(font_path, 38) if font_path else ImageFont.load_default()
    f_item = ImageFont.truetype(font_path, 32) if font_path else ImageFont.load_default()

    hdr = "विशेष संकेत"
    htw = draw.textlength(hdr, font=f_hdr)
    draw.text((cx - htw / 2, 95), hdr, fill=(255, 222, 110, 255), font=f_hdr)

    py = 168
    for tk in active:
        lbl, col = TOPIC_BADGE_LABELS[tk]
        draw.rounded_rectangle([65, py, w - 65, py + 68], radius=20, fill=(22, 30, 68, 235), outline=(*col, 235), width=3)
        tw = draw.textlength(lbl, font=f_item)
        draw.text((cx - tw / 2, py + 15), lbl, fill=(255, 255, 255, 255), font=f_item)
        py += 86

    img.save(str(out_png), "PNG")
    return out_png


def render_ticker_strip_remotion(
    ticker_text: str,
    swami_img: Path | None,
    out_webm: Path,
) -> Path | None:
    """Renders one lightweight seamless-looping Remotion animated bottom ticker bar (1920x84 transparent WebM)."""
    if not remotion_is_available():
        return None
    try:
        base_url = ensure_local_asset_server()
        props_file = out_webm.with_suffix(".ticker.props.json")
        props = {
            "tickerText": ticker_text,
            "swamiUrl": _to_http_url(base_url, swami_img),
        }
        props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
        subprocess.run(
            [
                "npx", "remotion", "render",
                "src/index.ts", "TickerStrip", str(out_webm.resolve()),
                f"--props={props_file.resolve()}",
                "--frames=0-719",
                "--image-format=png", "--pixel-format=yuva420p", "--codec=vp8",
                "--concurrency=2", "--log=error",
            ],
            cwd="remotion",
            check=True,
        )
        if out_webm.exists() and out_webm.stat().st_size > 10_000:
            print(f"Remotion TickerStrip ready: {out_webm.name}")
            return out_webm
    except Exception as e:
        print(f"Remotion TickerStrip skipped: {e}")
    return None


def build_segment_video_remotion(
    smooth_bg: Path,
    deity_png: Path | None,
    chakra_png: Path,
    zodiac_png: Path | None,
    swami_img: Path | None,
    part: dict,
    rashi_label: str,
    audio_path: Path,
    duration: float,
    out_mp4: Path,
    is_vertical: bool,
    is_intro: bool,
    show_cta_pill: bool,
    font_path: str = "",
    effective_mode: str = "long",
    is_dedicated_single_rashi: bool = False,
    related_photo: Path | None = None,
    ticker_webm: Path | None = None,
    festival_name_hint: str = "",
) -> bool:
    """Renders Remotion motion graphics (full Short or 7s transparent UI overlay + FFmpeg continuous BG)."""
    if not remotion_is_available():
        return False
    try:
        base_url = ensure_local_asset_server()
        rashi_idx = 0 if effective_mode == "margashirsha_guruvar" else int(part.get("rashi_index", 0))
        props_file = out_mp4.with_suffix(".props.json")

        if is_vertical:
            n_frames = min(1080, max(24, int(round(duration * 24))))
            props = {
                "bgVideoUrl": _to_http_url(base_url, smooth_bg),
                "chakraUrl": _to_http_url(base_url, chakra_png),
                "deityUrl": _to_http_url(base_url, deity_png) if (effective_mode == "short_afternoon" and not zodiac_png) else "",
                "zodiacUrl": _to_http_url(base_url, zodiac_png),
                "swamiUrl": _to_http_url(base_url, swami_img) if (effective_mode == "short_morning" and rashi_idx == 0) else "",
                "relatedPhotoUrl": _to_http_url(base_url, related_photo),
                "rashiLabel": rashi_label,
                "heading": clean_marathi_text(part.get("heading", "")),
                "highlights": [clean_marathi_text(h) for h in part.get("highlights", [])[:3]],
                "narration": sanitize_marathi_narration(part.get("narration", "")),
                "topics": part.get("topics") or (["warning"] if effective_mode == "short_afternoon" else ["luck"]),
                "isHook": (rashi_idx == 0),
                "showCta": True,
            }
            props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
            rem_silent = out_mp4.with_suffix(".rem.mp4")
            subprocess.run(
                [
                    "npx", "remotion", "render",
                    "src/index.ts", "ShortEnergetic", str(rem_silent.resolve()),
                    f"--props={props_file.resolve()}",
                    f"--frames=0-{n_frames - 1}",
                    "--concurrency=2", "--log=error",
                ],
                cwd="remotion",
                check=True,
            )
            subprocess.run(
                [
                    FFMPEG_EXE, "-y", "-i", str(rem_silent), "-i", str(audio_path),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{duration:.2f}", str(out_mp4),
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            rem_silent.unlink(missing_ok=True)
            return True

        # Landscape Long/Weekly/Monthly/Guruvar: render transparent Remotion UI overlay
        # with dynamic duration awareness so text/cards stagger naturally across the segment
        ui_frames = min(240, max(48, int(round(duration * 24))))
        seg_topics = part.get("topics") or (["money", "career", "remedy"] if rashi_idx >= 1 else ["money", "remedy"])
        is_festival_mode = effective_mode in ("festival", "festival_auto", "margashirsha_guruvar")
        v94_timeline = extract_topic_timeline(part.get("narration", ""), duration, seg_topics) if (rashi_idx >= 1 and not is_festival_mode and not is_vertical) else []
        props = {
            "bgVideoUrl": "",
            "chakraUrl": "",
            "deityUrl": "",
            "zodiacUrl": _to_http_url(base_url, zodiac_png),
            "swamiUrl": _to_http_url(base_url, swami_img),
            "relatedPhotoUrl": _to_http_url(base_url, related_photo),
            "rashiIndex": rashi_idx,
            "rashiLabel": rashi_label,
            "heading": clean_marathi_text(part.get("heading", "")),
            "highlights": [clean_marathi_text(h) for h in part.get("highlights", [])[:3]],
            "topics": seg_topics,
            "scores": part.get("scores", {"health": 82, "wealth": 88, "love": 80}),
            "luckyColorName": clean_marathi_text(part.get("lucky_color_name", "पिवळा")),
            "luckyColorHex": part.get("lucky_color_hex", "#FFD54F"),
            "luckyNumber": clean_marathi_text(str(part.get("lucky_number", "९"))),
            "isIntro": is_intro,
            "showCta": show_cta_pill,
            "hideTopBar": bool(effective_mode in ("margashirsha_guruvar", "monthly", "monthly_rashi", "annual_2027", "mahavideo_2027")),
            "isDedicatedSingleRashi": bool(is_dedicated_single_rashi or effective_mode == "margashirsha_guruvar"),
            "hideTopicBadges": False,
            "topicIconBaseUrl": "",
            "durationSec": round(duration, 2),
        }
        if is_festival_mode:
            comp_id = "FestivalSpecial"
            props = {
                "bgVideoUrl": "",
                "chakraUrl": _to_http_url(base_url, chakra_png),
                "deityUrl": "",
                "zodiacUrl": _to_http_url(base_url, zodiac_png),
                "swamiUrl": _to_http_url(base_url, swami_img),
                "relatedPhotoUrl": _to_http_url(base_url, related_photo),
                "festivalName": clean_marathi_text(part.get("festival_name") or festival_name_hint or "विशेष सण मार्गदर्शन"),
                "rashiIndex": rashi_idx,
                "rashiLabel": rashi_label,
                "heading": clean_marathi_text(part.get("heading", "")),
                "highlights": [clean_marathi_text(h) for h in part.get("highlights", [])[:3]],
                "topics": seg_topics,
                "isIntro": is_intro,
                "isMuhurat": (str(part.get("id", "")).lower() == "panchang"),
            }
        else:
            comp_id = "RashiSegment"
        props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
        ui_webm = out_mp4.with_suffix(".ui.webm")
        subprocess.run(
            [
                "npx", "remotion", "render",
                "src/index.ts", comp_id, str(ui_webm.resolve()),
                f"--props={props_file.resolve()}",
                f"--frames=0-{ui_frames - 1}",
                "--image-format=png", "--pixel-format=yuva420p", "--codec=vp8",
                "--concurrency=2", "--log=error",
            ],
            cwd="remotion",
            check=True,
        )
        hold_sec = max(0.0, duration - (ui_frames / 24.0))
        fade_out_st = max(0.8, duration - 0.8)
        has_deity = bool(deity_png and deity_png.exists())
        if has_deity:
            right_visual = deity_png
        else:
            right_visual = out_mp4.with_suffix(".topic.png")
            build_topic_visual_png(seg_topics, right_visual, font_path)

        inputs = [
            "-stream_loop", "-1", "-i", str(smooth_bg),
            "-loop", "1", "-i", str(chakra_png),
            "-loop", "1", "-i", str(right_visual),
            "-c:v", "libvpx", "-i", str(ui_webm),
        ]
        has_ticker = bool(ticker_webm and ticker_webm.exists())
        if has_ticker:
            inputs.extend(["-stream_loop", "-1", "-c:v", "libvpx", "-i", str(ticker_webm)])
            next_idx = 5
        else:
            next_idx = 4
        # V10.4.1 Fix: Disable FFmpeg overlay=463:380 duplicate "सध्याचा मुख्य विषय" pill
        # that overlapped Remotion TopicBadgesRow (x=508, y=342-410). Remotion renders
        # TopicBadgesRow + collision-free TopicShowcaseCard cleanly.
        v94_overlays: list[tuple[int, float, float]] = []
        audio_map_idx = next_idx
        if has_deity:
            _dx, _dy, _cx, _cy = _compute_deity_chakra_geometry(right_visual, deity_h=820, chk_size=760, right_pad=40)
            right_layer_fc = f"[2:v]scale=-1:820[deity];[bg1][deity]overlay=x={_dx}:y={_dy}[bg2];"
            chk_overlay_expr = f"overlay={_cx}:{_cy}"
        else:
            right_layer_fc = "[2:v]scale=500:500,format=rgba,fade=t=in:st=0.4:d=0.5:alpha=1[tpv];[bg1][tpv]overlay=W-w-90:160[bg2];"
            chk_overlay_expr = "overlay=W-w+40:30"
        spot_fc_parts: list[str] = []
        cur_label = "bg3"
        if has_ticker:
            base_tail = "[bg2][ui]overlay=0:0[bg3];"
        else:
            base_tail = "[bg2][ui]overlay=0:0[bg3];"
        for ov_i, (in_idx, t_st, t_en) in enumerate(v94_overlays):
            nxt_label = f"bg3s{ov_i}"
            fi_st = f"{t_st:.2f}"
            fo_st = f"{max(t_st + 0.3, t_en - 0.35):.2f}"
            spot_fc_parts.append(
                f"[{in_idx}:v]format=rgba,fade=t=in:st={fi_st}:d=0.35:alpha=1,"
                f"fade=t=out:st={fo_st}:d=0.35:alpha=1[sp{ov_i}];"
                f"[{cur_label}][sp{ov_i}]overlay=463:380:enable='between(t,{t_st:.2f},{t_en:.2f})'[{nxt_label}];"
            )
            cur_label = nxt_label
        if has_ticker:
            tail_fc = base_tail + "".join(spot_fc_parts) + f"[4:v]format=yuva420p[tkr];[{cur_label}][tkr]overlay=0:H-h[vout]"
        else:
            tail_fc = base_tail + "".join(spot_fc_parts) + f"[{cur_label}]null[vout]"
        fc = (
            "[1:v]scale=760:760,rotate=2*PI*t/22:c=none:ow=760:oh=760[chk];"
            f"[0:v][chk]{chk_overlay_expr}[bg1];"
            f"{right_layer_fc}"
            f"[3:v]format=yuva420p,tpad=stop_mode=clone:stop_duration={hold_sec:.2f},"
            f"fade=t=out:st={fade_out_st:.2f}:d=0.6:alpha=1[ui];"
            f"{tail_fc}"
        )
        subprocess.run(
            [
                FFMPEG_EXE, "-y", *inputs, "-i", str(audio_path),
                "-filter_complex", fc, "-map", "[vout]", "-map", f"{audio_map_idx}:a",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22", "-threads", "0", "-r", "24",
                "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p",
                "-t", f"{duration:.2f}", str(out_mp4),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        ui_webm.unlink(missing_ok=True)
        return True
    except Exception as e:
        print(f"Remotion segment fallback to Python/FFmpeg: {e}")
        return False


def build_zodiac_plate_png(
    zodiac_png: Path,
    rashi_label: str,
    out_png: Path,
    font_path: str,
) -> Path:
    """Renders larger crisp dark-navy circular backdrop + gold ring + larger logo + bold 64px Rashi name pill."""
    size = 700
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx, cy, rad = 350, 285, 255
    draw.ellipse(
        [cx - rad, cy - rad, cx + rad, cy + rad],
        fill=(10, 14, 35, 225),
        outline=(235, 185, 65, 250),
        width=7,
    )

    with Image.open(zodiac_png) as zim:
        zim = zim.convert("RGBA")
        zbbox = zim.getbbox()
        if zbbox:
            zim = zim.crop(zbbox)
        zim.thumbnail((415, 415), Image.Resampling.LANCZOS)
        zx = cx - zim.width // 2
        zy = cy - zim.height // 2 - 10
        img.paste(zim, (zx, zy), zim)

    if rashi_label:
        font_r = ImageFont.truetype(font_path, 64) if font_path else ImageFont.load_default()
        tw = draw.textlength(rashi_label, font=font_r)
        pw = max(410, int(tw) + 96)
        px0 = cx - pw // 2
        px1 = cx + pw // 2
        py0, py1 = 505, 618
        draw.rounded_rectangle(
            [px0, py0, px1, py1],
            radius=30,
            fill=(10, 14, 35, 245),
            outline=(235, 185, 65, 255),
            width=5,
        )
        bbox = draw.textbbox((0, 0), rashi_label, font=font_r)
        th = bbox[3] - bbox[1]
        ty = py0 + (py1 - py0 - th) // 2 - bbox[1]
        draw.text((cx - tw // 2, ty), rashi_label, fill=(255, 228, 120, 255), font=font_r)

    img.save(str(out_png), "PNG")
    return out_png


def build_swami_intro_plate_png(
    swami_img_path: Path | None,
    out_png: Path,
    font_path: str,
) -> Path:
    """Renders gold-framed Swami Samarth intro visual + 'कमेंटमध्ये श्री स्वामी समर्थ लिहा' CTA badge."""
    size = 700
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = 350

    if swami_img_path and swami_img_path.exists():
        with Image.open(swami_img_path) as sim:
            sim = sim.convert("RGBA")
            sim.thumbnail((490, 500), Image.Resampling.LANCZOS)
            sx = cx - sim.width // 2
            sy = 265 - sim.height // 2
            img.paste(sim, (sx, sy), sim)
        py0, py1 = 530, 638
    else:
        py0, py1 = 275, 405

    cta_txt = "कमेंटमध्ये श्री स्वामी समर्थ लिहा"
    font_c = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default()
    tw = draw.textlength(cta_txt, font=font_c)
    pw = max(560, int(tw) + 72)
    draw.rounded_rectangle(
        [cx - pw // 2, py0, cx + pw // 2, py1],
        radius=28,
        fill=(180, 55, 10, 245),
        outline=(255, 215, 85, 255),
        width=5,
    )
    bbox = draw.textbbox((0, 0), cta_txt, font=font_c)
    th = bbox[3] - bbox[1]
    ty = py0 + (py1 - py0 - th) // 2 - bbox[1]
    draw.text((cx - tw // 2, ty), cta_txt, fill=(255, 245, 210, 255), font=font_c)

    img.save(str(out_png), "PNG")
    return out_png


def build_segment_video(
    smooth_bg: Path,
    deity_png: Path | None,
    chakra_png: Path,
    zodiac_png: Path | None,
    card_layers: list[Path],
    card_pos: tuple[int, int],
    audio_path: Path,
    duration: float,
    out_mp4: Path,
    is_vertical: bool,
    show_cta_pill: bool = False,
    rashi_label: str = "",
    font_path: str = "",
    swami_intro_img: Path | None = None,
    is_intro: bool = False,
    topics: list[str] | None = None,
) -> None:
    has_deity = bool(deity_png and deity_png.exists())
    if has_deity:
        right_img = deity_png
    else:
        right_img = out_mp4.with_suffix(".topic_fb.png")
        build_topic_visual_png(topics or [], right_img, font_path)

    inputs = [
        "-stream_loop", "-1", "-i", str(smooth_bg),
        "-loop", "1", "-i", str(chakra_png),
        "-loop", "1", "-i", str(right_img),
    ]
    next_idx = 3
    ox, oy = card_pos

    if is_vertical:
        fc = (
            "[1:v]scale=520:520,rotate=2*PI*t/22:c=none:ow=520:oh=520[chk];"
            "[0:v][chk]overlay=(W-w)/2:20[bg1];"
            "[2:v]scale=-1:410[deity];"
            "[bg1][deity]overlay=(W-w)/2:65[bg2];"
        )
    elif has_deity:
        _dx, _dy, _cx, _cy = _compute_deity_chakra_geometry(right_img, deity_h=820, chk_size=760, right_pad=40)
        fc = (
            "[1:v]scale=760:760,rotate=2*PI*t/22:c=none:ow=760:oh=760[chk];"
            f"[0:v][chk]overlay={_cx}:{_cy}[bg1];"
            "[2:v]scale=-1:820[deity];"
            f"[bg1][deity]overlay=x={_dx}:y={_dy}[bg2];"
        )
    else:
        fc = (
            "[1:v]scale=760:760,rotate=2*PI*t/22:c=none:ow=760:oh=760[chk];"
            "[0:v][chk]overlay=W-w+40:30[bg1];"
            "[2:v]scale=500:500,format=rgba,fade=t=in:st=0.4:d=0.5:alpha=1[tpv];"
            "[bg1][tpv]overlay=W-w-90:160[bg2];"
        )
    last_v = "bg2"

    # 1. Zodiac Icon enters FIRST (0.0s) with true Zoom-In (0.25 -> 1.0 over 1.1s), large final size, & Fade-Out (0.8s)
    plate_file = None
    if zodiac_png and zodiac_png.exists():
        plate_file = out_mp4.with_suffix(".zodiac.png")
        build_zodiac_plate_png(zodiac_png, rashi_label, plate_file, font_path)
    elif is_intro:
        plate_file = out_mp4.with_suffix(".swami.png")
        build_swami_intro_plate_png(swami_intro_img, plate_file, font_path)

    if plate_file and plate_file.exists():
        z_idx = next_idx
        next_idx += 1
        inputs.extend(["-loop", "1", "-i", str(plate_file)])
        fade_out_z = max(0.9, duration - 0.9)
        if is_vertical:
            fc += (
                f"[{z_idx}:v]scale=w=-2:h='trunc(460*min(0.25+0.75*(t/1.1),1.0)/2)*2':eval=frame,"
                f"pad=640:480:(ow-iw)/2:(oh-ih)/2:color=0x00000000:eval=frame,format=rgba,"
                f"fade=t=in:st=0:d=0.45:alpha=1,fade=t=out:st={fade_out_z:.2f}:d=0.8:alpha=1[zod];"
                f"[{last_v}][zod]overlay=(W-w)/2:465+(460-h)/2[bgz];"
            )
        else:
            fc += (
                f"[{z_idx}:v]scale=w=-2:h='trunc(570*min(0.25+0.75*(t/1.1),1.0)/2)*2':eval=frame,"
                f"pad=760:590:(ow-iw)/2:(oh-ih)/2:color=0x00000000:eval=frame,format=rgba,"
                f"fade=t=in:st=0:d=0.45:alpha=1,fade=t=out:st={fade_out_z:.2f}:d=0.8:alpha=1[zod];"
                f"[{last_v}][zod]overlay=620-w/2:292-h/2[bgz];"
            )
        last_v = "bgz"

    # 2. Compact Staggered Card Layers: bg (0.7s) -> title (1.2s) -> lines (1.8s, 3.1s, 4.4s)
    card_fade_out = max(0.8, duration - 0.8)
    step_span = min(max(1.4, duration * 0.16), 9.0)
    layer_starts = [0.6, 1.2, 1.2 + step_span * 0.7, 1.2 + step_span * 1.7, 1.2 + step_span * 2.7]
    for l_i, l_path in enumerate(card_layers):
        in_idx = next_idx
        next_idx += 1
        inputs.extend(["-loop", "1", "-i", str(l_path)])
        st = min(layer_starts[min(l_i, len(layer_starts) - 1)], max(0.2, duration - 1.5))
        fade_d = 0.40
        out_label = f"bgl{l_i}"
        fc += (
            f"[{in_idx}:v]format=rgba,"
            f"fade=t=in:st={st:.2f}:d={fade_d:.2f}:alpha=1,"
            f"fade=t=out:st={card_fade_out:.2f}:d=0.6:alpha=1[cl{l_i}];"
            f"[{last_v}][cl{l_i}]overlay={ox}:{oy}:enable='gte(t,{st:.2f})'[{out_label}];"
        )
        last_v = out_label

    # 3. Optional Animated CTA Pill GIF (Mid-Video CTA & Extro)
    if show_cta_pill and CTA_PILL_GIF.exists():
        c_idx = next_idx
        next_idx += 1
        inputs.extend(["-ignore_loop", "0", "-i", str(CTA_PILL_GIF)])
        cta_st = min(2.0, max(0.4, duration * 0.2))
        if is_vertical:
            fc += (
                f"[{c_idx}:v]scale=720:-1,format=rgba,"
                f"fade=t=in:st={cta_st:.2f}:d=0.4:alpha=1,fade=t=out:st={card_fade_out:.2f}:d=0.5:alpha=1[cta];"
                f"[{last_v}][cta]overlay=(W-w)/2:1365:enable='gte(t,{cta_st:.2f})'[vout]"
            )
        else:
            fc += (
                f"[{c_idx}:v]scale=660:-1,format=rgba,"
                f"fade=t=in:st={cta_st:.2f}:d=0.4:alpha=1,fade=t=out:st={card_fade_out:.2f}:d=0.5:alpha=1[cta];"
                f"[{last_v}][cta]overlay=(W-w)/2:H-h-48:enable='gte(t,{cta_st:.2f})'[vout]"
            )
    else:
        fc += f"[{last_v}]null[vout]"

    audio_idx = next_idx
    cmd = [
        FFMPEG_EXE, "-y",
        *inputs,
        "-i", str(audio_path),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-threads", "0", "-r", "24",
        "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p",
        "-t", f"{duration:.2f}", "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def assemble_with_music(segment_videos: list[Path], music_mp3: Path | None, out_mp4: Path) -> None:
    concat_file = out_mp4.parent / "concat.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for seg in segment_videos:
            f.write(f"file '{seg.resolve()}'\n")

    raw_concat = out_mp4.parent / "raw_concat.mp4"
    subprocess.run(
        [FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(raw_concat)],
        check=True,
    )

    if music_mp3 and music_mp3.exists():
        bgm_vol = round(random.uniform(0.05, 0.08), 3)
        print(f"Mixing BGM: {music_mp3.name} at volume {bgm_vol*100:.1f}% (target 5-8%)")
        subprocess.run(
            [
                FFMPEG_EXE, "-y",
                "-i", str(raw_concat),
                "-stream_loop", "-1", "-i", str(music_mp3),
                "-filter_complex", f"[1:a]volume={bgm_vol:.3f}[bgm];[0:a][bgm]amix=inputs=2:duration=first:normalize=0[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", str(out_mp4),
            ],
            check=True,
        )
    else:
        shutil.move(str(raw_concat), str(out_mp4))

    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(out_mp4)],
            capture_output=True, text=True, check=True,
        )
        final_dur = float(probe.stdout.strip() or 0)
        print(f"Final assembled video duration verified: {final_dur:.1f}s ({out_mp4.name})")
    except Exception as e:
        print(f"Duration verification skipped: {e}")


def compute_publish_at_utc(hour_ist: int | None, minute_ist: int) -> str | None:
    if hour_ist is None:
        return None
    now_ist = datetime.datetime.now(IST)
    scheduled_ist = now_ist.replace(hour=hour_ist, minute=minute_ist, second=0, microsecond=0)
    if scheduled_ist <= now_ist + datetime.timedelta(minutes=5):
        return None
    return scheduled_ist.astimezone(pytz.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def upload_to_youtube(
    video_path: Path,
    thumb_path: Path | None,
    title: str,
    description: str,
    tags: list[str],
    publish_at_utc: str | None = None,
) -> str:
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds)

    status_body = {"privacyStatus": "private" if publish_at_utc else "public", "selfDeclaredMadeForKids": False}
    if publish_at_utc:
        status_body["publishAt"] = publish_at_utc

    body = {
        "snippet": {
            "title": smart_truncate_title(title, 98),
            "description": description,
            "tags": tags[:15],
            "categoryId": "22",
            "defaultLanguage": "mr",
        },
        "status": status_body,
    }

    media = MediaFileUpload(str(video_path), chunksize=4 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()

    video_id = resp["id"]
    if thumb_path and thumb_path.exists():
        yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb_path))).execute()
    return video_id



def send_telegram_alert(message: str) -> None:
    """Sends a status or error notification to Telegram if secrets are configured."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    try:
        import urllib.request
        import urllib.parse
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
        print("Telegram alert sent.")
    except Exception as exc:
        print(f"Telegram alert skipped/failed: {exc}")



def send_telegram_photo(photo_path: Path, caption: str) -> None:
    """Sends a PNG/JPEG image with caption to Telegram using multipart/form-data."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram photo skipped (missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID).")
        return
    import urllib.request
    import uuid
    boundary = uuid.uuid4().hex
    parts = []
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{chat_id}\r\n".encode("utf-8"))
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n".encode("utf-8"))
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{photo_path.name}\"\r\nContent-Type: image/png\r\n\r\n".encode("utf-8")
        + photo_path.read_bytes()
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        resp.read()
    print("Telegram photo sent.")


def get_latest_weekly_video_url() -> str:
    """Returns the latest Weekly Rashibhavishya video short URL (https://youtu.be/...) for Suvichar promotion."""
    try:
        creds = Credentials(
            token=None,
            refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.environ["YOUTUBE_CLIENT_ID"],
            client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
            scopes=["https://www.googleapis.com/auth/youtube.readonly"],
        )
        yt = build("youtube", "v3", credentials=creds)
        ch = yt.channels().list(part="contentDetails", mine=True).execute()
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=30).execute()
        for item in pl.get("items", []):
            title = item["snippet"]["title"]
            if "साप्ताहिक" in title and "#shorts" not in title.lower():
                vid = item["snippet"]["resourceId"]["videoId"]
                return f"https://youtu.be/{vid}"
    except Exception as e:
        print(f"Latest weekly video lookup note: {e}")
    return get_latest_long_video_url()


def get_latest_long_video_url() -> str:
    """Returns the latest published/scheduled Long video URL from the user's YouTube channel."""
    try:
        creds = Credentials(
            token=None,
            refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.environ["YOUTUBE_CLIENT_ID"],
            client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
            scopes=["https://www.googleapis.com/auth/youtube.readonly"],
        )
        yt = build("youtube", "v3", credentials=creds)
        ch = yt.channels().list(part="contentDetails", mine=True).execute()
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=10).execute()
        for item in pl.get("items", []):
            title = item["snippet"]["title"]
            if "#shorts" not in title.lower():
                vid = item["snippet"]["resourceId"]["videoId"]
                return f"https://www.youtube.com/watch?v={vid}"
    except Exception as e:
        print(f"Latest video lookup note: {e}")
    return "https://www.youtube.com/channel/UCJkinxDRxXC-fgwaF3gwdjw"


def render_suvichar_post_image(suvichar_text: str, deity_png: Path, out_png: Path, font_path: str) -> None:
    """Renders 1080x1080 square Marathi Suvichar card matching user's orange/slate reference style."""
    size = 1080
    orange = (244, 123, 43, 255)
    slate = (70, 77, 83, 255)
    img = Image.new("RGBA", (size, size), orange)
    draw = ImageDraw.Draw(img)

    # Dark slate rounded inner card
    draw.rounded_rectangle([72, 72, size - 72, size - 95], radius=58, fill=slate)

    # Weekday deity PNG at top-left
    if deity_png.exists():
        deity = Image.open(deity_png).convert("RGBA")
        db = deity.getbbox()
        if db:
            deity = deity.crop(db)
        deity.thumbnail((270, 270), Image.Resampling.LANCZOS)
        img.alpha_composite(deity, (95, 76))

    # Header right: भाग्यचक्र (white + black outline) & आजचा सुविचार (orange + black outline)
    f_brand = ImageFont.truetype(font_path, 112) if font_path else ImageFont.load_default()
    f_sub = ImageFont.truetype(font_path, 76) if font_path else ImageFont.load_default()
    draw.text((395, 76), "भाग्यचक्र", fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0, 255), font=f_brand)
    draw.text((390, 206), "आजचा सुविचार", fill=(244, 95, 30, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255), font=f_sub)

    # White horizontal divider line
    draw.line([(72, 342), (size - 72, 342)], fill=(255, 255, 255, 255), width=5)

    # Centered Marathi Suvichar quote
    clean_q = clean_marathi_text(suvichar_text).strip("\"'\u201c\u201d ")
    quoted = f"“{clean_q}”"
    f_quote = ImageFont.truetype(font_path, 58) if font_path else ImageFont.load_default()
    lines = wrap_text(draw, quoted, f_quote, size - 210)[:6]
    total_h = len(lines) * 86
    cy = 365 + max(20, (570 - total_h) // 2)
    for line in lines:
        draw.text((112, cy), line, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(15, 18, 22, 255), font=f_quote)
        cy += 86

    # Render color emojis cleanly below/beside the quote if NotoColorEmoji is installed
    emoji_font_path = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
    if os.path.exists(emoji_font_path):
        try:
            ef = ImageFont.truetype(emoji_font_path, 109)
            em_canvas = Image.new("RGBA", (520, 160), (0, 0, 0, 0))
            ed = ImageDraw.Draw(em_canvas)
            ed.text((10, 10), "✨ 🙏", font=ef, embedded_color=True)
            eb = em_canvas.getbbox()
            if eb:
                em_crop = em_canvas.crop(eb)
                em_crop.thumbnail((220, 72), Image.Resampling.LANCZOS)
                img.alpha_composite(em_crop, (115, min(cy + 14, size - 190)))
        except Exception:
            pass

    # Bottom orange CTA bar with white glow + bold black text
    f_cta = ImageFont.truetype(font_path, 50) if font_path else ImageFont.load_default()
    cta_txt = "please like, share & Subscribe"
    try:
        f_eng = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 50)
    except Exception:
        f_eng = f_cta
    tw = draw.textlength(cta_txt, font=f_eng)
    tx = (size - tw) / 2
    draw.text((tx, size - 78), cta_txt, fill=(10, 10, 10, 255), stroke_width=4, stroke_fill=(255, 235, 210, 255), font=f_eng)

    img.convert("RGB").save(str(out_png), "PNG", quality=95)


def build_1liner_short_video(
    raw_bg: Path,
    chakra_png: Path,
    date_str: str,
    lines_data: list[dict],
    seg_durations: list[float],
    audio_files: list[Path],
    music_mp3: Path | None,
    out_mp4: Path,
    font_path: str,
) -> None:
    """Renders 1080x1920 1-liner 12-Rashi Short matching user's Photo 1 layout with line-by-line reveal."""
    work_dir = out_mp4.parent
    smooth_bg = work_dir / "bg_1liner.mp4"
    prepare_smooth_background(raw_bg, smooth_bg, is_vertical=True)

    # Try Remotion OneLinerShort first (animated glowing Swami, chakra, staggered cards & CTA)
    if remotion_is_available():
        try:
            base_url = ensure_local_asset_server()
            sw_img = pick_swami_image()
            parts = date_str.split()
            day_num = parts[0] if parts else "1"
            mon_yr = f"{parts[1]} {parts[2]}" if len(parts) >= 3 else date_str
            aconcat = work_dir / "1liner_aconcat.txt"
            with open(aconcat, "w", encoding="utf-8") as af:
                for ap in audio_files:
                    af.write(f"file '{ap.resolve()}'\n")
            voice_mp3 = work_dir / "1liner_voice.mp3"
            subprocess.run([FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0", "-i", str(aconcat), "-c:a", "libmp3lame", "-b:a", "192k", str(voice_mp3)], check=True)
            total_dur = sum(seg_durations)
            st_times = []
            cur_t = seg_durations[0]
            for i in range(min(12, len(lines_data))):
                st_times.append(round(cur_t, 2))
                cur_t += seg_durations[1 + i] if (1 + i) < len(seg_durations) else 3.0
            n_frames = max(48, int(round(total_dur * 24)))
            props = {
                "bgVideoUrl": _to_http_url(base_url, smooth_bg),
                "chakraUrl": _to_http_url(base_url, chakra_png),
                "swamiUrl": _to_http_url(base_url, sw_img),
                "dayNum": day_num,
                "monthYear": mon_yr,
                "lines": [{"rashi": clean_marathi_text(it.get("rashi", "")), "text": clean_marathi_text(it.get("text", ""))} for it in lines_data[:12]],
                "startTimes": st_times,
            }
            props_file = work_dir / "1liner.props.json"
            props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
            rem_silent = work_dir / "1liner_rem.mp4"
            subprocess.run(
                [
                    "npx", "remotion", "render",
                    "src/index.ts", "OneLinerShort", str(rem_silent.resolve()),
                    f"--props={props_file.resolve()}",
                    f"--frames=0-{n_frames - 1}",
                    "--concurrency=2", "--log=error",
                ],
                cwd="remotion",
                check=True,
            )
            raw_vid = work_dir / "1liner_raw.mp4"
            subprocess.run(
                [FFMPEG_EXE, "-y", "-i", str(rem_silent), "-i", str(voice_mp3), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total_dur:.2f}", str(raw_vid)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            rem_silent.unlink(missing_ok=True)
            assemble_with_music([raw_vid], music_mp3, out_mp4)
            return
        except Exception as e:
            print(f"Remotion OneLinerShort fallback to FFmpeg/Pillow: {e}")

    # Render static header overlay (calendar date badge + भाग्यचक्र आजचे राशीभविष्य)
    hdr = Image.new("RGBA", (1080, 380), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hdr)
    parts = date_str.split()
    day_num = parts[0] if parts else "1"
    mon_yr = f"{parts[1]} {parts[2]}" if len(parts) >= 3 else date_str

    # Calendar box top-left
    hd.rounded_rectangle([38, 42, 200, 225], radius=16, fill=(245, 245, 245, 255), outline=(180, 180, 180, 255), width=3)
    hd.rounded_rectangle([38, 42, 200, 82], radius=12, fill=(205, 25, 25, 255))
    f_day = ImageFont.truetype(font_path, 76) if font_path else ImageFont.load_default()
    f_mon = ImageFont.truetype(font_path, 22) if font_path else ImageFont.load_default()
    hd.text((119 - hd.textlength(day_num, font=f_day) / 2, 86), day_num, fill=(20, 20, 20, 255), font=f_day)
    hd.text((119 - hd.textlength(mon_yr, font=f_mon) / 2, 182), mon_yr, fill=(40, 40, 40, 255), font=f_mon)

    # Title next to calendar
    f_t1 = ImageFont.truetype(font_path, 62) if font_path else ImageFont.load_default()
    f_t2 = ImageFont.truetype(font_path, 52) if font_path else ImageFont.load_default()
    hd.text((225, 48), "भाग्यचक्र", fill=(255, 232, 130, 255), stroke_width=4, stroke_fill=(15, 10, 5, 255), font=f_t1)
    hd.text((225, 128), "आजचे राशीभविष्य", fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(15, 10, 5, 255), font=f_t2)
    hdr_path = work_dir / "1liner_hdr.png"
    hdr.save(str(hdr_path), "PNG")

    # Render 12 individual Rashi line PNGs (1000x110 each) positioned sequentially
    f_rashi = ImageFont.truetype(font_path, 40) if font_path else ImageFont.load_default()
    f_line = ImageFont.truetype(font_path, 38) if font_path else ImageFont.load_default()
    line_layers = []
    start_times = []
    cur_t = seg_durations[0]  # after intro_hook
    for i, item in enumerate(lines_data[:12]):
        lim = Image.new("RGBA", (1010, 105), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lim)
        r_name = clean_marathi_text(item.get("rashi", "")) + ":"
        r_txt = clean_marathi_text(item.get("text", ""))
        ld.polygon([(12, 18), (28, 28), (12, 38)], fill=(255, 185, 40, 255))
        ld.text((40, 8), r_name, fill=(255, 215, 65, 255), stroke_width=2, stroke_fill=(10, 8, 5, 255), font=f_rashi)
        rw = int(ld.textlength(r_name, font=f_rashi)) + 52
        wrapped = wrap_text(ld, r_txt, f_line, 1000 - rw)[:2]
        ly = 10
        for wi, wl in enumerate(wrapped):
            lx = rw if wi == 0 else 40
            ld.text((lx, ly), wl, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(10, 8, 5, 255), font=f_line)
            ly += 42
        lpath = work_dir / f"1liner_r_{i:02d}.png"
        lim.save(str(lpath), "PNG")
        line_layers.append(lpath)
        start_times.append(cur_t)
        cur_t += seg_durations[1 + i] if (1 + i) < len(seg_durations) else 3.0

    # Concat all segment audios into one voice track
    aconcat = work_dir / "1liner_aconcat.txt"
    with open(aconcat, "w", encoding="utf-8") as af:
        for ap in audio_files:
            af.write(f"file '{ap.resolve()}'\n")
    voice_mp3 = work_dir / "1liner_voice.mp3"
    subprocess.run([FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0", "-i", str(aconcat), "-c:a", "libmp3lame", "-b:a", "192k", str(voice_mp3)], check=True)
    total_dur = sum(seg_durations)

    # Assemble single 1080x1920 Short with line-by-line overlay + rotating chakra + subscribe pill
    inputs = [
        "-stream_loop", "-1", "-i", str(smooth_bg),
        "-loop", "1", "-i", str(chakra_png),
        "-loop", "1", "-i", str(hdr_path),
    ]
    fc = (
        "[1:v]scale=360:360,rotate=2*PI*t/22:c=none:ow=360:oh=360[chk];"
        "[0:v][chk]overlay=W-w-20:20[bg1];"
        "[bg1][2:v]overlay=0:0[bg2];"
    )
    last_v = "bg2"
    next_idx = 3
    for i, (lpath, st) in enumerate(zip(line_layers, start_times)):
        inputs.extend(["-loop", "1", "-i", str(lpath)])
        y_pos = 268 + i * 116
        out_l = f"bl{i}"
        fc += (
            f"[{next_idx}:v]format=rgba,fade=t=in:st={st:.2f}:d=0.35:alpha=1[ln{i}];"
            f"[{last_v}][ln{i}]overlay=35:{y_pos}:enable='gte(t,{st:.2f})'[{out_l}];"
        )
        last_v = out_l
        next_idx += 1

    if CTA_PILL_GIF.exists():
        inputs.extend(["-ignore_loop", "0", "-i", str(CTA_PILL_GIF)])
        fc += f"[{next_idx}:v]scale=720:-1,format=rgba[cta];[{last_v}][cta]overlay=(W-w)/2:1730[vout]"
        next_idx += 1
    else:
        fc += f"[{last_v}]null[vout]"

    raw_vid = work_dir / "1liner_raw.mp4"
    subprocess.run([
        FFMPEG_EXE, "-y", *inputs, "-i", str(voice_mp3),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", f"{next_idx}:a",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-r", "24", "-threads", "0",
        "-t", f"{total_dur:.2f}", str(raw_vid),
    ], check=True)
    assemble_with_music([raw_vid], music_mp3, out_mp4)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["long", "weekly", "monthly", "monthly_rashi", "margashirsha_guruvar", "festival", "festival_auto", "annual_2027", "mahavideo_2027", "auto_series_queue", "short_morning", "short_afternoon", "short_1liner", "suvichar_post"], required=True)
    parser.add_argument("--target-chars", type=int, default=13500)
    parser.add_argument("--publish-hour-ist", type=int, default=None)
    parser.add_argument("--publish-minute-ist", type=int, default=30)
    parser.add_argument("--festival-name", type=str, default="")
    parser.add_argument("--rashi-name", type=str, default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    now_ist_date = datetime.datetime.now(IST).date()
    effective_mode = args.mode
    effective_rashi_name = args.rashi_name.strip()
    effective_target_chars = args.target_chars
    if effective_mode == "auto_series_queue":
        resolved = resolve_auto_series_queue(now_ist_date)
        if not resolved:
            print(f"No auto_series_queue item scheduled for {now_ist_date}. Exiting cleanly.")
            return
        effective_mode, effective_rashi_name, effective_target_chars = resolved
        print(f"Auto Series Queue resolved for {now_ist_date}: mode={effective_mode}, rashi={effective_rashi_name or 'ALL'}")

    special_title_hint = args.festival_name.strip()
    fest_match = None
    if effective_mode == "festival_auto":
        fest_match = get_upcoming_festival(now_ist_date, min_days=2, max_days=2)
        if not fest_match:
            print("No festival is 2 days away today. Skipping festival_auto cleanly.")
            return
        special_title_hint = fest_match["name"]
        print(f"Auto-triggered festival video (2 days ahead): {special_title_hint} ({fest_match.get('date')})")
    elif effective_mode == "festival" and special_title_hint:
        for f_item in load_festivals():
            if special_title_hint in f_item.get("name", "") or f_item.get("name", "") in special_title_hint:
                fest_match = f_item
                break

    if fest_match and fest_match.get("date"):
        f_dt = datetime.date.fromisoformat(fest_match["date"])
        target_date = datetime.datetime(f_dt.year, f_dt.month, f_dt.day, 8, 0, tzinfo=IST)
    else:
        target_date = get_target_date(effective_mode)
    date_str = f"{target_date.day} {MARATHI_MONTHS[target_date.month]} {target_date.year}"
    weekday_idx = target_date.weekday()
    weekday_mr = MARATHI_DAYS[weekday_idx]
    if effective_mode == "margashirsha_guruvar":
        god_name, deity_filename = GOD_NAME_MAPPING[4]  # महालक्ष्मी माता (friday_lakshmi.png)
        dedication_line, deity_chant = WEEKDAY_DEVOTION_MAPPING[4]
    elif effective_mode in ("festival", "festival_auto") and fest_match:
        god_name = fest_match.get("god_name", "श्री स्वामी समर्थ")
        deity_filename = fest_match.get("deity_file", "thursday_swami.png")
        deity_chant = fest_match.get("deity_chant", "॥ श्री स्वामी समर्थ ॥")
        dedication_line = f"{god_name} यांच्या चरणी अर्पण."
    elif effective_mode in ("festival", "festival_auto"):
        god_name, deity_filename = "श्री स्वामी समर्थ", "thursday_swami.png"
        dedication_line, deity_chant = "श्री स्वामी समर्थांच्या चरणी अर्पण.", "॥ श्री स्वामी समर्थ ॥"
    else:
        god_name, deity_filename = GOD_NAME_MAPPING[weekday_idx]
        dedication_line, deity_chant = WEEKDAY_DEVOTION_MAPPING[weekday_idx]
    gemini_voice, edge_voice = pick_voice(effective_mode, target_date)
    is_vertical = effective_mode in ("short_morning", "short_afternoon")
    font_path = find_devanagari_font()

    raw_bg = pick_background_video()
    chakra_png = ASSETS_DIR / "deities" / "chakra.png"
    deity_png = ASSETS_DIR / "deities" / deity_filename
    music_files = sorted((ASSETS_DIR / "music").glob("*.mp3"))
    music_mp3 = random.choice(music_files) if music_files else None

    print(
        f"Generating {effective_mode} for {date_str} ({weekday_mr}) | Deity: {deity_filename} "
        f"| Primary Voice: {gemini_voice} (Backup: {edge_voice}) | BGM: {music_mp3.name if music_mp3 else 'None'}"
    )
    send_telegram_alert(
        f"🚀 भाग्यचक्र ({effective_mode}) जॉब सुरू झाला आहे!\n"
        f"📅 {date_str} ({weekday_mr})\n"
        f"⏳ व्हिडिओ तयार होत आहे..."
    )
    if effective_mode == "suvichar_post":
        api_key = os.environ["GEMINI_API_KEY"]
        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60000))
        s_prompt = (
            f"आज {date_str} ({weekday_mr}) साठी 'भाग्यचक्र' चॅनेलवर पोस्ट करण्यासाठी १ अत्यंत सुंदर, प्रेरणादायी आणि सकारात्मक शुद्ध मराठी सुविचार लिहा (१२ ते २२ शब्दांत). "
            f"JSON द्या: {{\"suvichar\": \"...\", \"tags\": [\"#मराठीसुविचार\", \"#आजचासुविचार\", \"#भाग्यचक्र\", \"#राशीभविष्य\"]}}"
        )
        s_data = None
        for m_name in ("gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash"):
            for att in range(2):
                try:
                    s_resp = client.models.generate_content(model=m_name, contents=s_prompt, config={"response_mime_type": "application/json"})
                    s_data = json.loads(s_resp.text)
                    break
                except Exception as se:
                    print(f"Suvichar model {m_name} attempt {att+1} failed: {se}")
                    time.sleep(2)
            if s_data:
                break
        if not s_data:
            fallback_quotes = [
                "प्रयत्न प्रामाणिक असतील तर नशीबही नक्की साथ देते.",
                "चांगल्या विचारांनी दिवसाची सुरुवात केली तर प्रत्येक काम सोपे होते.",
                "संयम आणि सातत्य हीच खऱ्या यशाची गुरुकिल्ली आहे.",
                "मन शांत असेल तर कठीण प्रसंगातूनही योग्य मार्ग नक्की दिसतो.",
                "वेळेचा आदर करा, वेळ नक्कीच तुमचा आदर करेल.",
                "सकारात्मक विचार आणि प्रामाणिक कर्म कधीच वाया जात नाहीत.",
                "आत्मविश्वास सोबतीला असेल तर कोणतेही ध्येय कठीण नसते.",
            ]
            s_data = {"suvichar": fallback_quotes[target_date.day % len(fallback_quotes)], "tags": ["#मराठीसुविचार", "#आजचासुविचार", "#भाग्यचक्र"]}
        suvichar_txt = s_data.get("suvichar", "प्रयत्न प्रामाणिक असतील तर नशीबही नक्की साथ देते.")
        work_dir = Path("build_tmp")
        work_dir.mkdir(exist_ok=True)
        out_img = work_dir / "suvichar_post.png"
        render_suvichar_post_image(suvichar_txt, deity_png, out_img, font_path)
        weekly_url = get_latest_weekly_video_url()
        caption = (
            f"✨ आजचा मराठी सुविचार\n\n"
            f"“{suvichar_txt}”\n\n"
            f"🔮 संपूर्ण १२ राशींचे साप्ताहिक भविष्य पाहण्यासाठी खालील लिंकवर क्लिक करा:\n"
            f"👉 {weekly_url}\n\n"
            f"#मराठीसुविचार #आजचासुविचार #भाग्यचक्र #राशीभविष्य #आजचेराशीभविष्य"
        )
        if not args.dry_run:
            send_telegram_photo(out_img, caption)
        print("Suvichar post complete!")
        return

    upcoming_fest = get_upcoming_festival(target_date.date(), min_days=1, max_days=3)
    cur_m, _ = get_amanta_month(target_date.date())
    next_m, _ = get_amanta_month(target_date.date() + datetime.timedelta(days=1))
    month_transition_note = (
        f"तसेच उद्यापासून पवित्र {next_m} महिना सुरू होत आहे, त्याची खास माहिती उद्याच्या व्हिडिओत नक्की पहा"
        if (cur_m and next_m and cur_m != next_m) else ""
    )
    if upcoming_fest:
        upcoming_festival_note = f"तसेच प्रेक्षकांना सांगा की लवकरच '{upcoming_fest['name']}' निमित्त खास विशेष व्हिडिओ आपल्या चॅनेलवर येत आहे, तो चुकू नये म्हणून आत्ताच सबस्क्राईब करा"
    else:
        upcoming_festival_note = month_transition_note
    data = generate_content_with_gemini(
        effective_mode, date_str, weekday_mr, god_name, effective_target_chars,
        dedication_line=dedication_line,
        deity_chant=deity_chant,
        upcoming_festival_note=upcoming_festival_note,
        special_title_hint=special_title_hint,
        rashi_focus=effective_rashi_name,
        target_dt=target_date.date(),
    )

    work_dir = Path("build_tmp")
    work_dir.mkdir(exist_ok=True)
    if effective_mode == "short_1liner":
        # V10.4.1 Fix: Keep TTS Quota Lock active for 1-liner Shorts (edge-tts only)
        use_edge_uniform = True
        audio_files = []
        seg_durations = []
        hook_mp3 = work_dir / "1l_hook.mp3"
        d0, fell_back = generate_segment_audio(data["intro_hook"], gemini_voice, edge_voice, hook_mp3, rate="+15%", force_edge=use_edge_uniform)
        use_edge_uniform = use_edge_uniform or fell_back
        seg_durations.append(d0)
        audio_files.append(hook_mp3)
        for li, item in enumerate(data.get("lines", [])[:12]):
            if not use_edge_uniform:
                time.sleep(2)
            lmp3 = work_dir / f"1l_r_{li:02d}.mp3"
            dl, fell_back = generate_segment_audio(f"{item['rashi']} राशी. {item['text']}", gemini_voice, edge_voice, lmp3, rate="+15%", force_edge=use_edge_uniform)
            use_edge_uniform = use_edge_uniform or fell_back
            seg_durations.append(dl)
            audio_files.append(lmp3)
        if not use_edge_uniform:
            time.sleep(8)
        cta_mp3 = work_dir / "1l_cta.mp3"
        dc, fell_back = generate_segment_audio(data["outro_cta"], gemini_voice, edge_voice, cta_mp3, rate="+15%", force_edge=use_edge_uniform)
        seg_durations.append(dc)
        audio_files.append(cta_mp3)
        final_mp4 = work_dir / "final_short_1liner.mp4"
        build_1liner_short_video(raw_bg, chakra_png, date_str, data.get("lines", []), seg_durations, audio_files, music_mp3, final_mp4, font_path)
        if args.dry_run:
            print(f"Dry run 1liner complete: {final_mp4}")
            return
        publish_at_utc = compute_publish_at_utc(args.publish_hour_ist, args.publish_minute_ist)
        video_id = upload_to_youtube(final_mp4, None, data["title"], data["description"], data.get("tags", []), publish_at_utc)
        yt_url = f"https://www.youtube.com/watch?v={video_id}"
        send_telegram_alert(f"✅ भाग्यचक्र (short_1liner) अपलोड झाला!\n📅 {date_str}\n🔗 {yt_url}")
        return


    smooth_bg = work_dir / "bg_smooth.mp4"
    prepare_smooth_background(raw_bg, smooth_bg, is_vertical)

    # Fetch optional related Pixabay photo for festivals/specials (gracefully skipped if no API key)
    related_photo_path = None
    if effective_mode in ("festival", "festival_auto", "margashirsha_guruvar", "weekly", "monthly", "annual_2027"):
        try:
            from fetch_backgrounds import fetch_pixabay_photo
            photo_query = get_festival_pixabay_query(special_title_hint) if special_title_hint else "indian temple diya spiritual golden light"
            related_photo_path = fetch_pixabay_photo(photo_query, work_dir / "related_photo.jpg")
        except Exception as pe:
            print(f"Related photo fetch skipped: {pe}")

    # Render seamless-looping Remotion bottom TickerStrip once for all landscape videos
    ticker_webm = None
    if not is_vertical:
        if effective_mode in ("annual_2027", "mahavideo_2027"):
            _r_txt = f"{effective_rashi_name} राशी " if effective_rashi_name else "१२ राशींचे "
            ticker_txt = (
                f"॥ श्री स्वामी समर्थ ॥ • {_r_txt}वार्षिक राशीभविष्य २०२७ • शनी-गुरू गोचर, करियर, धनयोग व महाउपाय • "
                f"भाग्यचक्र चॅनेल सबस्क्राईब करा व कमेंटमध्ये श्री स्वामी समर्थ लिहा 🙏"
            )
        elif effective_mode in ("monthly", "monthly_rashi"):
            _nm_dt = target_date.date().replace(day=28) + datetime.timedelta(days=5)
            _nm_lbl = f"{MARATHI_MONTHS[_nm_dt.month]} {_to_devanagari_digits(_nm_dt.year)}"
            _r_txt = f"{effective_rashi_name} राशी " if effective_rashi_name else "१२ राशींचे "
            ticker_txt = (
                f"॥ श्री स्वामी समर्थ ॥ • {_r_txt}{_nm_lbl} मासिक राशीभविष्य व विशेष उपाय • "
                f"भाग्यचक्र चॅनेल सबस्क्राईब करा व कमेंटमध्ये श्री स्वामी समर्थ लिहा 🙏"
            )
        elif effective_mode == "weekly":
            _wk_rng = _format_weekly_range_mr(target_date.date())
            ticker_txt = (
                f"॥ श्री स्वामी समर्थ ॥ • साप्ताहिक राशीभविष्य ({_wk_rng}) • ७ दिवस १२ राशींचा वेग व महाउपाय • "
                f"भाग्यचक्र चॅनेल सबस्क्राईब करा व कमेंटमध्ये श्री स्वामी समर्थ लिहा 🙏"
            )
        elif effective_mode in ("festival", "festival_auto", "margashirsha_guruvar") and special_title_hint:
            ticker_txt = (
                f"॥ श्री स्वामी समर्थ ॥ • {special_title_hint} विशेष मार्गदर्शन, शुभ मुहूर्त व १२ राशींचे उपाय • "
                f"भाग्यचक्र चॅनेल सबस्क्राईब करा व कमेंटमध्ये श्री स्वामी समर्थ लिहा 🙏"
            )
        else:
            ticker_txt = (
                f"॥ श्री स्वामी समर्थ ॥ • {date_str} ({weekday_mr}) विशेष राशीभविष्य • "
                f"दररोज अचूक पंचांग व १२ राशींचे भविष्य पाहण्यासाठी भाग्यचक्र चॅनेल सबस्क्राईब करा • "
                f"कमेंटमध्ये श्री स्वामी समर्थ नक्की लिहा 🙏"
            )
        # V9.5: Cloudflare FLUX temporarily paused (avoids wrong AI deities); using clean assets/backgrounds/ clips.
        ticker_webm = render_ticker_strip_remotion(ticker_txt, pick_swami_image(), work_dir / "ticker_strip.webm")

    # V9.3: 14-background shuffled rotation per segment (no consecutive repeat) with per-clip cache
    bg_pool = get_shuffled_background_pool()
    smooth_bg_cache: dict[str, Path] = {str(raw_bg): smooth_bg}
    print(f"Background rotation pool ready: {len(bg_pool)} clips")

    segment_videos = []
    chapters = []
    elapsed_sec = 0.0
    parts = data["parts"]
    total_parts = len(parts)
    # V10.4 TTS Quota Lock: Reserve Gemini TTS 10 req/day STRICTLY for Daily Long!
    use_edge_uniform = (effective_mode != "long")
    if use_edge_uniform:
        print(f"TTS Mode Lock: using edge-tts directly for mode={effective_mode} (preserving Gemini TTS quota for Daily Long)")
    for idx, part in enumerate(parts):
        print(f"Part {idx + 1}/{total_parts}: generating audio ({part.get('id', idx)})...")
        if idx > 0 and not use_edge_uniform:
            time.sleep(12)
        mp3_path = work_dir / f"seg_{idx:02d}.mp3"
        seg_mp4 = work_dir / f"seg_{idx:02d}.mp4"

        if effective_mode == "long" and idx == 0:
            part["heading"] = f"{date_str} ({weekday_mr}) विशेष राशीभविष्य"
        clean_narration = sanitize_marathi_narration(part["narration"])
        seg_rate = "+15%" if is_vertical else ("+4%" if effective_mode == "long" else "+9%")
        duration, fell_back = generate_segment_audio(
            clean_narration, gemini_voice, edge_voice, mp3_path, rate=seg_rate, force_edge=use_edge_uniform
        )
        if fell_back and not use_edge_uniform:
            use_edge_uniform = True
            if idx > 0:
                print("Re-rendering earlier segments with Edge TTS so entire video has one uniform voice...")
                for prev_i in range(idx):
                    prev_clean = sanitize_marathi_narration(parts[prev_i]["narration"])
                    prev_mp3 = work_dir / f"seg_{prev_i:02d}.mp3"
                    _synthesize_edge_tts_audio(prepare_tts_text(prev_clean), edge_voice, prev_mp3, rate=seg_rate)
        print(f"Part {idx + 1}/{total_parts}: audio ready ({duration:.1f}s), rendering staggered video...")

        card_layers, card_pos = render_staggered_card_layers(
            part["heading"],
            part.get("highlights", []),
            work_dir / f"card_{idx:02d}",
            is_vertical,
            font_path,
        )

        series_no_deity = effective_mode in ("weekly", "monthly", "monthly_rashi", "annual_2027", "mahavideo_2027")
        is_dedicated_single_rashi = (
            effective_mode in ("monthly_rashi", "margashirsha_guruvar")
            or (effective_mode == "annual_2027" and bool(effective_rashi_name))
        )
        seg_deity_png = None if series_no_deity else deity_png

        rashi_idx = parse_rashi_index(part.get("rashi_index", 0))
        if is_dedicated_single_rashi:
            if rashi_idx == 0 and effective_rashi_name in RASHI_SHORT_NAMES:
                fixed_ri = RASHI_SHORT_NAMES.index(effective_rashi_name) + 1
                icon_cand = ASSETS_DIR / "zodiac_icons" / ZODIAC_ICON_FILES[fixed_ri - 1]
                zodiac_png = icon_cand if icon_cand.exists() else (ASSETS_DIR / "zodiac" / ZODIAC_FILES[fixed_ri - 1])
                rashi_label = RASHI_MR_NAMES[fixed_ri - 1]
            else:
                zodiac_png = None
                rashi_label = ""
        elif 1 <= rashi_idx <= 12:
            icon_cand = ASSETS_DIR / "zodiac_icons" / ZODIAC_ICON_FILES[rashi_idx - 1]
            zodiac_png = icon_cand if icon_cand.exists() else (ASSETS_DIR / "zodiac" / ZODIAC_FILES[rashi_idx - 1])
            rashi_label = RASHI_MR_NAMES[rashi_idx - 1]
        else:
            zodiac_png = None
            rashi_label = ""
        show_cta_pill = True

        # Compulsory Swami Samarth image on ALL segments (intro, rashi 1-12, extro, shorts)
        swami_img = pick_swami_image()
        sfx_mp3 = work_dir / f"seg_{idx:02d}_sfx.mp3"
        final_seg_audio = mix_segment_sfx(
            mp3_path, sfx_mp3, duration, is_intro=(idx == 0),
            rashi_idx=rashi_idx, is_vertical=is_vertical, show_cta_pill=show_cta_pill,
        )
        seg_raw_bg = bg_pool[idx % len(bg_pool)] if (not is_vertical and len(bg_pool) > 1) else raw_bg
        seg_key = str(seg_raw_bg)
        if seg_key not in smooth_bg_cache:
            cached_bg = work_dir / f"bg_smooth_{seg_raw_bg.stem}.mp4"
            prepare_smooth_background(seg_raw_bg, cached_bg, is_vertical)
            smooth_bg_cache[seg_key] = cached_bg
        seg_smooth_bg = smooth_bg_cache[seg_key]
        print(f"  -> Segment {idx + 1} background: {seg_raw_bg.name}")

        used_remotion = build_segment_video_remotion(
            seg_smooth_bg, seg_deity_png, chakra_png, zodiac_png, swami_img,
            part, rashi_label, final_seg_audio, duration, seg_mp4,
            is_vertical=is_vertical, is_intro=(idx == 0), show_cta_pill=show_cta_pill,
            font_path=font_path,
            effective_mode=effective_mode,
            is_dedicated_single_rashi=is_dedicated_single_rashi,
            related_photo=related_photo_path,
            ticker_webm=ticker_webm,
            festival_name_hint=special_title_hint,
        )
        if not used_remotion:
            build_segment_video(
                seg_smooth_bg, seg_deity_png, chakra_png, zodiac_png, card_layers, card_pos,
                final_seg_audio, duration, seg_mp4, is_vertical, show_cta_pill=show_cta_pill,
                rashi_label=rashi_label, font_path=font_path,
                swami_intro_img=swami_img, is_intro=(idx == 0),
                topics=part.get("topics", []),
            )
        ch_sec = 0 if idx == 0 else int(round(elapsed_sec))
        ch_m, ch_s = divmod(ch_sec, 60)
        ch_label = clean_marathi_text(part.get("heading", "")) or f"भाग {idx + 1}"
        chapters.append(f"{ch_m:02d}:{ch_s:02d} {ch_label}")
        elapsed_sec += duration
        segment_videos.append(seg_mp4)

    final_mp4 = work_dir / f"final_{effective_mode}.mp4"
    assemble_with_music(segment_videos, music_mp3, final_mp4)

    thumb_path = None
    if effective_mode in ("long", "weekly", "monthly", "monthly_rashi", "margashirsha_guruvar", "festival", "festival_auto", "annual_2027", "mahavideo_2027"):
        thumb_path = work_dir / "thumbnail.png"
        thumb_heading = special_title_hint
        if effective_mode == "monthly_rashi":
            next_m_dt = target_date.date().replace(day=28) + datetime.timedelta(days=5)
            thumb_heading = f"{effective_rashi_name} राशी {MARATHI_MONTHS[next_m_dt.month]} {next_m_dt.year}"
        elif effective_mode == "annual_2027":
            thumb_heading = f"{effective_rashi_name} राशी" if effective_rashi_name else ""
        elif effective_mode == "margashirsha_guruvar":
            thumb_heading = "मार्गशीर्ष गुरुवार व्रत"
        render_marathi_thumbnail(
            date_str,
            weekday_idx,
            weekday_mr,
            deity_png,
            chakra_png,
            thumb_path,
            font_path,
            festival_badge=data.get("festival_badge", ""),
            mode=effective_mode,
            special_heading=thumb_heading,
        )

    if args.dry_run:
        print(f"Dry run complete! Video: {final_mp4}")
        return

    description_text = data["description"]
    if effective_mode in ("long", "weekly", "monthly", "monthly_rashi", "margashirsha_guruvar", "festival", "festival_auto", "annual_2027", "mahavideo_2027") and chapters:
        description_text = f"{description_text}\n\n⏱️ आजच्या राशीभविष्याचे भाग (Chapters):\n" + "\n".join(chapters)

    # V10.7 Safety Guard: block accidental <8 min dummy uploads on long-form videos
    if effective_mode in ("long", "weekly", "monthly", "monthly_rashi", "annual_2027", "mahavideo_2027"):
        try:
            _probe = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", str(final_mp4),
                ],
                capture_output=True, text=True, check=True, timeout=30,
            )
            _dur_sec = float(_probe.stdout.strip() or "0")
        except Exception as _pe:
            print(f"[GUARD] ffprobe warning: {_pe}", flush=True)
            _dur_sec = 9999.0
        min_required_sec = 480.0
        if _dur_sec < min_required_sec:
            guard_msg = (
                f"🛑 भाग्यचक्र सेफ्टी गार्ड: ({effective_mode}) व्हिडिओ फक्त {_dur_sec / 60:.1f} मिनिटांचा झाला आहे "
                f"(किमान 8 मिनिटे आवश्यक). खराब/डमी व्हिडिओ YouTube वर अपलोड होण्यापासून थांबवला आहे!"
            )
            print(guard_msg, flush=True)
            send_telegram_alert(guard_msg)
            raise RuntimeError(f"Video too short ({_dur_sec:.1f}s < {min_required_sec:.0f}s); upload blocked.")

    publish_at_utc = compute_publish_at_utc(args.publish_hour_ist, args.publish_minute_ist)
    video_id = upload_to_youtube(
        final_mp4, thumb_path, data["title"], description_text, data.get("tags", []), publish_at_utc
    )
    yt_url = f"https://www.youtube.com/watch?v={video_id}"
    sched_text = f"{args.publish_hour_ist}:{args.publish_minute_ist:02d} IST" if publish_at_utc else "लगेच (Public)"
    print(f"Uploaded successfully! Scheduled={publish_at_utc} | {yt_url}")
    send_telegram_alert(
        f"✅ भाग्यचक्र ({effective_mode}) व्हिडिओ अपलोड झाला!\n"
        f"📅 {date_str} ({weekday_mr})\n"
        f"🎬 {data['title']}\n"
        f"🕒 पब्लिश वेळ: {sched_text}\n"
        f"🔗 {yt_url}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        send_telegram_alert(f"❌ भाग्यचक्र व्हिडिओ रन फेल झाली!\n⚠️ कारण: {str(exc)[:350]}")
        raise
