"""
Bhagya Chakra V11 — Real Daily Long + V11 Dynamic Trial (Isolated, Unlisted YouTube)
Uses ALL REAL Daily Long assets (backgrounds, Swami, deities, chakra, zodiac, 24 3D topic_icons,
BGM at 6.5% volume, SFX, ticker) via RashiSegmentComp + V11 overlay layer.
Uses edge-tts ONLY (ZERO Gemini TTS quota spent).
Uploads directly to YouTube as UNLISTED and sends the link to Telegram.
Does NOT touch live daily_long.yml, generate_and_upload.py, or BhagyaChakraCompositions.tsx.
"""
import asyncio
import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
REMOTION_DIR = ROOT / "remotion"
PUB_ASSETS = REMOTION_DIR / "public" / "v11_assets"
OUT_DIR = ROOT / "artifacts" / "trial_v11"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TICKER = "॥ श्री स्वामी समर्थ ॥ • दररोज अचूक पंचांग व १२ राशींचे भविष्य पाहण्यासाठी भाग्यचक्र सबस्क्राईब करा 🙏"
DATE_BADGE = "३ जाने. २०२७"

SCENES = [
    {
        "id": "01_intro_swami",
        "sfx": "bell_swami.wav",
        "rate": "-4%",
        "narration": (
            "श्री स्वामी समर्थ! नमस्कार मंडळी, आज रविवार दिनांक ३ जानेवारी २०२७. "
            "हा आपल्या खऱ्या डेली लाँग व्हिडिओवर आधारित V11 डायनॅमिक ट्रायल व्हिडिओ आहे. "
            "यामध्ये तुमचे सर्व मूळ ॲसेट्स, स्वामींचा फोटो, फिरणारे चक्र, २४ थ्रीडी आयकॉन्स आणि सौम्य संगीत तसेच ठेवून "
            "फक्त स्क्रिप्टनुसार बदलणारा V11 डायनॅमिक लेयर जोडला आहे. चला आजच्या पहिल्या राशीकडे वळूया!"
        ),
        "props": {
            "bgVideoFile": "v11_assets/celestial_golden.mp4",
            "chakraFile": "v11_assets/chakra.png",
            "deityFile": "v11_assets/sunday_surya.png",
            "zodiacFile": "",
            "swamiFile": "v11_assets/swami_01.png",
            "rashiIndex": 0,
            "rashiLabel": "श्री स्वामी समर्थ",
            "heading": "३ जानेवारी २०२७ • V11 रियल ट्रायल",
            "highlights": ["खरे डेली लाँग ॲसेट्स", "V11 डायनॅमिक लेयर", "मूडनुसार रंग व SFX"],
            "topics": ["remedy", "money", "career"],
            "scores": {"health": 86, "wealth": 88, "love": 84},
            "luckyColorName": "केशरी",
            "luckyColorHex": "#FF9800",
            "luckyNumber": "९",
            "isIntro": True,
            "showCta": False,
            "dateBadge": DATE_BADGE,
            "tickerText": TICKER,
            "sceneType": "transit",
            "mood": "positive",
            "v11Hook": "शुभ सुरुवात",
        },
    },
    {
        "id": "02_mesh_career",
        "sfx": "whoosh_rashi.wav",
        "rate": "+0%",
        "narration": (
            "मेष राशी! आजचा दिवस तुमच्यासाठी करिअर आणि व्यवसायात प्रगतीचे संकेत देणारा आहे. "
            "कामाच्या ठिकाणी वरिष्ठ तुमच्या कामाची दखल घेतील आणि नवीन जबाबदारी मिळण्याची संधी राहील. "
            "उजव्या कोपऱ्यातील V11 ॲनिमेटेड बार चार्ट पहा — नोकरी, मेहनत आणि व्यवसायाचा वेग एका नजरेत दिसतो. "
            "व्यावसायिकांना रखडलेले करार पुढे नेता येतील. शुभ रंग केशरी आणि शुभ अंक नऊ."
        ),
        "props": {
            "bgVideoFile": "v11_assets/celestial_golden.mp4",
            "chakraFile": "v11_assets/chakra.png",
            "deityFile": "v11_assets/sunday_surya.png",
            "zodiacFile": "v11_assets/01_mesh.png",
            "swamiFile": "v11_assets/swami_01.png",
            "rashiIndex": 1,
            "rashiLabel": "मेष राशी",
            "heading": "मेष राशी — नोकरी व व्यवसायात मोठी झेप",
            "highlights": ["पदोन्नतीची दाट संधी", "वरिष्ठांचा पूर्ण पाठिंबा", "रखडलेले काम मार्गी लागेल"],
            "topics": ["career", "money", "remedy"],
            "scores": {"health": 84, "wealth": 89, "love": 81},
            "luckyColorName": "केशरी",
            "luckyColorHex": "#FF9800",
            "luckyNumber": "९",
            "isIntro": False,
            "showCta": False,
            "dateBadge": DATE_BADGE,
            "tickerText": TICKER,
            "sceneType": "career",
            "mood": "positive",
            "v11Hook": "प्रगतीचा आलेख",
            "chartData": [
                {"label": "मेहनत", "value": 82},
                {"label": "नोकरी", "value": 89},
                {"label": "व्यवसाय", "value": 94},
            ],
        },
    },
    {
        "id": "03_vrishabh_money",
        "sfx": "whoosh_rashi.wav",
        "rate": "+2%",
        "narration": (
            "वृषभ राशी! आर्थिक बाबतीत आज तुम्हाला दिलासादायक बातमी मिळू शकते. "
            "अडकलेले पैसे परत मिळण्याचे किंवा अनपेक्षित धनलाभाचे संकेत आहेत. "
            "उजव्या कोपऱ्यातील धनलाभ काउंटर वेगाने ८६ टक्क्यांपर्यंत जाताना तुम्ही पाहत आहात. "
            "गुंतवणुकीचा निर्णय घाईत न घेता अनुभवी व्यक्तीचा सल्ला घ्या. शुभ रंग पांढरा आणि शुभ अंक सहा."
        ),
        "props": {
            "bgVideoFile": "v11_assets/celestial_emerald.mp4",
            "chakraFile": "v11_assets/chakra.png",
            "deityFile": "v11_assets/sunday_surya.png",
            "zodiacFile": "v11_assets/02_vrishabh.png",
            "swamiFile": "v11_assets/swami_01.png",
            "rashiIndex": 2,
            "rashiLabel": "वृषभ राशी",
            "heading": "वृषभ राशी — अचानक धनलाभ व बचत योग",
            "highlights": ["अडकलेले पैसे परत मिळणार", "बचतीला वेग मिळेल", "खर्चावर योग्य नियंत्रण"],
            "topics": ["money", "family", "remedy"],
            "scores": {"health": 80, "wealth": 92, "love": 83},
            "luckyColorName": "पांढरा",
            "luckyColorHex": "#F8FAFC",
            "luckyNumber": "६",
            "isIntro": False,
            "showCta": False,
            "dateBadge": DATE_BADGE,
            "tickerText": TICKER,
            "sceneType": "money",
            "mood": "positive",
            "v11Hook": "धनलाभ ८६%",
            "targetPct": 86,
        },
    },
    {
        "id": "04_vrishchik_caution",
        "sfx": "whoosh_rashi.wav",
        "rate": "-3%",
        "narration": (
            "वृश्चिक राशी! आज तुम्हाला थोडी सावधगिरी बाळगायची गरज आहे — म्हणूनच स्क्रीनचा मूड आणि बॉर्डरचा रंग "
            "लालसर-निळ्या गंभीर टोनमध्ये बदलला आहे. घरातील किंवा ऑफिसमधील छोट्या गैरसमजातून वाद टाळा. "
            "उजव्या कोपऱ्यातील SVG राशीचक्र सध्याचा गोचर प्रभाव दाखवत आहे. "
            "बोलताना संयम ठेवलात आणि शांत राहिलात तर संपूर्ण दिवस सुखाचा जाईल."
        ),
        "props": {
            "bgVideoFile": "v11_assets/celestial_purple.mp4",
            "chakraFile": "v11_assets/chakra.png",
            "deityFile": "v11_assets/sunday_surya.png",
            "zodiacFile": "v11_assets/08_vrishchik.png",
            "swamiFile": "v11_assets/swami_01.png",
            "rashiIndex": 8,
            "rashiLabel": "वृश्चिक राशी",
            "heading": "वृश्चिक राशी — आज ही चूक अजिबात टाळा",
            "highlights": ["वादविवादापासून दूर रहा", "खर्चावर संयम ठेवा", "रागात निर्णय घेऊ नका"],
            "topics": ["health", "family", "remedy"],
            "scores": {"health": 68, "wealth": 65, "love": 62},
            "luckyColorName": "तांबडा",
            "luckyColorHex": "#EF4444",
            "luckyNumber": "३",
            "isIntro": False,
            "showCta": False,
            "dateBadge": DATE_BADGE,
            "tickerText": TICKER,
            "sceneType": "transit",
            "mood": "caution",
            "v11Hook": "गोचर इशारा",
            "highlightRashiIdx": 7,
        },
    },
    {
        "id": "05_remedy_outro",
        "sfx": "sparkle_remedy.wav",
        "rate": "-4%",
        "narration": (
            "आजचा विशेष उपाय: संध्याकाळी तुपाचा छोटा दिवा लावून ११ वेळा श्री स्वामी समर्थ या नामाचे स्मरण करा. "
            "यामुळे मनातील ताण कमी होईल आणि घरात सकारात्मक ऊर्जा नांदेल. "
            "हा खरा डेली लाँग प्लस V11 ट्रायल फॉरमॅट तुम्हाला कसा वाटला ते नक्की सांगा! श्री स्वामी समर्थ!"
        ),
        "props": {
            "bgVideoFile": "v11_assets/celestial_golden.mp4",
            "chakraFile": "v11_assets/chakra.png",
            "deityFile": "v11_assets/thursday_swami.png",
            "zodiacFile": "v11_assets/12_meen.png",
            "swamiFile": "v11_assets/swami_01.png",
            "rashiIndex": 12,
            "rashiLabel": "विशेष उपाय",
            "heading": "सकारात्मक ऊर्जेसाठी आजचा सोपा उपाय",
            "highlights": ["तुपाचा दिवा लावा", "११ वेळा स्वामी नामस्मरण", "मनःशांती व कृपा"],
            "topics": ["remedy", "family", "health"],
            "scores": {"health": 90, "wealth": 88, "love": 92},
            "luckyColorName": "सोनेरी",
            "luckyColorHex": "#FBBF24",
            "luckyNumber": "११",
            "isIntro": False,
            "showCta": True,
            "dateBadge": DATE_BADGE,
            "tickerText": TICKER,
            "sceneType": "remedy",
            "mood": "positive",
            "v11Hook": "स्वामी उपाय",
            "mantraText": "॥ श्री स्वामी समर्थ ॥ ११ वेळा शांत मनाने नामस्मरण करा.",
        },
    },
]


