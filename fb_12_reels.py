import asyncio
import datetime
import json
import os
import random
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import pytz
import requests
from google import genai
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

IST = pytz.timezone("Asia/Kolkata")
ASSETS_DIR = Path("assets")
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
RASHI_NAMES = [
    ("मेष", "ram aries zodiac"), ("वृषभ", "bull taurus zodiac"), ("मिथुन", "gemini zodiac"),
    ("कर्क", "cancer crab zodiac"), ("सिंह", "lion leo zodiac"), ("कन्या", "virgo zodiac"),
    ("तुळ", "libra scales zodiac"), ("वृश्चिक", "scorpio zodiac"), ("धनु", "sagittarius zodiac"),
    ("मकर", "capricorn zodiac"), ("कुंभ", "aquarius zodiac"), ("मीन", "pisces fish zodiac"),
]
ZODIAC_FILES = [
    "01_mesh.png", "02_vrishabh.png", "03_mithun.png", "04_kark.png",
    "05_singh.png", "06_kanya.png", "07_tula.png", "08_vrishchik.png",
    "09_dhanu.png", "10_makar.png", "11_kumbh.png", "12_meen.png",
]
BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
}


def find_devanagari_font() -> str:
    for path in (
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf",
    ):
        if os.path.exists(path):
            return path
    return ""


def send_telegram_alert(message: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram alert skipped (missing token/chat_id).")
        return
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": message},
            timeout=20,
        )
        if not r.ok:
            print(f"Telegram alert note ({r.status_code}): {r.text[:200]}")
    except Exception as exc:
        print(f"Telegram alert note: {exc}")


