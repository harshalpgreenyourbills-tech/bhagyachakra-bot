import argparse
import asyncio
import base64
import datetime
import json
import os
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
IST = pytz.timezone("Asia/Kolkata")
ASSETS_DIR = Path(__file__).resolve().parent / "assets"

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


def generate_content_with_gemini(
    mode: str, date_str: str, weekday_mr: str, god_name: str, target_chars: int = 5500
) -> dict:
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)

    if mode == "long":
        prompt = f"""
तुम्ही एक अनुभवी वैदिक ज्योतिषी आणि 'भाग्यचक्र' (Bhagya Chakra) YouTube चॅनेलचे स्क्रिप्ट लेखक आहात.
दिनांक: {date_str} | वार: {weekday_mr} | आजचे विशेष दैवत: {god_name}
एकूण स्क्रिप्टची लांबी अंदाजे {target_chars} अक्षरे असावी (५ ते ६ मिनिटांचा संतुलित व्हिडिओ).

खालील १५ भागांच्या अचूक JSON फॉरमॅटमध्येच पूर्ण मराठीत माहिती द्या (इतर कोणताही मजकूर लिहू नका):
- Part 1 (id: "intro"): चॅनेलचे स्वागत आणि {date_str} ({weekday_mr}) चे आध्यात्मिक महत्त्व.
- Part 2 (id: "panchang"): सविस्तर पंचांग (तिथी, नक्षत्र, योग, करण, शुभ वेळ, राहुकाळ).
- Part 3 ते 14 (id: "rashi_1" ते "rashi_12"): मेष ते मीन १२ राशी (प्रत्येक राशीत करिअर, आर्थिक स्थिती, आरोग्य, प्रेमजीवन आणि १ अचूक उपाय).
- Part 15 (id: "extro"): आशीर्वाद, सबस्क्राईब विनंती आणि शेवटी "{god_name}" चा जयघोष.

प्रत्येक भागासाठी स्क्रीनवर दाखवण्यासाठी ३ छोटे 'highlights' (प्रत्येकी ४-७ शब्दांचे ठळक मुद्दे, चिन्हांशिवाय) देखील द्या.

JSON फॉरमॅट:
{{
  "title": "{date_str} आजचे राशीभविष्य मराठी | {weekday_mr} पंचांग व १२ राशींचे भविष्य | Bhagya Chakra",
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
{date_str} ({weekday_mr}) साठी 'आजच्या ३ सर्वात भाग्यवान राशी आणि खास उपाय' यावर ३५-४० सेकंदांचा वेगवान मराठी YouTube Short बनवायचा आहे.
खालील JSON फॉरमॅटमध्ये ४ parts द्या (प्रत्येक राशीसाठी rashi_index 1 ते 12 मधील योग्य क्रमांक द्या):

{{
  "title": "{date_str} आजच्या ३ सर्वात भाग्यवान राशी 🔥 | आजचे राशीभविष्य #shorts #rashibhavishya",
  "description": "आजच्या दिवसातील ३ भाग्यवान राशी आणि खास उपाय. #shorts #marathishorts #rashibhavishya",
  "tags": ["shorts", "आजचे राशीभविष्य", "lucky rashi today", "मराठी राशीभविष्य"],
  "parts": [
    {{
      "id": "hook",
      "rashi_index": 0,
      "heading": "आजच्या ३ भाग्यवान राशी!",
      "highlights": ["दिनांक: {date_str}", "आज कोणाचे नशीब चमकणार?"],
      "narration": "नमस्कार! {date_str} च्या आजच्या दिवशी या तीन राशींचे नशीब सोन्यासारखे चमकणार आहे, तुमची रास आहे का पहा!"
    }},
    {{
      "id": "lucky_1",
      "rashi_index": 1,
      "heading": "१. पहिली भाग्यवान रास",
      "highlights": ["आर्थिक लाभाची सुवर्णसंधी", "अडकलेली कामे पूर्ण होणार"],
      "narration": "पहिली रास आणि आजचा मुख्य फायदा (२ छोटी वाक्ये)."
    }},
    {{
      "id": "lucky_2",
      "rashi_index": 5,
      "heading": "२. दुसरी भाग्यवान रास",
      "highlights": ["नोकरी-व्यवसायात मोठे यश", "मान-सन्मान वाढेल"],
      "narration": "दुसरी रास आणि आजचा मुख्य फायदा (२ छोटी वाक्ये)."
    }},
    {{
      "id": "lucky_3",
      "rashi_index": 9,
      "heading": "३. तिसरी रास व उपाय",
      "highlights": ["कुटुंबात आनंदाचे वातावरण", "आजचा खास उपाय करा"],
      "narration": "तिसरी रास, एक छोटा उपाय आणि सबस्क्राईब आवाहन (२-३ वाक्ये)."
    }}
  ]
}}
"""
    else:
        prompt = f"""
{date_str} ({weekday_mr}) साठी {god_name} विशेष उपासना, सण-उत्सव किंवा ज्योतिषीय उपाय यावर ३५-४० सेकंदांचा मराठी YouTube Short बनवायचा आहे.
खालील JSON फॉरमॅटमध्ये ३ parts द्या:

{{
  "title": "{weekday_mr} विशेष उपाय आणि सण-उत्सव माहिती ✨ | {date_str} #shorts #jyotish",
  "description": "{weekday_mr} विशेष ज्योतिषीय माहिती आणि सकारात्मक उपाय. #shorts #marathi #bhagyachakra",
  "tags": ["shorts", "ज्योतिष उपाय", "मराठी सण उत्सव", "Bhagya Chakra"],
  "parts": [
    {{
      "id": "intro",
      "rashi_index": 0,
      "heading": "{weekday_mr} विशेष महत्त्व",
      "highlights": ["दिनांक: {date_str}", "{god_name}"],
      "narration": "{weekday_mr} च्या दिवसाचे आध्यात्मिक महत्त्व सांगणारे २ आकर्षक वाक्ये."
    }},
    {{
      "id": "remedy",
      "rashi_index": 0,
      "heading": "आजचा प्रभावी उपाय",
      "highlights": ["सोपा घरगुती उपाय", "सकारात्मक ऊर्जा लाभेल"],
      "narration": "आज करायचा सोपा उपाय आणि कोणती काळजी घ्यावी (२-३ छोटी वाक्ये)."
    }},
    {{
      "id": "outro",
      "rashi_index": 0,
      "heading": "शुभ संदेश ✨",
      "highlights": ["दिवस मंगलमय जावो", "चॅनेलला Subscribe करा"],
      "narration": "तुमचा दिवस शुभ जावो! अशाच माहितीसाठी भाग्यचक्र चॅनेलला सबस्क्राईब करा. {god_name}!"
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
    communicate = edge_tts.Communicate(text, voice, rate="+2%")
    await communicate.save(str(out_mp3))


def generate_segment_audio(text: str, gemini_voice: str, edge_voice: str, out_audio: Path) -> float:
    """Generates natural Gemini TTS WAV converted to MP3, with edge-tts fallback."""
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)
    pcm_parts = []

    try:
        chunks = _split_text_chunks(text, 750)
        for chunk in chunks:
            response = client.models.generate_content(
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
        print(f"Gemini TTS fallback to edge-tts due to: {e}")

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
    heading: str, highlights: list[str], out_png: Path, is_vertical: bool, font_path: str
) -> None:
    """Renders a transparent PNG with a sleek glassmorphic highlight card (no square bullets!)."""
    width, height = (1080, 1920) if is_vertical else (1920, 1080)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if is_vertical:
        x1, y1, x2, y2 = 60, 1140, 1020, 1740
        title_size, body_size = 54, 42
    else:
        x1, y1, x2, y2 = 60, 690, 1280, 1020
        title_size, body_size = 44, 34

    draw.rounded_rectangle([x1, y1, x2, y2], radius=28, fill=(10, 14, 35, 205), outline=(235, 185, 65, 240), width=4)

    font_title = ImageFont.truetype(font_path, title_size) if font_path else ImageFont.load_default()
    font_body = ImageFont.truetype(font_path, body_size) if font_path else ImageFont.load_default()

    cy = y1 + 24
    for line in wrap_text(draw, heading, font_title, (x2 - x1) - 60):
        draw.text((x1 + 32, cy), line, fill=(255, 222, 110, 255), font=font_title)
        cy += title_size + 10

    draw.line([(x1 + 32, cy + 4), (x2 - 32, cy + 4)], fill=(235, 185, 65, 200), width=3)
    cy += 22

    for idx, h in enumerate(highlights[:3], start=1):
        clean_h = h.lstrip("•□- ").strip()
        for li, line in enumerate(wrap_text(draw, f"{idx}. {clean_h}", font_body, (x2 - x1) - 70)):
            px = x1 + 34 if li == 0 else x1 + 66
            draw.text((px, cy), line, fill=(245, 248, 255, 255), font=font_body)
            cy += body_size + 10
        cy += 6

    img.save(str(out_png), "PNG")


def render_marathi_thumbnail(
    date_str: str, weekday_mr: str, deity_png: Path, chakra_png: Path, out_png: Path, font_path: str
) -> None:
    width, height = 1280, 720
    img = Image.new("RGBA", (width, height), (8, 12, 34, 255))

    # Golden chakra + deity on the left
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

    f_huge = ImageFont.truetype(font_path, 165) if font_path else ImageFont.load_default()
    f_med = ImageFont.truetype(font_path, 96) if font_path else ImageFont.load_default()
    f_day = ImageFont.truetype(font_path, 118) if font_path else ImageFont.load_default()
    f_ban = ImageFont.truetype(font_path, 102) if font_path else ImageFont.load_default()

    draw.text((460, 45), day_num, fill=(255, 70, 70, 255), stroke_width=6, stroke_fill=(255, 255, 255, 255), font=f_huge)
    draw.text((685, 80), month_str, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(255, 60, 60, 255), font=f_med)
    draw.text((485, 265), weekday_mr, fill=(90, 255, 110, 255), stroke_width=5, stroke_fill=(255, 255, 255, 255), font=f_day)
    draw.rounded_rectangle([380, 505, 1245, 675], radius=24, fill=(180, 20, 20, 235), outline=(255, 215, 60, 255), width=5)
    draw.text((425, 520), "आजचे राशीभविष्य", fill=(255, 230, 80, 255), stroke_width=4, stroke_fill=(40, 0, 0, 255), font=f_ban)

    img.convert("RGB").save(str(out_png))


def build_segment_video(
    bg_video: Path,
    deity_png: Path,
    chakra_png: Path,
    zodiac_png: Path | None,
    card_png: Path,
    audio_path: Path,
    duration: float,
    out_mp4: Path,
    is_vertical: bool,
) -> None:
    width, height = (1080, 1920) if is_vertical else (1920, 1080)
    inputs = [
        "-stream_loop", "-1", "-i", str(bg_video),
        "-loop", "1", "-i", str(chakra_png),
        "-loop", "1", "-i", str(deity_png),
        "-loop", "1", "-i", str(card_png),
    ]

    if is_vertical:
        fc = (
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1[bg];"
            f"[1:v]scale=700:700,rotate=2*PI*t/20:c=none:ow=700:oh=700[chk];"
            f"[bg][chk]overlay=(W-w)/2:80[bg1];"
            f"[2:v]scale=520:-1[deity];"
            f"[bg1][deity]overlay=(W-w)/2:140[bg2];"
        )
        if zodiac_png and zodiac_png.exists():
            inputs.extend(["-loop", "1", "-i", str(zodiac_png)])
            fade_out_start = max(0.5, duration - 0.5)
            fc += (
                f"[4:v]scale=480:-1,format=rgba,"
                f"fade=t=in:st=0:d=0.6:alpha=1,fade=t=out:st={fade_out_start:.2f}:d=0.5:alpha=1[zod];"
                f"[bg2][zod]overlay=(W-w)/2:640[bg3];"
            )
            last_v = "bg3"
        else:
            last_v = "bg2"
        fc += f"[{last_v}][3:v]overlay=0:0[vout]"
    else:
        fc = (
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1[bg];"
            f"[1:v]scale=760:760,rotate=2*PI*t/20:c=none:ow=760:oh=760[chk];"
            f"[bg][chk]overlay=W-w+40:30[bg1];"
            f"[2:v]scale=-1:820[deity];"
            f"[bg1][deity]overlay=W-w-40:H-h[bg2];"
        )
        if zodiac_png and zodiac_png.exists():
            inputs.extend(["-loop", "1", "-i", str(zodiac_png)])
            fade_out_start = max(0.5, duration - 0.5)
            fc += (
                f"[4:v]scale=-1:560,format=rgba,"
                f"fade=t=in:st=0:d=0.6:alpha=1,fade=t=out:st={fade_out_start:.2f}:d=0.5:alpha=1[zod];"
                f"[bg2][zod]overlay=90:70[bg3];"
            )
            last_v = "bg3"
        else:
            last_v = "bg2"
        fc += f"[{last_v}][3:v]overlay=0:0[vout]"

    audio_idx = 5 if (zodiac_png and zodiac_png.exists()) else 4
    cmd = [
        FFMPEG_EXE, "-y",
        *inputs,
        "-i", str(audio_path),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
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

    bg_video = ASSETS_DIR / "backgrounds" / "celestial.mp4"
    chakra_png = ASSETS_DIR / "deities" / "chakra.png"
    deity_png = ASSETS_DIR / "deities" / deity_filename
    music_files = sorted((ASSETS_DIR / "music").glob("*.mp3"))
    music_mp3 = music_files[target_date.day % len(music_files)] if music_files else None

    print(f"Generating {args.mode} for {date_str} ({weekday_mr}) | Deity: {deity_filename} | Voice: {gemini_voice}")
    data = generate_content_with_gemini(args.mode, date_str, weekday_mr, god_name, args.target_chars)

    work_dir = Path("build_tmp")
    work_dir.mkdir(exist_ok=True)
    segment_videos = []

    for idx, part in enumerate(data["parts"]):
        mp3_path = work_dir / f"seg_{idx:02d}.mp3"
        card_png = work_dir / f"card_{idx:02d}.png"
        seg_mp4 = work_dir / f"seg_{idx:02d}.mp4"

        duration = generate_segment_audio(part["narration"], gemini_voice, edge_voice, mp3_path)
        render_highlight_overlay(part["heading"], part.get("highlights", []), card_png, is_vertical, font_path)

        rashi_idx = int(part.get("rashi_index", 0))
        zodiac_png = (ASSETS_DIR / "zodiac" / ZODIAC_FILES[rashi_idx - 1]) if 1 <= rashi_idx <= 12 else None

        build_segment_video(
            bg_video, deity_png, chakra_png, zodiac_png, card_png, mp3_path, duration, seg_mp4, is_vertical
        )
        segment_videos.append(seg_mp4)

    final_mp4 = work_dir / f"final_{args.mode}.mp4"
    assemble_with_music(segment_videos, music_mp3, final_mp4)

    thumb_path = None
    if args.mode == "long":
        thumb_path = work_dir / "thumbnail.png"
        render_marathi_thumbnail(date_str, weekday_mr, deity_png, chakra_png, thumb_path, font_path)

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