def stage_real_assets() -> None:
    if PUB_ASSETS.exists():
        shutil.rmtree(PUB_ASSETS)
    PUB_ASSETS.mkdir(parents=True, exist_ok=True)
    copies = [
        (ASSETS / "backgrounds" / "celestial_golden.mp4", "celestial_golden.mp4"),
        (ASSETS / "backgrounds" / "celestial_emerald.mp4", "celestial_emerald.mp4"),
        (ASSETS / "backgrounds" / "celestial_purple.mp4", "celestial_purple.mp4"),
        (ASSETS / "deities" / "chakra.png", "chakra.png"),
        (ASSETS / "deities" / "sunday_surya.png", "sunday_surya.png"),
        (ASSETS / "deities" / "thursday_swami.png", "thursday_swami.png"),
        (ASSETS / "swami" / "swami_01.png", "swami_01.png"),
        (ASSETS / "zodiac" / "01_mesh.png", "01_mesh.png"),
        (ASSETS / "zodiac" / "02_vrishabh.png", "02_vrishabh.png"),
        (ASSETS / "zodiac" / "08_vrishchik.png", "08_vrishchik.png"),
        (ASSETS / "zodiac" / "12_meen.png", "12_meen.png"),
    ]
    for src, name in copies:
        if src.exists():
            shutil.copy2(src, PUB_ASSETS / name)
        else:
            print(f"[WARN] Asset missing: {src}", flush=True)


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


