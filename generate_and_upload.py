import argparse
import asyncio
import datetime
import json
import os
import random
import subprocess
import time
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import pytz
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFont

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
IST = pytz.timezone("Asia/Kolkata")

MARATHI_MONTHS = {
    1: "जानेवारी", 2: "फेब्रुवारी", 3: "मार्च", 4: "एप्रिल",
    5: "मे", 6: "जून", 7: "जुलै", 8: "ऑगस्ट",
    9: "सप्टेंबर", 10: "ऑक्टोबर", 11: "नोव्हेंबर", 12: "डिसेंबर",
}

MARATHI_DAYS = {
    0: "सोमवार", 1: "मंगळवार", 2: "बुधवार", 3: "गुरुवार",
    4: "शुक्रवार", 5: "शनिवार", 6: "रविवार",
}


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


def pick_voice(mode: str, target_date: datetime.datetime) -> str:
    if mode == "short_morning":
        return "mr-IN-AarohiNeural"
    if mode == "short_afternoon":
        return "mr-IN-ManoharNeural"
    return "mr-IN-AarohiNeural" if target_date.day % 2 == 0 else "mr-IN-ManoharNeural"


def generate_content_with_gemini(mode: str, date_str: str, weekday_mr: str) -> dict:
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)

    if mode == "long":
        prompt = f"""
तुम्ही एक अनुभवी मराठी ज्योतिषी आहात. {date_str} ({weekday_mr}) साठी 'भाग्यचक्र' YouTube चॅनेलवर ४ ते ५ मिनिटांचा व्हिडिओ बनवायचा आहे.
पूर्णपणे ओरिजिनल, सकारात्मक आणि वाचनीय मराठीत खालील JSON फॉरमॅटमध्ये माहिती द्या (इतर कोणताही मजकूर लिहू नका):

{{
  "title": "{date_str} आजचे राशीभविष्य मराठी | {weekday_mr} पंचांग व १२ राशींचे भविष्य | Bhagya Chakra",
  "description": "YouTube साठी SEO-friendly मराठी वर्णन (३-४ ओळी + हॅशटॅग्स)",
  "tags": ["आजचे राशीभविष्य", "मराठी राशीभविष्य", "Bhagya Chakra", "Daily Horoscope Marathi", "Aajche Rashibhavishya"],
  "thumbnail_headline": "मोठ्या अक्षरात लहान मथळा (उदा. {date_str} राशीभविष्य)",
  "slides": [
    {{
      "heading": "आजचे पंचांग व शुभ वेळ ({date_str})",
      "bullet_points": ["वार: {weekday_mr}", "आजचा शुभ मंत्र / नियम", "आजचा खास उपाय"],
      "narration": "प्रेक्षकांचे स्वागत करून आजच्या दिवसाचे महत्त्व आणि एक खास उपाय सांगणारे ४-५ वाक्यांचे निवेदन."
    }},
    {{
      "heading": "मेष, वृषभ, मिथुन राशी",
      "bullet_points": ["मेष: करिअर व धन स्थिती", "वृषभ: कौटुंबिक व आरोग्य", "मिथुन: शुभ रंग व अंक"],
      "narration": "मेष, वृषभ आणि मिथुन राशींचे सविस्तर, ओरिजिनल आणि सकारात्मक राशीभविष्य (प्रत्येकी ३-४ वाक्ये)."
    }},
    {{
      "heading": "कर्क, सिंह, कन्या राशी",
      "bullet_points": ["कर्क: आजची संधी", "सिंह: सावधगिरीचा सल्ला", "कन्या: शुभ उपाय"],
      "narration": "कर्क, सिंह आणि कन्या राशींचे सविस्तर राशीभविष्य (प्रत्येकी ३-४ वाक्ये)."
    }},
    {{
      "heading": "तूळ, वृश्चिक, धनु राशी",
      "bullet_points": ["तूळ: आर्थिक लाभ", "वृश्चिक: नातेसंबंध", "धनु: प्रवास व शिक्षण"],
      "narration": "तूळ, वृश्चिक आणि धनु राशींचे सविस्तर राशीभविष्य (प्रत्येकी ३-४ वाक्ये)."
    }},
    {{
      "heading": "मकर, कुंभ, मीन राशी",
      "bullet_points": ["मकर: कार्यक्षेत्र", "कुंभ: आरोग्य व मनःशांती", "मीन: शुभ रंग व टीप"],
      "narration": "मकर, कुंभ आणि मीन राशींचे सविस्तर राशीभविष्य आणि चॅनेल सबस्क्राईब करण्याचे आवाहन."
    }}
  ]
}}
"""
    elif mode == "short_morning":
        prompt = f"""
{date_str} ({weekday_mr}) साठी 'आजच्या ३ सर्वात भाग्यवान राशी आणि खास उपाय' या विषयावर ३५-४० सेकंदांचा वेगवान व आकर्षक मराठी YouTube Short बनवायचा आहे.
व्हिडिओत ४ बदलते सीन्स असतील. प्रत्येक स्लाईडवर मजकूर छोटा आणि वाचायला सोपा ठेवा. खालील JSON फॉरमॅटमध्येच उत्तर द्या:

{{
  "title": "{date_str} आजच्या ३ सर्वात भाग्यवान राशी 🔥 | आजचे राशीभविष्य #shorts #rashibhavishya",
  "description": "आजच्या दिवसातील ३ भाग्यवान राशी आणि खास उपाय. #shorts #marathishorts #rashibhavishya",
  "tags": ["shorts", "आजचे राशीभविष्य", "lucky rashi today", "मराठी राशीभविष्य"],
  "slides": [
    {{
      "heading": "आजच्या ३ भाग्यवान राशी!",
      "bullet_points": ["तारीख: {date_str}", "आज कोणाचे नशीब चमकणार?"],
      "narration": "नमस्कार! {date_str} च्या आजच्या दिवशी या ३ राशींचे नशीब सोन्यासारखे चमकणार आहे, तुमची रास आहे का ते पहा!"
    }},
    {{
      "heading": "१. पहिली भाग्यवान रास",
      "bullet_points": ["नवीन आर्थिक संधी", "अडकलेली कामे पूर्ण होणार"],
      "narration": "पहिली भाग्यवान रास आणि त्यांच्यासाठी आजचा सर्वात मोठा फायदा (२ छोटी वाक्ये)."
    }},
    {{
      "heading": "२. दुसरी आणि तिसरी रास",
      "bullet_points": ["दुसरी रास: कामात यश", "तिसरी रास: शुभ बातमी"],
      "narration": "दुसऱ्या आणि तिसऱ्या भाग्यवान राशींची नावे व आजचा मुख्य लाभ (२-३ छोटी वाक्ये)."
    }},
    {{
      "heading": "आजचा अचूक उपाय ✨",
      "bullet_points": ["दिवस शुभ जाण्यासाठी सोपा उपाय", "रोजच्या भविष्यासाठी Subscribe करा!"],
      "narration": "आजचा दिवस अधिक शुभ करण्यासाठी हा छोटा उपाय नक्की करा आणि चॅनेलला सबस्क्राईब करायला विसरू नका!"
    }}
  ]
}}
"""
    else:
        prompt = f"""
{date_str} ({weekday_mr}) साठी वार विशेष किंवा सण-उत्सव व ज्योतिषीय टीप यावर ३५-४० सेकंदांचा आकर्षक मराठी YouTube Short बनवायचा आहे.
व्हिडिओत ३ बदलते सीन्स असतील. खालील JSON फॉरमॅटमध्येच उत्तर द्या:

{{
  "title": "{weekday_mr} विशेष उपाय आणि सण-उत्सव माहिती ✨ | {date_str} #shorts #jyotish",
  "description": "{weekday_mr} विशेष ज्योतिषीय माहिती आणि सकारात्मक उपाय. #shorts #marathi #bhagyachakra",
  "tags": ["shorts", "ज्योतिष उपाय", "मराठी सण उत्सव", "Bhagya Chakra"],
  "slides": [
    {{
      "heading": "{weekday_mr} विशेष महत्त्व",
      "bullet_points": ["तारीख: {date_str}", "आजचा शुभ संकेत"],
      "narration": "{weekday_mr} च्या दिवसाचे आध्यात्मिक महत्त्व सांगणारे २ आकर्षक वाक्ये."
    }},
    {{
      "heading": "आज नक्की काय करावे?",
      "bullet_points": ["सोपा व प्रभावी उपाय", "कोणती काळजी घ्यावी"],
      "narration": "आज करायचा सोपा उपाय आणि टाळायची गोष्ट (२-३ छोटी वाक्ये)."
    }},
    {{
      "heading": "शुभ संदेश ✨",
      "bullet_points": ["सकारात्मक विचार", "चॅनेलला Subscribe करा!"],
      "narration": "तुमचा आजचा दिवस मंगलमय जावो! अशाच माहितीसाठी भाग्यचक्र चॅनेलला सबस्क्राईब करा."
    }}
  ]
}}
"""

    models_to_try = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
    last_error = None
    for model_name in models_to_try:
        for attempt in range(3):
            try:
                print(f"Trying model: {model_name} (attempt {attempt + 1})")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json"},
                )
                return json.loads(response.text)
            except Exception as e:
                last_error = e
                print(f"Model {model_name} failed: {e}")
                time.sleep(20)
    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")


