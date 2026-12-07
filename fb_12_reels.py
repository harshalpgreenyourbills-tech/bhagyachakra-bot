import asyncio
import datetime
import json
import os
import random
import subprocess
import sys
import time
<<<<<<< HEAD
=======
import urllib.parse
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13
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
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
    "तुळ", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन",
]
ZODIAC_ICON_FILES = [
    "01_mesh_icon.png", "02_vrishabh_icon.png", "03_mithun_icon.png", "04_kark_icon.png",
    "05_singh_icon.png", "06_kanya_icon.png", "07_tula_icon.png", "08_vrishchik_icon.png",
    "09_dhanu_icon.png", "10_makar_icon.png", "11_kumbh_icon.png", "12_meen_icon.png",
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
<<<<<<< HEAD
        requests.post(
=======
        r = requests.post(
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": message},
            timeout=20,
        )
<<<<<<< HEAD
=======
        if not r.ok:
            print(f"Telegram alert note ({r.status_code}): {r.text[:200]}")
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13
    except Exception as exc:
        print(f"Telegram alert note: {exc}")


def send_telegram_video(video_path: Path, caption: str) -> None:
<<<<<<< HEAD
=======
    """Sends a video directly to Telegram group via sendVideo (0 MB GitHub storage)."""
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram video skipped (missing token/chat_id).")
        return
    for attempt in range(2):
<<<<<<< HEAD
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


def prepare_reel_backgrounds(work_dir: Path) -> list[Path]:
    """Pre-standardizes local assets/backgrounds/*.mp4 to low-RAM 1080x1920 24fps clips (with photo fallback)."""
    raw_list = sorted((ASSETS_DIR / "backgrounds").glob("*.mp4"))
    random.shuffle(raw_list)
    prepared = []
    for idx, src in enumerate(raw_list[:4]):
        out_p = work_dir / f"smooth_bg_{idx}.mp4"
        res = subprocess.run(
            [
                FFMPEG_EXE, "-y", "-t", "40", "-i", str(src),
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,eq=brightness=-0.04",
                "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "24",
                str(out_p),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if res.returncode == 0 and out_p.exists():
            prepared.append(out_p)
    if not prepared:
        tpls = sorted((ASSETS_DIR / "thumbnail_templates").glob("*.*"))
        if tpls:
            fb_vid = work_dir / "photo_fallback_bg.mp4"
=======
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
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13
            subprocess.run(
                [
                    FFMPEG_EXE, "-y", "-loop", "1", "-i", str(random.choice(tpls)), "-t", "35",
                    "-vf", "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='min(zoom+0.001,1.15)':d=840:s=1080x1920:fps=24",
                    "-an", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(fb_vid),
                ],
                check=True,
            )
<<<<<<< HEAD
            prepared = [fb_vid]
    return prepared
=======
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
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13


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


def render_stage_layers(
    rashi: str,
    date_str: str,
    title: str,
    title_color: tuple[int, int, int, int],
    body_text: str,
    prefix: Path,
    font_path: str,
    include_fb_cta: bool = False,
) -> tuple[Path, list[Path]]:
    """Renders bold stage title PNG + individual line-by-line PNGs covering wide screen area."""
    # Title banner (980x130)
    t_img = Image.new("RGBA", (980, 130), (0, 0, 0, 0))
    td = ImageDraw.Draw(t_img)
    td.rounded_rectangle([0, 0, 979, 129], radius=26, fill=(10, 14, 35, 220), outline=title_color, width=4)
    f_title = ImageFont.truetype(font_path, 62) if font_path else ImageFont.load_default()
    tw = td.textlength(title, font=f_title)
    td.text(((980 - tw) / 2, 26), title, fill=title_color, stroke_width=3, stroke_fill=(0, 0, 0, 255), font=f_title)
    t_path = Path(f"{prefix}_title.png")
    t_img.save(str(t_path), "PNG")

    # Line-by-line body text layers (980x110 each) inside wide readable frame
    f_body = ImageFont.truetype(font_path, 50) if font_path else ImageFont.load_default()
    dummy = ImageDraw.Draw(Image.new("RGBA", (980, 100)))
    lines = wrap_text(dummy, body_text.strip(), f_body, 910)[:6]
    line_paths = []
    for li, ln in enumerate(lines):
        lim = Image.new("RGBA", (980, 96), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lim)
        lw = ld.textlength(ln, font=f_body)
        ld.text(((980 - lw) / 2, 12), ln, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(8, 10, 22, 255), font=f_body)
        lp = Path(f"{prefix}_l_{li}.png")
        lim.save(str(lp), "PNG")
        line_paths.append(lp)

    if include_fb_cta:
        cim = Image.new("RGBA", (940, 100), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cim)
        cd.rounded_rectangle([0, 0, 939, 99], radius=48, fill=(24, 119, 242, 240), outline=(255, 255, 255, 230), width=3)
        f_cta = ImageFont.truetype(font_path, 40) if font_path else ImageFont.load_default()
        ct = "पेजला फॉलो, लाईक आणि शेअर करा!"
        cw = cd.textlength(ct, font=f_cta)
        cd.text(((940 - cw) / 2, 24), ct, fill=(255, 255, 255, 255), font=f_cta)
        cp = Path(f"{prefix}_cta.png")
        cim.save(str(cp), "PNG")
        line_paths.append(cp)

    return t_path, line_paths


def render_header_badge(rashi: str, date_str: str, out_png: Path, font_path: str) -> None:
    """Renders Rashi Name + Date badge shown cleanly below the zoomed-out top logo."""
    img = Image.new("RGBA", (820, 135), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 819, 134], radius=28, fill=(10, 14, 35, 210), outline=(235, 185, 65, 240), width=3)
    f_r = ImageFont.truetype(font_path, 54) if font_path else ImageFont.load_default()
    f_d = ImageFont.truetype(font_path, 36) if font_path else ImageFont.load_default()
    r_txt = f"{rashi} राशी"
    d.text(((820 - d.textlength(r_txt, font=f_r)) / 2, 12), r_txt, fill=(255, 222, 105, 255), font=f_r)
    d.text(((820 - d.textlength(date_str, font=f_d)) / 2, 78), date_str, fill=(240, 245, 255, 255), font=f_d)
    img.save(str(out_png), "PNG")


def build_animated_reel(
    bg_mp4: Path,
    rashi_icon: Path,
    rashi: str,
    date_str: str,
    stages: list[dict],
    music_mp3: Path | None,
    out_mp4: Path,
    font_path: str,
) -> None:
    """
    stages: [
      {"name": "hook", "audio": Path, "dur": float},
      {"name": "good", "title": "शुभ संकेत", "color": ..., "text": str, "audio": Path, "dur": float},
      {"name": "alert", "title": "सावधान रहा", "color": ..., "text": str, "audio": Path, "dur": float},
      {"name": "tip", "title": "आजची टीप", "color": ..., "text": str, "audio": Path, "dur": float, "cta": True},
    ]
    """
    work_dir = out_mp4.parent
    hdr_png = work_dir / f"{out_mp4.stem}_hdr.png"
    render_header_badge(rashi, date_str, hdr_png, font_path)

    # Concatenate stage audio
    aconcat = work_dir / f"{out_mp4.stem}_ac.txt"
    with open(aconcat, "w", encoding="utf-8") as af:
        for st in stages:
            af.write(f"file '{st['audio'].resolve()}'\n")
    voice_mp3 = work_dir / f"{out_mp4.stem}_voice.mp3"
    subprocess.run([FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0", "-i", str(aconcat), "-c", "copy", str(voice_mp3)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    t_hook = stages[0]["dur"]
    zoom_d = min(1.4, max(0.8, t_hook * 0.7))

    inputs = [
        "-stream_loop", "-1", "-i", str(bg_mp4),
        "-loop", "1", "-i", str(rashi_icon),
        "-loop", "1", "-i", str(hdr_png),
    ]
    # Logo starts large (540px) in center (y=680), zooms out over zoom_d to 240px at top (y=60)
    fc = (
        f"[1:v]scale=w='trunc((540-300*min(t/{zoom_d:.2f},1.0))/2)*2':h=-1:eval=frame,"
        f"pad=560:560:(ow-iw)/2:(oh-ih)/2:color=0x00000000:eval=frame,format=rgba,"
        f"fade=t=in:st=0:d=0.35:alpha=1[ricon];"
        f"[0:v][ricon]overlay=(W-w)/2:'(680-w/2) - ((680-w/2)-(60-(560-240)/2))*min(t/{zoom_d:.2f},1.0)'[v1];"
        f"[2:v]format=rgba,fade=t=in:st={zoom_d*0.7:.2f}:d=0.4:alpha=1[hdr];"
        f"[v1][hdr]overlay=(W-w)/2:325:enable='gte(t,{zoom_d*0.7:.2f})'[v2];"
    )
    last_v = "v2"
    next_idx = 3
    cur_t = t_hook

    for s_i, st in enumerate(stages[1:], start=1):
        st_start = cur_t
        st_end = cur_t + st["dur"]
        cur_t = st_end
        t_path, l_paths = render_stage_layers(
            rashi, date_str, st["title"], st["color"], st["text"],
            work_dir / f"{out_mp4.stem}_s{s_i}", font_path, include_fb_cta=st.get("cta", False),
        )

        # Stage title overlay (fades in at st_start, fades out at st_end - 0.35)
        inputs.extend(["-loop", "1", "-i", str(t_path)])
        fade_out_t = max(st_start + 0.4, st_end - 0.35)
        fc += (
            f"[{next_idx}:v]format=rgba,fade=t=in:st={st_start:.2f}:d=0.3:alpha=1,"
            f"fade=t=out:st={fade_out_t:.2f}:d=0.3:alpha=1[st{s_i}];"
            f"[{last_v}][st{s_i}]overlay=(W-w)/2:515:enable='between(t,{st_start:.2f},{st_end:.2f})'[vt{s_i}];"
        )
        last_v = f"vt{s_i}"
        next_idx += 1

        # Stage lines appear line-by-line across stage duration
        n_lines = max(1, len(l_paths))
        step = (st["dur"] * 0.65) / n_lines
        for l_i, lp in enumerate(l_paths):
            l_st = st_start + 0.25 + l_i * step
            inputs.extend(["-loop", "1", "-i", str(lp)])
            is_cta = lp.name.endswith("_cta.png")
            y_pos = 1520 if is_cta else (695 + l_i * 102)
            fc += (
                f"[{next_idx}:v]format=rgba,fade=t=in:st={l_st:.2f}:d=0.25:alpha=1,"
                f"fade=t=out:st={fade_out_t:.2f}:d=0.3:alpha=1[sl{s_i}_{l_i}];"
                f"[{last_v}][sl{s_i}_{l_i}]overlay=(W-w)/2:{y_pos}:enable='between(t,{l_st:.2f},{st_end:.2f})'[vl{s_i}_{l_i}];"
            )
            last_v = f"vl{s_i}_{l_i}"
            next_idx += 1

    fc += f"[{last_v}]null[vout]"
    total_dur = cur_t

    raw_mp4 = out_mp4.with_name(f"{out_mp4.stem}_raw.mp4")
    subprocess.run([
        FFMPEG_EXE, "-y", *inputs, "-i", str(voice_mp3),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", f"{next_idx}:a",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-r", "24", "-threads", "0", "-t", f"{total_dur:.2f}", str(raw_mp4),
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
प्रत्येक राशीसाठी शुद्ध नैसर्गिक मराठीत (इमोजीशिवाय, आकडे शब्दांत) ४ भागांची माहिती द्या:
1. "hook": २-३ सेकंदांचा आकर्षक हुक (उदा. "{RASHI_NAMES[0]} राशीच्या लोकांनो, उद्याचा {weekday_mr} तुमच्यासाठी खूप खास असणार आहे!")
2. "good_point": उद्याचा मुख्य शुभ संकेत व लाभ (१२ ते १८ शब्दांत प्रभावी मराठी वाक्य)
3. "alert": उद्या कशापासून सावध राहावे (१२ ते १८ शब्दांत स्पष्ट इशारा)
4. "tip": उद्यासाठी १ अचूक टीप व शेवटी फेसबुक CTA: "... आणि अशाच रोजच्या राशीभविष्यासाठी पेजला फॉलो, लाईक आणि शेअर नक्की करा."

JSON परत करा:
{{"reels": [{{"rashi": "मेष", "hook": "...", "good_point": "...", "alert": "...", "tip": "...", "tip_narration": "..."}}]}}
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
    bg_clips = prepare_reel_backgrounds(work_dir)
    music_files = sorted((ASSETS_DIR / "music").glob("*.mp3"))
    music_mp3 = music_files[target_dt.day % len(music_files)] if music_files else None
    font_path = find_devanagari_font()

    for idx, item in enumerate(reels[:12]):
        r_name = RASHI_NAMES[idx]
        r_icon = ASSETS_DIR / "zodiac_icons" / ZODIAC_ICON_FILES[idx]
        bg = bg_clips[idx % len(bg_clips)]
<<<<<<< HEAD
        out_p = work_dir / f"{idx+1:02d}_{r_name}_reel.mp4"

        a_hook = work_dir / f"r{idx}_0_hook.mp3"
        a_good = work_dir / f"r{idx}_1_good.mp3"
        a_alert = work_dir / f"r{idx}_2_alert.mp3"
        a_tip = work_dir / f"r{idx}_3_tip.mp3"

        stages = [
            {"name": "hook", "audio": a_hook, "dur": make_audio(item["hook"], a_hook)},
            {"name": "good", "title": "शुभ संकेत", "color": (120, 245, 155, 255), "text": item["good_point"], "audio": a_good, "dur": make_audio(f"शुभ संकेत. {item['good_point']}", a_good)},
            {"name": "alert", "title": "सावधान रहा", "color": (255, 130, 110, 255), "text": item["alert"], "audio": a_alert, "dur": make_audio(f"सावधान रहा. {item['alert']}", a_alert)},
            {"name": "tip", "title": "आजची टीप", "color": (255, 222, 95, 255), "text": item["tip"], "audio": a_tip, "dur": make_audio(f"आजची टीप. {item.get('tip_narration', item['tip'])}", a_tip), "cta": True},
        ]

        build_animated_reel(bg, r_icon, r_name, date_str, stages, music_mp3, out_p, font_path)
=======
        build_single_reel(bg, r_icon, png_p, mp3_p, music_mp3, dur, out_p)
>>>>>>> 831d5d764c84a73a84197bda03da845245923e13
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
