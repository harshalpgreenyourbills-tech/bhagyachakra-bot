import argparse
import sys
import asyncio
import base64
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import time
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import pytz
from google import genai
from google.genai import types
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFont

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

IST = pytz.timezone("Asia/Kolkata")
ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "assets"
STRATEGY_FILE = ROOT_DIR / "strategy_notes.json"

MARATHI_MONTHS = {
    1: "जानेवारी", 2: "फेब्रुवारी", 3: "मार्च", 4: "एप्रिल",
    5: "मे", 6: "जून", 7: "जुलै", 8: "ऑगस्ट",
    9: "सप्टेंबर", 10: "ऑक्टोबर", 11: "नोव्हेंबर", 12: "डिसेंबर",
}

MARATHI_DAYS = {
    0: "सोमवार", 1: "मंगळवार", 2: "बुधवार", 3: "गुरुवार",
    4: "शुक्रवार", 5: "शनिवार", 6: "रविवार",
}

GOD_NAME_MAPPING = {
    0: ("हर हर महादेव", "monday_shiva.png"),
    1: ("जय बजरंग बली", "tuesday_hanuman.png"),
    2: ("जय श्री कृष्ण", "wednesday_krishna.png"),
    3: ("जय श्री विष्णु भगवान", "thursday_vishnu.png"),
    4: ("जय माँ लक्ष्मी", "friday_lakshmi.png"),
    5: ("जय श्री शनिदेव", "saturday_shani.png"),
    6: ("जय श्री सूर्यदेव", "sunday_surya.png"),
}

ZODIAC_FILES = [
    "01_mesh.png", "02_vrishabh.png", "03_mithun.png", "04_kark.png",
    "05_singh.png", "06_kanya.png", "07_tula.png", "08_vrishchik.png",
    "09_dhanu.png", "10_makar.png", "11_kumbh.png", "12_meen.png",
]


def clean_marathi_text(text: str) -> str:
    """Strips emojis, zodiac symbols, and unsupported glyphs that render as □ boxes."""
    if not text:
        return ""
    cleaned = re.sub(r"[A-Za-z\U00010000-\U0010ffff\u2600-\u27bf\u2b50\u200d\ufe0f•□▪▫●○◆◇▶►]+", "", text)
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def find_devanagari_font() -> str:
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Bold.ttf",
        "C:/Windows/Fonts/NirmalaB.ttf",
        "C:/Windows/Fonts/mangalb.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


def get_target_date(mode: str) -> datetime.datetime:
    now_ist = datetime.datetime.now(IST)
    if mode == "long":
        return now_ist + datetime.timedelta(days=1)
    return now_ist


def pick_voice(mode: str, target_date: datetime.datetime) -> tuple[str, str]:
    """Returns (gemini_voice_name, edge_tts_fallback_voice)."""
    if mode == "short_morning":
        return ("Kore", "mr-IN-AarohiNeural")
    if mode == "short_afternoon":
        return ("Charon", "mr-IN-ManoharNeural")
    if target_date.day % 2 == 0:
        return ("Kore", "mr-IN-AarohiNeural")
    return ("Charon", "mr-IN-ManoharNeural")


def load_strategy_notes() -> str:
    if STRATEGY_FILE.exists():
        try:
            data = json.loads(STRATEGY_FILE.read_text(encoding="utf-8"))
            return f"Weekly Analytics Guidance: {json.dumps(data, ensure_ascii=False)}"
        except Exception:
            pass
    return ""


def fetch_verified_panchang(client: genai.Client, date_str: str, weekday_mr: str) -> str:
    """Uses Gemini Google Search grounding to retrieve accurate Panchang details for India."""
    print(f"Fetching verified Panchang for {date_str} ({weekday_mr})...")
    query = (
        f"Give exact Hindu Panchang for {date_str} ({weekday_mr}) in Maharashtra/India (IST): "
        f"Marathi Lunar Month, Paksha, Tithi with end time, Nakshatra, Yoga, Sunrise, Sunset, "
        f"Abhijit Muhurat, Rahu Kaal, and any Ekadashi/Sankashti/Festival if applicable. Keep it concise in Marathi."
    )
    try:
        resp = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=query,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())]
            ),
        )
        print("Verified Panchang fetched via Google Search.")
        return resp.text or ""
    except Exception as e:
        print(f"Panchang search note: {e}")
        return ""


