"""
Bhagya Chakra V11 — Isolated 4-5 Min Trial Video Generator (₹0 Cost)
Tests Script-Driven Dynamic Remotion scenes + edge-tts SSML pauses + frame-accurate SFX.
Does NOT touch live daily_long, Shorts, or Gemini TTS quota.
Outputs: artifacts/trial_v11/trial_v11_demo.mp4
"""
import asyncio
import json
import os
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REMOTION_DIR = ROOT / "remotion"
SFX_DIR = ROOT / "assets" / "sfx"
OUT_DIR = ROOT / "artifacts" / "trial_v11"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SCENES = [
    {
        "id": "01_transit_intro",
        "sfx": "bell_swami.wav",
        "rate": "-4%",
        "props": {
            "sceneType": "transit",
            "mood": "positive",
            "rashiLabel": "पंचांग व गोचर",
            "headline": "जानेवारी २०२७ मधील मोठा ग्रहबदल",
            "keywords": ["नवीन ऊर्जा", "शुभ संयोग सुरू", "मेष ते मीन प्रभाव"],
            "highlightRashiIdx": 0,
        },
        "ssml_parts": [
            "श्री स्वामी समर्थ! भाग्यचक्रच्या या नवीन V11 डायनॅमिक ट्रायल व्हिडिओमध्ये तुमचे मनापासून स्वागत आहे.",
            "आता आपल्या व्हिडिओमध्ये फक्त स्थिर स्लाइडशो नाही, तर स्क्रिप्टनुसार प्रत्येक विषयासाठी वेगळे ॲनिमेशन, मूडनुसार रंग आणि अचूक साउंड इफेक्ट्स दिसतील.",
            "या पहिल्या दृश्यात तुम्ही थेट फिरणारे SVG राशीचक्र पाहत आहात, जिथे सध्याच्या मुख्य ग्रहाचा गोचर प्रभाव हायलाईट होत आहे.",
            "चला, आता पुढच्या भागात नोकरी आणि व्यवसायाचा ॲनिमेटेड आलेख पाहूया.",
        ],
    },
    {
        "id": "02_career_bars",
        "sfx": "whoosh_rashi.wav",
        "rate": "+0%",
        "props": {
            "sceneType": "career",
            "mood": "positive",
            "rashiLabel": "नोकरी व व्यवसाय",
            "headline": "कामाच्या ठिकाणी प्रगतीचा आलेख",
            "keywords": ["पदोन्नतीची संधी", "नवीन जबाबदारी", "वरिष्ठांची साथ"],
            "chartData": [
                {"label": "मेहनत", "value": 80},
                {"label": "नोकरी", "value": 88},
                {"label": "व्यवसाय", "value": 93},
                {"label": "संधी", "value": 85},
            ],
        },
        "ssml_parts": [
            "नोकरी आणि व्यवसाय करणाऱ्यांसाठी येणारे काही दिवस अत्यंत सकारात्मक राहणार आहेत.",
            "तुमच्या प्रयत्नांना आता योग्य दिशा मिळेल आणि कामाच्या ठिकाणी वरिष्ठ तुमच्या कामाची दखल घेतील.",
            "व्यावसायिकांसाठी नवीन ग्राहक जोडणे आणि रखडलेले करार पूर्ण करणे यासाठी हा काळ उत्तम आहे.",
            "स्क्रीनवरील आलेख पाहिल्यावर कोणत्या क्षेत्रात जास्त जोर आहे हे एका सेकंदात लक्षात येते.",
        ],
    },
    {
        "id": "03_money_counter",
        "sfx": "whoosh_rashi.wav",
        "rate": "+2%",
        "props": {
            "sceneType": "money",
            "mood": "positive",
            "rashiLabel": "आर्थिक स्थिती",
            "headline": "धनलाभ व अडकलेले पैसे परत",
            "keywords": ["अचानक लाभ", "बचतीला वेग", "गुंतवणुकीत फायदा"],
            "targetPct": 86,
        },
        "ssml_parts": [
            "आर्थिक आघाडीवर या आठवड्यात चांगली हालचाल दिसून येईल.",
            "अनेक दिवसांपासून अडकलेले पैसे परत मिळण्याची दाट शक्यता आहे.",
            "नवीन गुंतवणूक करताना मात्र घाई न करता नीट माहिती घेऊनच निर्णय घ्या.",
            "हा वाढता काउंटर फक्त आकडे नाही, तर तुमची सकारात्मक आर्थिक गती दाखवतो.",
        ],
    },
    {
        "id": "04_caution_transit",
        "sfx": "whoosh_rashi.wav",
        "rate": "-3%",
        "props": {
            "sceneType": "transit",
            "mood": "caution",
            "rashiLabel": "सावधगिरीचा इशारा",
            "headline": "या एका गोष्टीकडे दुर्लक्ष करू नका",
            "keywords": ["वादविवाद टाळा", "खर्चावर नियंत्रण", "विचारपूर्वक बोला"],
            "highlightRashiIdx": 7,
        },
        "ssml_parts": [
            "आता पहा स्क्रीनचा मूड आणि रंग आपोआप बदलला आहे — कारण हा सावधगिरीचा भाग आहे.",
            "घरात किंवा ऑफिसमध्ये लहानशा गैरसमजातून मोठा वाद होणार नाही याची काळजी घ्या.",
            "अनावश्यक खर्चावर नियंत्रण ठेवा आणि रागाच्या भरात कोणतेही मोठे आश्वासन देऊ नका.",
            "वेळेवर संयम राखलात तर कोणतीही अडचण सहज पार पडेल.",
        ],
    },
    {
        "id": "05_remedy_diya",
        "sfx": "sparkle_remedy.wav",
        "rate": "-5%",
        "props": {
            "sceneType": "remedy",
            "mood": "positive",
            "rashiLabel": "आजचा विशेष उपाय",
            "headline": "हा सोपा उपाय नक्की करा",
            "keywords": ["मनःशांती मिळेल", "सकारात्मक ऊर्जा", "स्वामी कृपा"],
            "mantraText": "॥ श्री स्वामी समर्थ ॥ शांत मनाने तुपाचा दिवा लावा आणि ११ वेळा स्मरण करा.",
        },
        "ssml_parts": [
            "दिवसाची सकारात्मक सुरुवात करण्यासाठी संध्याकाळी तुपाचा छोटा दिवा लावा.",
            "शांत बसून ११ वेळा श्री स्वामी समर्थ या नामाचे स्मरण करा.",
            "तुम्हाला हा V11 डायनॅमिक व्हिडिओ फॉरमॅट कसा वाटला ते नक्की सांगा.",
            "कमेंटमध्ये श्री स्वामी समर्थ लिहायला विसरू नका!",
        ],
    },
]


