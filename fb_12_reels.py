import argparse
import asyncio
import datetime
import json
import os
import random
import subprocess
import sys
import time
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
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": message},
            timeout=20,
        )
    except Exception as exc:
        print(f"Telegram alert note: {exc}")


def send_telegram_video(video_path: Path, caption: str) -> None:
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
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,eq=brightness=-0.05",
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
            subprocess.run(
                [
                    FFMPEG_EXE, "-y", "-loop", "1", "-i", str(random.choice(tpls)), "-t", "35",
                    "-vf", "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='min(zoom+0.001,1.15)':d=840:s=1080x1920:fps=24",
                    "-an", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(fb_vid),
                ],
                check=True,
            )
            prepared = [fb_vid]
    return prepared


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


def render_hook_card(rashi: str, date_str: str, hook_text: str, out_png: Path, font_path: str) -> None:
    """Renders bold lower-middle card during the initial hook so screen is never empty."""
    img = Image.new("RGBA", (960, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 959, 419], radius=34, fill=(10, 14, 35, 220), outline=(255, 215, 75, 250), width=5)
    f_tag = ImageFont.truetype(font_path, 48) if font_path else ImageFont.load_default()
    f_body = ImageFont.truetype(font_path, 52) if font_path else ImageFont.load_default()
    tag = f"{rashi} राशी | {date_str}"
    d.text(((960 - d.textlength(tag, font=f_tag)) / 2, 26), tag, fill=(255, 222, 105, 255), font=f_tag)
    d.line([(50, 98), (910, 98)], fill=(255, 215, 75, 190), width=3)
    lines = wrap_text(d, hook_text.strip(), f_body, 860)[:4]
    y = 128 + max(0, (250 - len(lines) * 72) // 2)
    for ln in lines:
        d.text(((960 - d.textlength(ln, font=f_body)) / 2, y), ln, fill=(255, 255, 255, 255), font=f_body)
        y += 72
    img.save(str(out_png), "PNG")


def render_stage_layers(
    title: str,
    title_color: tuple[int, int, int, int],
    body_text: str,
    prefix: Path,
    font_path: str,
) -> tuple[Path, list[Path]]:
    """Renders full, balanced dark card box (980x940) + large 60px line-by-line body PNGs."""
    # Card frame + stage title header (980x940)
    card_img = Image.new("RGBA", (980, 940), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card_img)
    cd.rounded_rectangle([0, 0, 979, 939], radius=38, fill=(10, 14, 35, 218), outline=title_color, width=5)
    f_title = ImageFont.truetype(font_path, 70) if font_path else ImageFont.load_default()
    tw = cd.textlength(title, font=f_title)
    cd.text(((980 - tw) / 2, 32), title, fill=title_color, stroke_width=3, stroke_fill=(0, 0, 0, 255), font=f_title)
    cd.line([(48, 132), (932, 132)], fill=title_color, width=4)
    card_path = Path(f"{prefix}_card.png")
    card_img.save(str(card_path), "PNG")

    # Large 60px line-by-line PNGs centered cleanly inside the 980x940 card
    f_body = ImageFont.truetype(font_path, 60) if font_path else ImageFont.load_default()
    dummy = ImageDraw.Draw(Image.new("RGBA", (980, 120)))
    lines = wrap_text(dummy, body_text.strip(), f_body, 880)[:6]
    line_paths = []
    for ln_idx, ln in enumerate(lines):
        lim = Image.new("RGBA", (940, 110), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lim)
        lw = ld.textlength(ln, font=f_body)
        ld.text(((940 - lw) / 2, 12), ln, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(6, 8, 18, 255), font=f_body)
        lp = Path(f"{prefix}_l_{ln_idx}.png")
        lim.save(str(lp), "PNG")
        line_paths.append(lp)

    return card_path, line_paths


def render_header_badge(rashi: str, date_str: str, out_png: Path, font_path: str) -> None:
    img = Image.new("RGBA", (860, 136), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 859, 135], radius=28, fill=(10, 14, 35, 215), outline=(235, 185, 65, 240), width=3)
    f_r = ImageFont.truetype(font_path, 56) if font_path else ImageFont.load_default()
    f_d = ImageFont.truetype(font_path, 38) if font_path else ImageFont.load_default()
    r_txt = f"{rashi} राशी"
    d.text(((860 - d.textlength(r_txt, font=f_r)) / 2, 10), r_txt, fill=(255, 222, 105, 255), font=f_r)
    d.text(((860 - d.textlength(date_str, font=f_d)) / 2, 76), date_str, fill=(240, 245, 255, 255), font=f_d)
    img.save(str(out_png), "PNG")