async def generate_tts(text: str, voice: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text, voice, rate="+6%")
    await communicate.save(str(out_mp3))


def get_audio_duration(audio_path: Path) -> float:
    return float(MP3(str(audio_path)).info.length)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines = []
    current = ""
    for w in words:
        test = f"{current} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


def render_slide_image(
    heading: str, bullets: list[str], out_png: Path, is_vertical: bool, font_path: str, scene_idx: int = 0
) -> None:
    width, height = (1080, 1920) if is_vertical else (1920, 1080)
    img = Image.new("RGB", (width, height), color=(10, 12, 34))
    draw = ImageDraw.Draw(img)

    # Cosmic vertical gradient
    palettes = [
        ((12, 14, 42), (42, 18, 68)),
        ((16, 20, 48), (22, 48, 76)),
        ((26, 14, 44), (58, 22, 54)),
        ((10, 26, 42), (24, 52, 66)),
    ]
    top_c, bot_c = palettes[scene_idx % len(palettes)]
    for y_pos in range(0, height, 4):
        ratio = y_pos / height
        r = int(top_c[0] + (bot_c[0] - top_c[0]) * ratio)
        g = int(top_c[1] + (bot_c[1] - top_c[1]) * ratio)
        b = int(top_c[2] + (bot_c[2] - top_c[2]) * ratio)
        draw.rectangle([0, y_pos, width, y_pos + 4], fill=(r, g, b))

    # Decorative stars
    rng = random.Random(scene_idx + 101)
    for _ in range(70):
        sx = rng.randint(20, width - 20)
        sy = rng.randint(20, height - 20)
        sr = rng.randint(2, 5)
        star_color = (255, 225, 130) if rng.random() > 0.6 else (200, 215, 255)
        draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=star_color)

    margin = 70 if not is_vertical else 65
    top_pad = 120 if not is_vertical else 260
    bot_pad = 120 if not is_vertical else 280

    # Glowing card
    draw.rounded_rectangle(
        [margin, top_pad, width - margin, height - bot_pad],
        radius=36,
        fill=(18, 22, 52),
        outline=(235, 185, 65),
        width=6,
    )

    title_size = 66 if not is_vertical else 64
    body_size = 46 if not is_vertical else 46
    brand_size = 36

    if font_path:
        font_title = ImageFont.truetype(font_path, title_size)
        font_body = ImageFont.truetype(font_path, body_size)
        font_brand = ImageFont.truetype(font_path, brand_size)
    else:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()
        font_brand = ImageFont.load_default()

    # Golden pill badge
    badge_y = top_pad - 32
    draw.rounded_rectangle(
        [margin + 45, badge_y, margin + 590, badge_y + 64],
        radius=32,
        fill=(235, 185, 65),
    )
    draw.text((margin + 75, badge_y + 12), "भाग्यचक्र | आजचे राशीभविष्य", fill=(18, 20, 42), font=font_brand)

    # Heading
    y = top_pad + 95
    for line in wrap_text(draw, heading, font_title, width - 2 * margin - 110):
        draw.text((margin + 55, y), line, fill=(255, 232, 145), font=font_title)
        y += title_size + 20

    draw.line([(margin + 55, y + 12), (width - margin - 55, y + 12)], fill=(235, 185, 65), width=4)
    y += 55

    # Bullets
    for b in bullets:
        for idx, line in enumerate(wrap_text(draw, f"• {b}", font_body, width - 2 * margin - 130)):
            prefix_x = margin + 65 if idx == 0 else margin + 100
            draw.text((prefix_x, y), line, fill=(245, 248, 255), font=font_body)
            y += body_size + 20
        y += 28

    img.save(str(out_png))