def send_telegram(text: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    try:
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as exc:
        print(f"[TRIAL_V11] Telegram error: {exc}", flush=True)


async def synth_scene_audio(text_parts: list[str], rate: str, out_mp3: Path) -> None:
    import edge_tts
    # Natural pauses via sentence spacing + prosody rate (₹0, zero Gemini TTS quota)
    full_text = " ... ".join(text_parts)
    comm = edge_tts.Communicate(full_text, voice="mr-IN-ManoharNeural", rate=rate)
    await comm.save(str(out_mp3))


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        text=True,
    ).strip()
    return max(5.0, float(out))


def main():
    fps = 24
    seg_files = []
    for scene in SCENES:
        sid = scene["id"]
        audio_mp3 = OUT_DIR / f"{sid}.mp3"
        props_json = OUT_DIR / f"{sid}_props.json"
        raw_mp4 = OUT_DIR / f"{sid}_raw.mp4"
        final_seg = OUT_DIR / f"{sid}.mp4"

        print(f"[TRIAL_V11] Synthesizing audio for {sid}...", flush=True)
        asyncio.run(synth_scene_audio(scene["ssml_parts"], scene["rate"], audio_mp3))
        dur = probe_duration(audio_mp3)
        frames = int(dur * fps) + 12

        props_json.write_text(json.dumps(scene["props"], ensure_ascii=False), encoding="utf-8")
        print(f"[TRIAL_V11] Rendering Remotion scene {sid} ({dur:.1f}s, {frames}f)...", flush=True)
        subprocess.run(
            [
                "npx", "remotion", "render", "src/index.ts", "V11DynamicScene",
                str(raw_mp4),
                f"--props={props_json}",
                f"--frames=0-{frames - 1}",
                "--codec=h264",
                "--log=error",
            ],
            cwd=str(REMOTION_DIR),
            check=True,
        )

        # Mix voice + frame-accurate SFX at start (volume balanced)
        sfx_path = SFX_DIR / scene["sfx"]
        if sfx_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(raw_mp4), "-i", str(audio_mp3), "-i", str(sfx_path),
                    "-filter_complex", "[2:a]volume=0.22[sfx];[1:a][sfx]amix=inputs=2:duration=first:dropout_transition=0[aout]",
                    "-map", "0:v", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    str(final_seg),
                ],
                check=True,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(raw_mp4), "-i", str(audio_mp3),
                    "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    str(final_seg),
                ],
                check=True,
            )
        seg_files.append(final_seg)

    concat_txt = OUT_DIR / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.name}'" for p in seg_files), encoding="utf-8")
    final_mp4 = OUT_DIR / "trial_v11_demo.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(final_mp4)],
        cwd=str(OUT_DIR),
        check=True,
    )
    total_dur = probe_duration(final_mp4)
    msg = (
        f"🎬 भाग्यचक्र V11 डायनॅमिक ट्रायल व्हिडिओ तयार!\n"
        f"⏱️ लांबी: {total_dur / 60:.1f} मिनिटे | खर्च: ₹0 (edge-tts + Remotion)\n"
        f"📥 GitHub Actions → Artifacts → 'trial-v11-demo' मधून डाउनलोड करून पहा."
    )
    print(msg, flush=True)
    send_telegram(msg)


if __name__ == "__main__":
    main()