def generate_content_with_gemini(
    mode: str, date_str: str, weekday_mr: str, god_name: str, target_chars: int = 5500
) -> dict:
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60000))
    panchang_facts = fetch_verified_panchang(client, date_str, weekday_mr)
    strategy_context = load_strategy_notes()

    if mode == "long":
        prompt = f"""
तुम्ही एक अनुभवी वैदिक ज्योतिषी आणि 'भाग्यचक्र' (Bhagya Chakra) YouTube चॅनेलचे स्क्रिप्ट लेखक आहात.
दिनांक: {date_str} | वार: {weekday_mr} | आजचे विशेष दैवत: {god_name}
एकूण स्क्रिप्टची लांबी अंदाजे {target_chars} अक्षरे असावी (५ ते ६ मिनिटांचा संतुलित व्हिडिओ).

खालील अधिकृत पंचांग माहितीचाच वापर करा (अंदाजे आकडे लिहू नका):
{panchang_facts}

{strategy_context}

खालील १५ भागांच्या अचूक JSON फॉरमॅटमध्येच पूर्ण मराठीत माहिती द्या (इतर कोणताही मजकूर लिहू नका).
टीप: heading आणि highlights मध्ये कोणतेही इमोजी किंवा विशेष चिन्हे वापरू नका.
- Part 1 (id: "intro"): थेट ३ सेकंदांचा लक्षवेधक हुक + चॅनेलचे स्वागत आणि {date_str} ({weekday_mr}) चे आध्यात्मिक महत्त्व.
- Part 2 (id: "panchang"): वरील सत्यापित पंचांगानुसार तिथी, नक्षत्र, योग, सूर्योदय-सूर्यास्त, अभिजीत मुहूर्त आणि राहुकाळ.
- Part 3 ते 14 (id: "rashi_1" ते "rashi_12"): मेष ते मीन १२ राशी (प्रत्येक राशीत करिअर, आर्थिक स्थिती, आरोग्य, प्रेमजीवन आणि १ अचूक उपाय; आणि ६व्या राशीत कमेंट व लाईक करण्याचे आवाहन).
- Part 15 (id: "extro"): आशीर्वाद, सबस्क्राईब विनंती आणि शेवटी "{god_name}" चा जयघोष.

JSON फॉरमॅट:
{{
  "title": "{date_str} आजचे राशीभविष्य मराठी | {weekday_mr} पंचांग व १२ राशींचे भविष्य | Bhagya Chakra",
  "thumbnail_hook": "थंबनेलसाठी ४-६ शब्दांची लक्षवेधक ओळ (उदा. आज या ३ राशींना धनलाभ)",
  "festival_badge": "सण/एकादशी/संकष्टी असल्यास छोटे नाव, अन्यथा रिकामा ठेवा",
  "description": "YouTube साठी सविस्तर SEO-friendly मराठी वर्णन (सुमारे २०० शब्द + हॅशटॅग्स)",
  "tags": ["आजचे राशीभविष्य", "मराठी राशीभविष्य", "Bhagya Chakra", "Daily Horoscope Marathi", "Aajche Rashibhavishya", "{weekday_mr} राशीभविष्य"],
  "parts": [
    {{
      "id": "intro",
      "rashi_index": 0,
      "heading": "आजचे राशीभविष्य ({date_str})",
      "highlights": ["शुभ वार: {weekday_mr}", "विशेष योग व पंचांग", "१२ राशींचे अचूक मार्गदर्शन"],
      "narration": "निवेदन..."
    }}
  ]
}}
टीप: "rashi_index" हा intro/panchang/extro साठी 0 ठेवा आणि मेष (1) ते मीन (12) साठी अनुक्रमे 1 ते 12 ठेवा. एकूण १५ parts असलेच पाहिजेत.
"""
    elif mode == "short_morning":
        prompt = f"""
{date_str} ({weekday_mr}) साठी 'आजच्या ३ सर्वात भाग्यवान राशी' यावर २५ ते ३० सेकंदांचा अतिशय वेगवान मराठी YouTube Short बनवायचा आहे.
पहिले ३ सेकंद थेट हुकने सुरू करा ("नमस्कार" किंवा लांब तारीख न सांगता थेट विषय!).
heading आणि highlights मध्ये कोणतेही इमोजी किंवा चिन्हे वापरू नका. खालील ३ parts द्या:

{{
  "title": "{date_str} आजच्या ३ सर्वात भाग्यवान राशी 🔥 | आजचे राशीभविष्य #shorts #rashibhavishya",
  "description": "आजच्या दिवसातील ३ भाग्यवान राशी आणि खास उपाय. #shorts #marathishorts #rashibhavishya",
  "tags": ["shorts", "आजचे राशीभविष्य", "lucky rashi today", "मराठी राशीभविष्य"],
  "parts": [
    {{
      "id": "lucky_1",
      "rashi_index": 1,
      "heading": "१. पहिली भाग्यवान रास",
      "highlights": ["आज नशीब चमकणार", "मोठ्या धनलाभाची संधी"],
      "narration": "आजच्या दिवशी या ३ राशींचे नशीब चमकणार आहे! पहिली रास म्हणजे [रास], आज तुम्हाला अचानक आर्थिक लाभ होईल."
    }},
    {{
      "id": "lucky_2",
      "rashi_index": 5,
      "heading": "२. दुसरी भाग्यवान रास",
      "highlights": ["कामात मोठे यश", "मान-सन्मान वाढेल"],
      "narration": "दुसरी रास आहे [रास], नोकरी-व्यवसायात आज तुम्हाला मोठे यश आणि शुभ बातमी मिळेल."
    }},
    {{
      "id": "lucky_3",
      "rashi_index": 9,
      "heading": "३. तिसरी रास व उपाय",
      "highlights": ["अडकलेले काम पूर्ण होईल", "सविस्तर भविष्यासाठी खाली पहा"],
      "narration": "तिसरी रास आहे [रास], तुमची अडकलेली कामे पूर्ण होतील. संपूर्ण १२ राशींचे भविष्य पाहण्यासाठी खालील व्हिडिओवर क्लिक करा आणि सबस्क्राईब करा!"
    }}
  ]
}}
"""
    else:
        prompt = f"""
{date_str} ({weekday_mr}) साठी {god_name} विशेष उपाय किंवा सण-उत्सव टीप यावर २५ ते ३० सेकंदांचा वेगवान मराठी YouTube Short बनवायचा आहे.
पंचांग संदर्भ: {panchang_facts}
heading आणि highlights मध्ये इमोजी वापरू नका. खालील ३ parts द्या:

{{
  "title": "{weekday_mr} विशेष उपाय आणि {god_name} कृपा ✨ | {date_str} #shorts #jyotish",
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

    models_to_try = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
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
    raise RuntimeError(f"All Gemini text models failed. Last error: {last_error}")


def _extract_pcm_from_wav(raw_bytes: bytes) -> bytes:
    if len(raw_bytes) > 44 and raw_bytes[:4] == b"RIFF":
        offset = 12
        while offset + 8 <= len(raw_bytes):
            chunk_id = raw_bytes[offset:offset + 4]
            chunk_size = struct.unpack("<I", raw_bytes[offset + 4:offset + 8])[0]
            if chunk_id == b"data":
                start = offset + 8
                end = min(start + chunk_size, len(raw_bytes))
                return raw_bytes[start:end]
            offset += 8 + chunk_size + (chunk_size % 2)
        return raw_bytes[44:]
    return raw_bytes


def _split_text_chunks(text: str, max_len: int = 750) -> list[str]:
    sentences = [s.strip() for s in text.replace("\n", " ").split("।") if s.strip()]
    chunks, cur = [], ""
    for s in sentences:
        piece = s + "।"
        if len(cur) + len(piece) <= max_len:
            cur = f"{cur} {piece}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = piece
    if cur:
        chunks.append(cur)
    return chunks or [text]


async def _edge_tts_save(text: str, voice: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text, voice, rate="+4%")
    await communicate.save(str(out_mp3))


def generate_segment_audio(text: str, gemini_voice: str, edge_voice: str, out_audio: Path) -> float:
    """Uses AstroScript Pro's v1beta Gemini TTS (Kore/Charon) with 60s timeout & 4 retries before edge-tts fallback."""
    api_key = os.environ["GEMINI_API_KEY"]
    tts_client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            api_version="v1beta",
            timeout=60000,
            headers={"User-Agent": "aistudio-build"},
        ),
    )
    chunks = _split_text_chunks(text, 750)
    retry_waits = [10, 20, 30]

    for attempt in range(4):
        pcm_parts = []
        try:
            for c_idx, chunk in enumerate(chunks, 1):
                response = tts_client.models.generate_content(
                    model="gemini-3.8-flash-lite-tts",
                    contents=chunk,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=gemini_voice)
                            )
                        ),
                    ),
                )
                inline = response.candidates[0].content.parts[0].inline_data
                raw = inline.data if isinstance(inline.data, bytes) else base64.b64decode(inline.data)
                pcm_parts.append(_extract_pcm_from_wav(raw))

            if pcm_parts:
                wav_tmp = out_audio.with_suffix(".wav")
                with wave.open(str(wav_tmp), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(b"".join(pcm_parts))
                subprocess.run(
                    [FFMPEG_EXE, "-y", "-i", str(wav_tmp), "-b:a", "192k", str(out_audio)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                wav_tmp.unlink(missing_ok=True)
                return float(MP3(str(out_audio)).info.length)
        except Exception as e:
            print(f"Gemini TTS attempt {attempt + 1}/4 failed: {e}")
            if attempt < len(retry_waits):
                wait_sec = retry_waits[attempt]
                print(f"Waiting {wait_sec}s before retrying Gemini TTS...")
                time.sleep(wait_sec)

    print("All 4 Gemini TTS attempts failed; falling back to edge-tts as last resort.")
    asyncio.run(_edge_tts_save(text, edge_voice, out_audio))
    return float(MP3(str(out_audio)).info.length)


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


def render_highlight_overlay(
    heading: str,
    highlights: list[str],
    out_png: Path,
    is_vertical: bool,
    font_path: str,
    cta_text: str = "",
) -> None:
    """Renders transparent PNG card positioned cleanly above YouTube's bottom overlays."""
    width, height = (1080, 1920) if is_vertical else (1920, 1080)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if is_vertical:
        # Leave bottom 560px clear for YouTube Shorts title/handle/buttons!
        x1, y1, x2, y2 = 50, 930, 930, 1340
        title_size, body_size = 50, 38
    else:
        # Leave bottom 150px clear above YouTube Progress Bar!
        x1, y1, x2, y2 = 60, 595, 1270, 925
        title_size, body_size = 44, 34

    draw.rounded_rectangle([x1, y1, x2, y2], radius=28, fill=(10, 14, 35, 215), outline=(235, 185, 65, 245), width=4)

    font_title = ImageFont.truetype(font_path, title_size) if font_path else ImageFont.load_default()
    font_body = ImageFont.truetype(font_path, body_size) if font_path else ImageFont.load_default()

    clean_heading = clean_marathi_text(heading)
    cy = y1 + 22
    for line in wrap_text(draw, clean_heading, font_title, (x2 - x1) - 60):
        draw.text((x1 + 32, cy), line, fill=(255, 222, 110, 255), font=font_title)
        cy += title_size + 10

    draw.line([(x1 + 32, cy + 4), (x2 - 32, cy + 4)], fill=(235, 185, 65, 200), width=3)
    cy += 20

    for idx, h in enumerate(highlights[:3], start=1):
        clean_h = clean_marathi_text(h).lstrip(".- ").strip()
        for li, line in enumerate(wrap_text(draw, f"{idx}. {clean_h}", font_body, (x2 - x1) - 70)):
            px = x1 + 34 if li == 0 else x1 + 66
            draw.text((px, cy), line, fill=(245, 248, 255, 255), font=font_body)
            cy += body_size + 10
        cy += 6

    if cta_text:
        clean_cta = clean_marathi_text(cta_text)
        f_cta = ImageFont.truetype(font_path, 30 if not is_vertical else 32) if font_path else ImageFont.load_default()
        if is_vertical:
            draw.rounded_rectangle([80, 1365, 900, 1440], radius=20, fill=(200, 30, 30, 235), outline=(255, 215, 60, 255), width=3)
            draw.text((115, 1383), clean_cta, fill=(255, 245, 210, 255), font=f_cta)
        else:
            draw.rounded_rectangle([60, 945, 1270, 1010], radius=18, fill=(200, 30, 30, 235), outline=(255, 215, 60, 255), width=3)
            draw.text((95, 960), clean_cta, fill=(255, 245, 210, 255), font=f_cta)

    img.save(str(out_png), "PNG")


def render_marathi_thumbnail(
    date_str: str,
    weekday_mr: str,
    deity_png: Path,
    chakra_png: Path,
    out_png: Path,
    font_path: str,
    hook_line: str = "",
    festival_badge: str = "",
) -> None:
    width, height = 1280, 720
    img = Image.new("RGBA", (width, height), (8, 12, 34, 255))

    if chakra_png.exists():
        chk = Image.open(chakra_png).convert("RGBA").resize((460, 460))
        img.alpha_composite(chk, (-30, 60))
    if deity_png.exists():
        deity = Image.open(deity_png).convert("RGBA")
        ratio = 520 / deity.height
        deity = deity.resize((int(deity.width * ratio), 520))
        img.alpha_composite(deity, (20, 120))

    draw = ImageDraw.Draw(img)
    parts = date_str.split()
    day_num = parts[0] if len(parts) > 0 else ""
    month_str = parts[1] if len(parts) > 1 else ""

    f_huge = ImageFont.truetype(font_path, 150) if font_path else ImageFont.load_default()
    f_med = ImageFont.truetype(font_path, 90) if font_path else ImageFont.load_default()
    f_day = ImageFont.truetype(font_path, 105) if font_path else ImageFont.load_default()
    f_ban = ImageFont.truetype(font_path, 96) if font_path else ImageFont.load_default()
    f_hook = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default()

    # Catchy 1-line yellow hook strip at the top right
    clean_hook = clean_marathi_text(hook_line) or "आज या ३ राशींना मोठा धनलाभ!"
    draw.rounded_rectangle([430, 22, 1245, 92], radius=16, fill=(255, 210, 40, 255))
    draw.text((455, 32), clean_hook[:38], fill=(20, 10, 10, 255), font=f_hook)

    draw.text((460, 105), day_num, fill=(255, 70, 70, 255), stroke_width=6, stroke_fill=(255, 255, 255, 255), font=f_huge)
    draw.text((685, 140), month_str, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(255, 60, 60, 255), font=f_med)
    draw.text((485, 305), weekday_mr, fill=(90, 255, 110, 255), stroke_width=5, stroke_fill=(255, 255, 255, 255), font=f_day)

    clean_fest = clean_marathi_text(festival_badge)
    if clean_fest:
        f_fest = ImageFont.truetype(font_path, 34) if font_path else ImageFont.load_default()
        draw.rounded_rectangle([910, 325, 1245, 385], radius=14, fill=(30, 130, 220, 240))
        draw.text((928, 336), clean_fest[:18], fill=(255, 255, 255, 255), font=f_fest)

    draw.rounded_rectangle([380, 505, 1245, 675], radius=24, fill=(180, 20, 20, 235), outline=(255, 215, 60, 255), width=5)
    draw.text((435, 522), "आजचे राशीभविष्य", fill=(255, 230, 80, 255), stroke_width=4, stroke_fill=(40, 0, 0, 255), font=f_ban)

    img.convert("RGB").save(str(out_png))


def prepare_smooth_background(raw_bg: Path, smooth_bg: Path, is_vertical: bool) -> None:
    """Creates a slowed (1.45x) low-RAM smooth fade-in/fade-out loop of celestial.mp4."""
    width, height = (1080, 1920) if is_vertical else (1920, 1080)
    subprocess.run(
        [
            FFMPEG_EXE, "-y", "-t", "90", "-i", str(raw_bg),
            "-vf",
            f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,"
            f"setpts=1.45*PTS,fade=t=in:st=0:d=2.5,fade=t=out:st=127.5:d=2.5",
            "-an",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "24",
            str(smooth_bg),
        ],
        check=True,
    )


def build_segment_video(
    smooth_bg: Path,
    deity_png: Path,
    chakra_png: Path,
    zodiac_png: Path | None,
    card_png: Path,
    audio_path: Path,
    duration: float,
    out_mp4: Path,
    is_vertical: bool,
) -> None:
    inputs = [
        "-stream_loop", "-1", "-i", str(smooth_bg),
        "-loop", "1", "-i", str(chakra_png),
        "-loop", "1", "-i", str(deity_png),
        "-loop", "1", "-i", str(card_png),
    ]

    card_fade_out = max(0.8, duration - 0.8)

    if is_vertical:
        # Shorts: Deity+Chakra cleanly on top, Zodiac cleanly in middle, Card cleanly above YT title zone
        fc = (
            "[1:v]scale=520:520,rotate=2*PI*t/22:c=none:ow=520:oh=520[chk];"
            "[0:v][chk]overlay=(W-w)/2:20[bg1];"
            "[2:v]scale=-1:410[deity];"
            "[bg1][deity]overlay=(W-w)/2:65[bg2];"
        )
        if zodiac_png and zodiac_png.exists():
            inputs.extend(["-loop", "1", "-i", str(zodiac_png)])
            fade_out_start = max(1.2, duration - 1.2)
            fc += (
                f"[4:v]scale=w='trunc(420*min(0.85+0.075*t,1.0)/2)*2':h=-1:eval=frame,format=rgba,"
                f"fade=t=in:st=0:d=1.2:alpha=1,fade=t=out:st={fade_out_start:.2f}:d=1.2:alpha=1[zod];"
                f"[bg2][zod]overlay=(W-w)/2:500+(410-h)/2[bg3];"
            )
            last_v = "bg3"
        else:
            last_v = "bg2"
        fc += (
            f"[3:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1,fade=t=out:st={card_fade_out:.2f}:d=0.6:alpha=1[crd];"
            f"[{last_v}][crd]overlay=0:0[vout]"
        )
    else:
        # Long: Larger Zodiac on left (slow 2s zoom-in + slow 1.2s fade-out), Deity+Chakra on right, Card higher up
        fc = (
            "[1:v]scale=760:760,rotate=2*PI*t/22:c=none:ow=760:oh=760[chk];"
            "[0:v][chk]overlay=W-w+40:30[bg1];"
            "[2:v]scale=-1:820[deity];"
            "[bg1][deity]overlay=W-w-40:H-h[bg2];"
        )
        if zodiac_png and zodiac_png.exists():
            inputs.extend(["-loop", "1", "-i", str(zodiac_png)])
            fade_out_start = max(1.2, duration - 1.2)
            fc += (
                f"[4:v]scale=w='trunc(440*min(0.82+0.09*t,1.0)/2)*2':h=-1:eval=frame,format=rgba,"
                f"fade=t=in:st=0:d=1.4:alpha=1,fade=t=out:st={fade_out_start:.2f}:d=1.2:alpha=1[zod];"
                f"[bg2][zod]overlay=340-w/2:300-h/2[bg3];"
            )
            last_v = "bg3"
        else:
            last_v = "bg2"
        fc += (
            f"[3:v]format=rgba,fade=t=in:st=0:d=0.8:alpha=1,fade=t=out:st={card_fade_out:.2f}:d=0.8:alpha=1[crd];"
            f"[{last_v}][crd]overlay=0:0[vout]"
        )

    audio_idx = 5 if (zodiac_png and zodiac_png.exists()) else 4
    cmd = [
        FFMPEG_EXE, "-y",
        *inputs,
        "-i", str(audio_path),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", "24",
        "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p",
        "-t", f"{duration:.2f}",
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
        [FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(raw_concat)],
        check=True,
    )

    if music_mp3 and music_mp3.exists():
        subprocess.run(
            [
                FFMPEG_EXE, "-y",
                "-i", str(raw_concat),
                "-stream_loop", "-1", "-i", str(music_mp3),
                "-filter_complex", "[1:a]volume=0.12[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", str(out_mp4),
            ],
            check=True,
        )
    else:
        shutil.move(str(raw_concat), str(out_mp4))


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
    youtube = build("youtube", "v3", credentials=creds)

    status_obj = {"selfDeclaredMadeForKids": False}
    if publish_at_utc:
        status_obj["privacyStatus"] = "private"
        status_obj["publishAt"] = publish_at_utc
    else:
        status_obj["privacyStatus"] = "public"

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags[:15],
            "categoryId": "22",
            "defaultLanguage": "mr",
        },
        "status": status_obj,
    }

    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response["id"]

    if thumb_path and thumb_path.exists():
        youtube.thumbnails().set(
            videoId=video_id, media_body=MediaFileUpload(str(thumb_path))
        ).execute()

    return video_id


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["long", "short_morning", "short_afternoon"], required=True)
    parser.add_argument("--target-chars", type=int, default=5500)
    parser.add_argument("--publish-hour-ist", type=int, default=None)
    parser.add_argument("--publish-minute-ist", type=int, default=30)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    target_date = get_target_date(args.mode)
    date_str = f"{target_date.day} {MARATHI_MONTHS[target_date.month]} {target_date.year}"
    weekday_idx = target_date.weekday()
    weekday_mr = MARATHI_DAYS[weekday_idx]
    god_name, deity_filename = GOD_NAME_MAPPING[weekday_idx]
    gemini_voice, edge_voice = pick_voice(args.mode, target_date)
    is_vertical = args.mode != "long"
    font_path = find_devanagari_font()

    raw_bg = ASSETS_DIR / "backgrounds" / "celestial.mp4"
    chakra_png = ASSETS_DIR / "deities" / "chakra.png"
    deity_png = ASSETS_DIR / "deities" / deity_filename
    music_files = sorted((ASSETS_DIR / "music").glob("*.mp3"))
    music_mp3 = music_files[target_date.day % len(music_files)] if music_files else None

    print(f"Generating {args.mode} for {date_str} ({weekday_mr}) | Deity: {deity_filename} | Voice: {gemini_voice}")
    data = generate_content_with_gemini(args.mode, date_str, weekday_mr, god_name, args.target_chars)

    work_dir = Path("build_tmp")
    work_dir.mkdir(exist_ok=True)
    smooth_bg = work_dir / "bg_smooth.mp4"
    prepare_smooth_background(raw_bg, smooth_bg, is_vertical)

    segment_videos = []
    parts = data["parts"]
    total_parts = len(parts)
    for idx, part in enumerate(parts):
        print(f"Part {idx + 1}/{total_parts}: generating audio ({part.get('id', idx)})...")
        mp3_path = work_dir / f"seg_{idx:02d}.mp3"
        card_png = work_dir / f"card_{idx:02d}.png"
        seg_mp4 = work_dir / f"seg_{idx:02d}.mp4"

        duration = generate_segment_audio(part["narration"], gemini_voice, edge_voice, mp3_path)
        print(f"Part {idx + 1}/{total_parts}: audio ready ({duration:.1f}s), rendering video...")

        cta_text = ""
        if is_vertical and idx == len(parts) - 1:
            cta_text = "संपूर्ण १२ राशींसाठी खालील व्हिडिओ पहा"
        elif not is_vertical and idx == 7:
            cta_text = "तुमची रास कोणती? कमेंटमध्ये नक्की सांगा आणि लाईक करा!"
        elif not is_vertical and idx == len(parts) - 1:
            cta_text = f"लाईक, शेअर आणि सबस्क्राईब करा | {god_name}"

        render_highlight_overlay(
            part["heading"], part.get("highlights", []), card_png, is_vertical, font_path, cta_text=cta_text
        )

        rashi_idx = int(part.get("rashi_index", 0))
        zodiac_png = (ASSETS_DIR / "zodiac" / ZODIAC_FILES[rashi_idx - 1]) if 1 <= rashi_idx <= 12 else None

        build_segment_video(
            smooth_bg, deity_png, chakra_png, zodiac_png, card_png, mp3_path, duration, seg_mp4, is_vertical
        )
        segment_videos.append(seg_mp4)

    final_mp4 = work_dir / f"final_{args.mode}.mp4"
    assemble_with_music(segment_videos, music_mp3, final_mp4)

    thumb_path = None
    if args.mode == "long":
        thumb_path = work_dir / "thumbnail.png"
        render_marathi_thumbnail(
            date_str,
            weekday_mr,
            deity_png,
            chakra_png,
            thumb_path,
            font_path,
            hook_line=data.get("thumbnail_hook", ""),
            festival_badge=data.get("festival_badge", ""),
        )

    if args.dry_run:
        print(f"Dry run complete! Video: {final_mp4}")
        return

    publish_at_utc = compute_publish_at_utc(args.publish_hour_ist, args.publish_minute_ist)
    video_id = upload_to_youtube(
        final_mp4, thumb_path, data["title"], data["description"], data.get("tags", []), publish_at_utc
    )
    print(f"Uploaded successfully! Scheduled={publish_at_utc} | https://www.youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    main()