def render_thumbnail(headline: str, out_png: Path, font_path: str) -> None:
    width, height = 1280, 720
    img = Image.new("RGB", (width, height), color=(15, 18, 40))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, width - 20, height - 20], outline=(255, 200, 60), width=8)

    font_big = ImageFont.truetype(font_path, 76) if font_path else ImageFont.load_default()
    font_sub = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default()

    y = 200
    for line in wrap_text(draw, headline, font_big, width - 140):
        draw.text((70, y), line, fill=(255, 215, 70), font=font_big)
        y += 95

    draw.text((70, y + 30), "मेष ते मीन १२ राशींचे अचूक भविष्य व उपाय", fill=(255, 255, 255), font=font_sub)
    img.save(str(out_png))


def assemble_video(segment_videos: list[Path], out_mp4: Path) -> None:
    concat_file = out_mp4.parent / "concat.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for seg in segment_videos:
            f.write(f"file '{seg.resolve()}'\n")

    subprocess.run(
        [
            FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_file), "-c", "copy", str(out_mp4)
        ],
        check=True,
    )


def upload_to_youtube(
    video_path: Path, thumb_path: Path | None, title: str, description: str, tags: list[str]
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

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags[:15],
            "categoryId": "22",
            "defaultLanguage": "mr",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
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
    parser.add_argument("--dry-run", action="store_true", help="Generate video locally without uploading")
    args = parser.parse_args()

    target_date = get_target_date(args.mode)
    date_str = f"{target_date.day} {MARATHI_MONTHS[target_date.month]} {target_date.year}"
    weekday_mr = MARATHI_DAYS[target_date.weekday()]
    voice = pick_voice(args.mode, target_date)
    is_vertical = args.mode != "long"
    width, height = (1080, 1920) if is_vertical else (1920, 1080)
    font_path = find_devanagari_font()

    print(f"Generating {args.mode} for {date_str} ({weekday_mr}) using voice {voice}...")
    data = generate_content_with_gemini(args.mode, date_str, weekday_mr)

    work_dir = Path("build_tmp")
    work_dir.mkdir(exist_ok=True)
    segment_videos = []

    for idx, slide in enumerate(data["slides"]):
        mp3_path = work_dir / f"seg_{idx}.mp3"
        png_path = work_dir / f"seg_{idx}.png"
        seg_mp4 = work_dir / f"seg_{idx}.mp4"

        asyncio.run(generate_tts(slide["narration"], voice, mp3_path))
        duration = get_audio_duration(mp3_path)
        render_slide_image(slide["heading"], slide["bullet_points"], png_path, is_vertical, font_path, scene_idx=idx)

        vf = (
            f"scale={width*2}:{height*2},"
            f"zoompan=z='min(zoom+0.0006,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps=25"
        )
        subprocess.run(
            [
                FFMPEG_EXE, "-y", "-loop", "1", "-i", str(png_path),
                "-i", str(mp3_path), "-vf", vf,
                "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p",
                "-t", f"{duration:.2f}", str(seg_mp4),
            ],
            check=True,
        )
        segment_videos.append(seg_mp4)

    final_mp4 = work_dir / f"final_{args.mode}.mp4"
    assemble_video(segment_videos, final_mp4)

    thumb_path = None
    if args.mode == "long":
        thumb_path = work_dir / "thumbnail.png"
        render_thumbnail(data.get("thumbnail_headline", data["title"]), thumb_path, font_path)

    if args.dry_run:
        print(f"Dry run complete. Video saved at: {final_mp4}")
        return

    video_id = upload_to_youtube(
        final_mp4, thumb_path, data["title"], data["description"], data.get("tags", [])
    )
    print(f"Uploaded successfully! Video URL: https://www.youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    main()