def render_fb_cta_pill(out_png: Path, font_path: str) -> None:
    cim = Image.new("RGBA", (940, 108), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cim)
    cd.rounded_rectangle([0, 0, 939, 107], radius=50, fill=(24, 119, 242, 240), outline=(255, 255, 255, 235), width=4)
    f_cta = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default()
    ct = "पेजला फॉलो, लाईक आणि शेअर नक्की करा!"
    cw = cd.textlength(ct, font=f_cta)
    cd.text(((940 - cw) / 2, 26), ct, fill=(255, 255, 255, 255), font=f_cta)
    cim.save(str(out_png), "PNG")


def mix_reel_sfx(voice_mp3: Path, out_mp3: Path, duration: float) -> Path:
    sfx_dir = ASSETS_DIR / "sfx"
    pop = sfx_dir / "pop_short.wav"
    sparkle = sfx_dir / "sparkle_remedy.wav"
    events = []
    if pop.exists():
        events.append((pop, 0, 0.20))
    if sparkle.exists() and duration > 6.0:
        events.append((sparkle, 3500, 0.16))
    if not events:
        return voice_mp3
    inputs = ["-i", str(voice_mp3)]
    fc_parts = ["[0:a]volume=1.0[va]"]
    lbls = ["[va]"]
    for i, (sp, dms, vol) in enumerate(events, start=1):
        inputs.extend(["-i", str(sp)])
        fc_parts.append(f"[{i}:a]adelay={dms}|{dms},volume={vol:.2f}[s{i}]")
        lbls.append(f"[s{i}]")
    fc = ";".join(fc_parts) + f";{''.join(lbls)}amix=inputs={len(lbls)}:duration=first:normalize=0[aout]"
    try:
        subprocess.run(
            [FFMPEG_EXE, "-y", *inputs, "-filter_complex", fc, "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return out_mp3
    except Exception:
        return voice_mp3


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
    work_dir = out_mp4.parent
    hdr_png = work_dir / f"{out_mp4.stem}_hdr.png"
    hook_png = work_dir / f"{out_mp4.stem}_hook.png"
    cta_png = work_dir / f"{out_mp4.stem}_fbcta.png"
    render_header_badge(rashi, date_str, hdr_png, font_path)
    render_hook_card(rashi, date_str, stages[0]["text"], hook_png, font_path)
    render_fb_cta_pill(cta_png, font_path)

    aconcat = work_dir / f"{out_mp4.stem}_ac.txt"
    with open(aconcat, "w", encoding="utf-8") as af:
        for st in stages:
            af.write(f"file '{st['audio'].resolve()}'\n")
    voice_mp3 = work_dir / f"{out_mp4.stem}_voice.mp3"
    subprocess.run([FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0", "-i", str(aconcat), "-c", "copy", str(voice_mp3)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    t_hook = stages[0]["dur"]
    zoom_d = min(1.3, max(0.8, t_hook * 0.65))
    total_dur = sum(s["dur"] for s in stages)

    inputs = [
        "-stream_loop", "-1", "-i", str(bg_mp4),
        "-loop", "1", "-i", str(rashi_icon),
        "-loop", "1", "-i", str(hdr_png),
        "-loop", "1", "-i", str(hook_png),
        "-loop", "1", "-i", str(cta_png),
    ]
    # Logo starts large (520px) at y=360, zooms out over zoom_d to 230px at y=60; hook card fills bottom-middle during t_hook
    fc = (
        f"[1:v]scale=w='trunc((520-290*min(t/{zoom_d:.2f},1.0))/2)*2':h=-1:eval=frame,"
        f"pad=540:540:(ow-iw)/2:(oh-ih)/2:color=0x00000000:eval=frame,format=rgba,"
        f"fade=t=in:st=0:d=0.3:alpha=1[ricon];"
        f"[0:v][ricon]overlay=(W-w)/2:'(340) - (340 - (55-(540-230)/2))*min(t/{zoom_d:.2f},1.0)'[v1];"
        f"[3:v]format=rgba,fade=t=in:st=0.25:d=0.3:alpha=1,fade=t=out:st={max(0.5, t_hook-0.3):.2f}:d=0.3:alpha=1[hk];"
        f"[v1][hk]overlay=(W-w)/2:980:enable='between(t,0.25,{t_hook:.2f})'[v2];"
        f"[2:v]format=rgba,fade=t=in:st={t_hook:.2f}:d=0.35:alpha=1[hdr];"
        f"[v2][hdr]overlay=(W-w)/2:315:enable='gte(t,{t_hook:.2f})'[v3];"
        f"[4:v]format=rgba,fade=t=in:st=0.4:d=0.4:alpha=1[fbcta];"
        f"[v3][fbcta]overlay=(W-w)/2:1540:enable='gte(t,0.4)'[v4];"
    )
    last_v = "v4"
    next_idx = 5
    cur_t = t_hook

    for s_i, st in enumerate(stages[1:], start=1):
        st_start = cur_t
        st_end = cur_t + st["dur"]
        cur_t = st_end
        card_path, l_paths = render_stage_layers(
            st["title"], st["color"], st["text"],
            work_dir / f"{out_mp4.stem}_s{s_i}", font_path,
        )

        # Full balanced 980x940 card at y=500
        inputs.extend(["-loop", "1", "-i", str(card_path)])
        fade_out_t = max(st_start + 0.4, st_end - 0.3)
        fc += (
            f"[{next_idx}:v]format=rgba,fade=t=in:st={st_start:.2f}:d=0.3:alpha=1,"
            f"fade=t=out:st={fade_out_t:.2f}:d=0.3:alpha=1[sc{s_i}];"
            f"[{last_v}][sc{s_i}]overlay=50:500:enable='between(t,{st_start:.2f},{st_end:.2f})'[vc{s_i}];"
        )
        last_v = f"vc{s_i}"
        next_idx += 1

        # Lines appear line-by-line centered vertically inside card (y=670..1380)
        n_lines = max(1, len(l_paths))
        step = (st["dur"] * 0.62) / n_lines
        block_h = n_lines * 112
        y_base = 660 + max(10, (700 - block_h) // 2)
        for l_i, lp in enumerate(l_paths):
            l_st = st_start + 0.25 + l_i * step
            inputs.extend(["-loop", "1", "-i", str(lp)])
            y_pos = y_base + l_i * 112
            fc += (
                f"[{next_idx}:v]format=rgba,fade=t=in:st={l_st:.2f}:d=0.25:alpha=1,"
                f"fade=t=out:st={fade_out_t:.2f}:d=0.3:alpha=1[sl{s_i}_{l_i}];"
                f"[{last_v}][sl{s_i}_{l_i}]overlay=(W-w)/2:{y_pos}:enable='between(t,{l_st:.2f},{st_end:.2f})'[vl{s_i}_{l_i}];"
            )
            last_v = f"vl{s_i}_{l_i}"
            next_idx += 1

    fc += f"[{last_v}]null[vout]"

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
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()

    target_dt = datetime.datetime.now(IST) + datetime.timedelta(days=1)
    date_str = f"{target_dt.day} {MARATHI_MONTHS[target_dt.month]} {target_dt.year}"
    weekday_mr = MARATHI_DAYS[target_dt.weekday()]
    send_telegram_alert(f"🎬 FB Reels तयार होत आहेत ({date_str} | {weekday_mr}, संख्या: {args.limit})...")

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
तुम्ही 'भाग्यचक्र' फेसबुक पेजसाठी {date_str} ({weekday_mr}) चे मेष ते मीन राशींचे स्वतंत्र Reels लिहीत आहात.
अत्यंत महत्त्वाचा नियम: हे व्हिडिओ {date_str} ला 'आजचे ताजे राशीभविष्य' म्हणून प्रसारित होणार आहेत—त्यामुळे स्क्रिप्टमध्ये कुठेही "उद्या", "उद्याचा", "उद्याची" असे शब्द अजिबात वापरू नका! नेहमी फक्त "आज", "आजच्या दिवशी" असेच बोला.
तसेच "मेष राशीच्या लोकांनो..." अशी रटाळ सुरुवात करू नका—प्रत्येक राशीसाठी पहिल्या ३ सेकंदांत थेट जबरदस्त सस्पेन्स हुक लिहा (उदा. "आजच्या दिवशी मेष राशीसाठी एक खूप मोठा सकारात्मक संदेश आहे, पण दुपारनंतर ही चूक टाळा!").

प्रत्येक राशीसाठी शुद्ध नैसर्गिक मराठीत (इमोजीशिवाय, आकडे शब्दांत) ४ भाग द्या:
1. "hook": ३ सेकंदांचा थेट सस्पेन्स हुक (१२ ते १६ शब्द, "आज" वापरून).
2. "good_point": आजचा मुख्य शुभ संकेत व लाभ (१८ ते २४ शब्दांचे ठसठशीत मराठी वाक्य, जे कार्डवर ३-४ मोठ्या ओळींत छान दिसेल).
3. "alert": आज कशापासून सावध राहावे (१८ ते २४ शब्दांचा स्पष्ट इशारा).
4. "tip": आजसाठी १ अचूक टीप (१५ ते २० शब्दांत) आणि "tip_narration": टीप + शेवटी फेसबुक CTA ("... आणि अशाच रोजच्या राशीभविष्यासाठी पेजला फॉलो, लाईक आणि शेअर नक्की करा.").

JSON परत करा (फक्त पहिल्या {args.limit} राशींसाठी):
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

    for idx, item in enumerate(reels[:args.limit]):
        r_name = RASHI_NAMES[idx]
        r_icon = ASSETS_DIR / "zodiac_icons" / ZODIAC_ICON_FILES[idx]
        bg = bg_clips[idx % len(bg_clips)]
        out_p = work_dir / f"{idx+1:02d}_{r_name}_reel.mp4"

        a_hook = work_dir / f"r{idx}_0_hook.mp3"
        a_good = work_dir / f"r{idx}_1_good.mp3"
        a_alert = work_dir / f"r{idx}_2_alert.mp3"
        a_tip = work_dir / f"r{idx}_3_tip.mp3"

        stages = [
            {"name": "hook", "text": item["hook"], "audio": a_hook, "dur": make_audio(item["hook"], a_hook)},
            {"name": "good", "title": "शुभ संकेत", "color": (120, 245, 155, 255), "text": item["good_point"], "audio": a_good, "dur": make_audio(f"शुभ संकेत. {item['good_point']}", a_good)},
            {"name": "alert", "title": "सावधान रहा", "color": (255, 130, 110, 255), "text": item["alert"], "audio": a_alert, "dur": make_audio(f"सावधान रहा. {item['alert']}", a_alert)},
            {"name": "tip", "title": "आजची टीप", "color": (255, 222, 95, 255), "text": item["tip"], "audio": a_tip, "dur": make_audio(f"आजची टीप. {item.get('tip_narration', item['tip'])}", a_tip)},
        ]

        build_animated_reel(bg, r_icon, r_name, date_str, stages, music_mp3, out_p, font_path)
        print(f"Built Reel {idx + 1}/{args.limit}: {out_p.name}")
        cap = (
            f"🔮 {r_name} राशी | {date_str} ({weekday_mr})\n"
            f"✨ {item['good_point']}\n"
            f"#राशीभविष्य #{r_name}राशी #भाग्यचक्र #मराठीरील्स"
        )
        send_telegram_video(out_p, cap)
        time.sleep(2.5)

    send_telegram_alert(f"✅ {date_str} चे {min(args.limit, len(reels))} FB Reels पाठवले आहेत! (0 MB GitHub Storage)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        send_telegram_alert(f"❌ १२ FB Reels वर्कफ्लो फेल झाला!\n⚠️ {str(exc)[:250]}")
        raise