async def synth_audio(text: str, rate: str, out_mp3: Path) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice="mr-IN-ManoharNeural", rate=rate)
    await comm.save(str(out_mp3))


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return max(5.0, float(out))


def upload_unlisted_to_youtube(mp4_path: Path, title: str, description: str) -> str:
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.force-ssl"],
    )
    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": ["Bhagya Chakra", "V11 Trial", "Unlisted"],
            "categoryId": "22",
        },
        "status": {
            "privacyStatus": "unlisted",
            "selfDeclaredMadeForKids": False,
        },
    }
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(mp4_path), mimetype="video/mp4", resumable=True),
    )
    resp = req.execute()
    return resp["id"]


def main():
    stage_real_assets()
    bgm_path = ASSETS / "music" / "01_hamsadhwani.mp3"
    fps = 24
    seg_files = []

    for scene in SCENES:
        sid = scene["id"]
        audio_mp3 = OUT_DIR / f"{sid}.mp3"
        props_json = OUT_DIR / f"{sid}_props.json"
        raw_mp4 = OUT_DIR / f"{sid}_raw.mp4"
        final_seg = OUT_DIR / f"{sid}.mp4"

        print(f"[TRIAL_V11] Synthesizing {sid}...", flush=True)
        asyncio.run(synth_audio(scene["narration"], scene["rate"], audio_mp3))
        dur = probe_duration(audio_mp3)
        frames = int(dur * fps) + 12
        props = dict(scene["props"])
        props["durationSec"] = round(dur, 2)
        props_json.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

        print(f"[TRIAL_V11] Rendering REAL Daily Long + V11 layer for {sid} ({dur:.1f}s)...", flush=True)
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

        # Mix: voice + SFX (0.20) + BGM at 6.5% volume (strictly within 5%-8% rule!)
        sfx_path = ASSETS / "sfx" / scene["sfx"]
        if bgm_path.exists() and sfx_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(raw_mp4), "-i", str(audio_mp3),
                    "-stream_loop", "-1", "-i", str(bgm_path), "-i", str(sfx_path),
                    "-filter_complex",
                    "[2:a]volume=0.065[bgm];[3:a]volume=0.20[sfx];[1:a][bgm][sfx]amix=inputs=3:duration=first:dropout_transition=0[aout]",
                    "-map", "0:v", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    str(final_seg),
                ],
                check=True,
            )
        else:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(raw_mp4), "-i", str(audio_mp3), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(final_seg)],
                check=True,
            )
        seg_files.append(final_seg)

    concat_txt = OUT_DIR / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.name}'" for p in seg_files), encoding="utf-8")
    final_mp4 = OUT_DIR / "trial_v11_real_long.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(final_mp4)],
        cwd=str(OUT_DIR),
        check=True,
    )
    total_dur = probe_duration(final_mp4)
    title = "[UNLISTED TRIAL] भाग्यचक्र REAL Daily Long + V11 डायनॅमिक लेयर (३ जाने. २०२७)"
    desc = "हा फक्त खाजगी (Unlisted) V11 ट्रायल व्हिडिओ आहे — यात सर्व मूळ Daily Long ॲसेट्स + V11 डायनॅमिक चार्ट/काउंटर/गोचर चक्र/SFX/६.५% BGM आहेत."
    vid = upload_unlisted_to_youtube(final_mp4, title, desc)
    yt_url = f"https://www.youtube.com/watch?v={vid}"
    msg = (
        f"🎬 भाग्यचक्र REAL Daily Long + V11 ट्रायल तयार (Unlisted)!\n"
        f"⏱️ लांबी: {total_dur / 60:.1f} मिनिटे | खर्च: ₹0 (edge-tts + सर्व मूळ ॲसेट्स + 6.5% BGM)\n"
        f"🔗 थेट YouTube लिंक: {yt_url}"
    )
    print(msg, flush=True)
    send_telegram(msg)


if __name__ == "__main__":
    main()