def send_telegram_video(video_path: Path, caption: str) -> None:
    """Sends a video directly to Telegram group via sendVideo (0 MB GitHub storage)."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram video skipped (missing token/chat_id).")
        return
    for attempt in range(2):
        try:
            with open(video_path, "rb") as vf:
                r = requests.post(
                    f"https://api.telegram.org/bot{token}/sendVideo",
                    data={"chat_id": chat_id, "caption": caption, "supports_streaming": "true"},
                    files={"video": (video_path.name, vf, "video/mp4")},
                    timeout=90,
                )
            if r.ok:
                print(f"Sent to Telegram: {video_path.name}")
                return
            print(f"Telegram sendVideo attempt {attempt + 1} failed ({r.status_code}): {r.text[:200]}")
        except Exception as exc:
            print(f"Telegram sendVideo attempt {attempt + 1} note: {exc}")
        time.sleep(8)


def fetch_pixabay_celestial_videos(out_dir: Path, count: int = 4) -> list[Path]:
    """Fetches celestial/galaxy stock clips from Pixabay API via requests; falls back to local assets or photo Ken Burns."""
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    downloaded = []
    if api_key:
        try:
            q = urllib.parse.quote("galaxy stars space nebula")
            url = f"https://pixabay.com/api/videos/?key={api_key}&q={q}&per_page=10"
            resp = requests.get(url, headers=BROWSER_HEADERS, timeout=20)
            resp.raise_for_status()
            hits = resp.json().get("hits", [])
            random.shuffle(hits)
            for idx, hit in enumerate(hits[:count]):
                vids = hit.get("videos", {})
                vurl = (vids.get("medium") or vids.get("small") or {}).get("url")
                if not vurl:
                    continue
                dest = out_dir / f"pixabay_bg_{idx}.mp4"
                vresp = requests.get(vurl, headers=BROWSER_HEADERS, timeout=45)
                vresp.raise_for_status()
                dest.write_bytes(vresp.content)
                downloaded.append(dest)
                print(f"Downloaded Pixabay clip: {dest.name}")
        except Exception as e:
            print(f"Pixabay video fetch note: {e}")
    if not downloaded:
        downloaded = sorted((ASSETS_DIR / "backgrounds").glob("*.mp4"))
    if not downloaded:
        tpls = sorted((ASSETS_DIR / "thumbnail_templates").glob("*.*"))
        if tpls:
            fb_vid = out_dir / "photo_fallback_bg.mp4"
            subprocess.run(
                [
                    FFMPEG_EXE, "-y", "-loop", "1", "-i", str(random.choice(tpls)), "-t", "35",
                    "-vf", "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='min(zoom+0.001,1.15)':d=840:s=1080x1920:fps=24",
                    "-an", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(fb_vid),
                ],
                check=True,
            )
            downloaded = [fb_vid]
    return downloaded


def fetch_rashi_icon(rashi_idx: int, query: str, out_dir: Path) -> Path:
    fallback = ASSETS_DIR / "zodiac" / ZODIAC_FILES[rashi_idx]
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if api_key:
        try:
            q = urllib.parse.quote(query)
            url = f"https://pixabay.com/api/?key={api_key}&q={q}&image_type=illustration&per_page=3"
            resp = requests.get(url, headers=BROWSER_HEADERS, timeout=15)
            resp.raise_for_status()
            hits = resp.json().get("hits", [])
            if hits and hits[0].get("webformatURL"):
                dest = out_dir / f"stock_rashi_{rashi_idx:02d}.jpg"
                iresp = requests.get(hits[0]["webformatURL"], headers=BROWSER_HEADERS, timeout=20)
                iresp.raise_for_status()
                dest.write_bytes(iresp.content)
                return dest
        except Exception:
            pass
    return fallback


async def _tts(text: str, out_mp3: Path) -> None:
    comm = edge_tts.Communicate(text, "mr-IN-ManoharNeural", rate="+15%", pitch="-4Hz")
    await comm.save(str(out_mp3))


def make_audio(text: str, out_mp3: Path) -> float:
    raw = out_mp3.with_name(f"{out_mp3.stem}_raw.mp3")
    asyncio.run(_tts(text, raw))
    subprocess.run(
        [FFMPEG_EXE, "-y", "-i", str(raw), "-af", "highpass=f=80,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-16:TP=-1.5:LRA=9", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    raw.unlink(missing_ok=True)
    return float(MP3(str(out_mp3)).info.length)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        cand = f"{cur} {w}".strip()
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_reel_card(rashi: str, date_str: str, good_pt: str, alert_pt: str, tip_pt: str, out_png: Path, font_path: str) -> None:
    img = Image.new("RGBA", (960, 740), (10, 14, 35, 220))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 959, 739], radius=34, fill=(10, 14, 35, 225), outline=(235, 185, 65, 255), width=5)
    f_hdr = ImageFont.truetype(font_path, 52) if font_path else ImageFont.load_default()
    f_sub = ImageFont.truetype(font_path, 34) if font_path else ImageFont.load_default()
    f_body = ImageFont.truetype(font_path, 36) if font_path else ImageFont.load_default()
    d.text((38, 26), f"{rashi} राशी | {date_str}", fill=(255, 222, 110, 255), font=f_hdr)
    d.line([(36, 98), (924, 98)], fill=(235, 185, 65, 210), width=3)

    y = 122
    items = [
        ("शुभ संकेत:", good_pt, (120, 245, 155, 255)),
        ("सावधान रहा:", alert_pt, (255, 140, 120, 255)),
        ("आजची टीप:", tip_pt, (255, 225, 110, 255)),
    ]
    for lbl, val, col in items:
        d.text((40, y), lbl, fill=col, font=f_sub)
        y += 46
        for ln in wrap_text(d, val, f_body, 875)[:3]:
            d.text((42, y), ln, fill=(245, 248, 255, 255), font=f_body)
            y += 46
        y += 18
    img.save(str(out_png), "PNG")


def build_single_reel(bg_mp4: Path, rashi_img: Path, card_png: Path, audio_mp3: Path, music_mp3: Path | None, duration: float, out_mp4: Path) -> None:
    inputs = ["-stream_loop", "-1", "-i", str(bg_mp4), "-loop", "1", "-i", str(rashi_img), "-loop", "1", "-i", str(card_png), "-i", str(audio_mp3)]
    fc = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[bg];"
        "[1:v]scale=420:-1,format=rgba[ricon];"
        "[bg][ricon]overlay=(W-w)/2:150[v1];"
        "[2:v]format=rgba,fade=t=in:st=0.4:d=0.4:alpha=1[card];"
        "[v1][card]overlay=60:720[vout]"
    )
    raw_mp4 = out_mp4.with_name(f"{out_mp4.stem}_raw.mp4")
    subprocess.run([
        FFMPEG_EXE, "-y", *inputs, "-filter_complex", fc,
        "-map", "[vout]", "-map", "3:a", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-r", "24", "-threads", "0", "-t", f"{duration:.2f}", str(raw_mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if music_mp3 and music_mp3.exists():
        subprocess.run([
            FFMPEG_EXE, "-y", "-i", str(raw_mp4), "-stream_loop", "-1", "-i", str(music_mp3),
            "-filter_complex", "[1:a]volume=0.14[br];[br][0:a]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=350[bgm];[0:a][bgm]amix=inputs=2:duration=first:normalize=0[aout]",
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raw_mp4.unlink(missing_ok=True)
    else:
        raw_mp4.rename(out_mp4)


def main():
    target_dt = datetime.datetime.now(IST) + datetime.timedelta(days=1)
    date_str = f"{target_dt.day} {MARATHI_MONTHS[target_dt.month]} {target_dt.year}"
    weekday_mr = MARATHI_DAYS[target_dt.weekday()]
    send_telegram_alert(f"🎬 १२ राशींचे स्वतंत्र FB Reels तयार होत आहेत ({date_str} | {weekday_mr})...")

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
तुम्ही 'भाग्यचक्र' फेसबुक पेजसाठी उद्याच्या {date_str} ({weekday_mr}) चे मेष ते मीन १२ राशींचे स्वतंत्र १२ Reels लिहीत आहात.
प्रत्येक Reel साठी २५–३० सेकंदांचे शुद्ध नैसर्गिक मराठीत (इमोजीशिवाय) निवेदन द्या:
- सुरुवातीला २ सेकंद हुक, नंतर १ चांगला मुद्दा (good_point), १ महत्त्वाचा अलर्ट (alert), १ अचूक टीप (tip), आणि शेवटी फेसबुक CTA: "अशाच रोजच्या अचूक राशीभविष्यासाठी पेजला फॉलो, लाईक आणि शेअर नक्की करा."

JSON परत करा:
{{"reels": [{{"rashi": "मेष", "good_point": "...", "alert": "...", "tip": "...", "narration": "..."}}]}}
"""
    resp = None
    for m_name in ("gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"):
        try:
            resp = client.models.generate_content(model=m_name, contents=prompt, config={"response_mime_type": "application/json"})
            if resp and resp.text:
                break
        except Exception as fe:
            print(f"FB Reels model {m_name} failed: {fe}")
    if not resp or not resp.text:
        raise RuntimeError("All Gemini text models failed for FB 12 Reels")
    reels = json.loads(resp.text).get("reels", [])

    work_dir = Path("fb_reels_out")
    work_dir.mkdir(exist_ok=True)
    bg_clips = fetch_pixabay_celestial_videos(work_dir, count=4)
    music_files = sorted((ASSETS_DIR / "music").glob("*.mp3"))
    music_mp3 = music_files[target_dt.day % len(music_files)] if music_files else None
    font_path = find_devanagari_font()

    for idx, item in enumerate(reels[:12]):
        r_name, r_query = RASHI_NAMES[idx]
        mp3_p = work_dir / f"r_{idx:02d}.mp3"
        png_p = work_dir / f"r_{idx:02d}.png"
        out_p = work_dir / f"{idx+1:02d}_{r_name}_reel.mp4"
        dur = make_audio(item["narration"], mp3_p)
        render_reel_card(r_name, date_str, item["good_point"], item["alert"], item["tip"], png_p, font_path)
        r_icon = fetch_rashi_icon(idx, r_query, work_dir)
        bg = bg_clips[idx % len(bg_clips)]
        build_single_reel(bg, r_icon, png_p, mp3_p, music_mp3, dur, out_p)
        print(f"Built Reel {idx + 1}/12: {out_p.name}")
        cap = (
            f"🔮 {r_name} राशी | {date_str} ({weekday_mr})\n"
            f"✨ {item['good_point']}\n"
            f"#राशीभविष्य #{r_name}राशी #भाग्यचक्र #मराठीरील्स"
        )
        send_telegram_video(out_p, cap)
        time.sleep(2.5)

    send_telegram_alert(f"✅ उद्याच्या ({date_str}) सर्व १२ राशींचे FB Reels पाठवले आहेत! (0 MB GitHub Storage)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        send_telegram_alert(f"❌ १२ FB Reels वर्कफ्लो फेल झाला!\n⚠️ {str(exc)[:250]}")
        raise
