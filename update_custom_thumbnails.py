"""
Bhagya Chakra V10.6.1 — Auto Custom Thumbnail Updater
Scans assets/custom_thumbnails/2027/*.png|jpg (plus optional monthly/ and weekly/),
matches each file strictly to the right YouTube video (never overwriting January 2027
Monthly videos with 2027 Annual thumbnails), skips already-unmatched future videos cleanly,
and sends a Telegram completion summary.
"""
import argparse
import json
import os
import urllib.request
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

RASHI_MAP = {
    "mesh": ("मेष", "mesh", "aries"),
    "vrishabh": ("वृषभ", "वृष", "vrishabh", "vrushabh", "taurus"),
    "mithun": ("मिथुन", "mithun", "gemini"),
    "kark": ("कर्क", "kark", "cancer"),
    "singh": ("सिंह", "singh", "leo"),
    "kanya": ("कन्या", "kanya", "virgo"),
    "tula": ("तूळ", "तुळ", "tula", "libra"),
    "vrishchik": ("वृश्चिक", "vrishchik", "scorpio"),
    "dhanu": ("धनु", "dhanu", "sagittarius"),
    "makar": ("मकर", "makar", "capricorn"),
    "kumbh": ("कुंभ", "kumbh", "aquarius"),
    "meen": ("मीन", "meen", "pisces"),
}

MONTHLY_KWS = ("मासिक", "monthly")
ANNUAL_EXCLUDE_KWS = ("मासिक", "monthly", "साप्ताहिक", "weekly", "#shorts", "shorts")


def get_credentials() -> Credentials:
    return Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.force-ssl"],
    )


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
        print(f"[THUMB] Telegram error: {exc}", flush=True)


def find_rashi_key(fname: str) -> str | None:
    low = fname.lower()
    for rk in RASHI_MAP:
        if rk in low:
            return rk
    return None


def is_matching_series(vtitle_lower: str, folder_str: str) -> bool:
    """Strictly separates Annual 2027 videos from January 2027 Monthly / Weekly / Shorts."""
    is_2027 = ("2027" in vtitle_lower or "२०२७" in vtitle_lower)
    f_low = folder_str.lower()
    if "monthly" in f_low:
        return is_2027 and any(k in vtitle_lower for k in MONTHLY_KWS)
    if "weekly" in f_low:
        return ("साप्ताहिक" in vtitle_lower or "weekly" in vtitle_lower)
    # Default: Annual 2027 folder strictly excludes Monthly, Weekly, and Shorts
    return is_2027 and not any(k in vtitle_lower for k in ANNUAL_EXCLUDE_KWS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", default="assets/custom_thumbnails/2027")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    tdir = Path(args.folder)
    if not tdir.exists():
        msg = f"⚠️ Thumbnail folder not found: {tdir}"
        print(msg)
        send_telegram(msg)
        return

    files = sorted([p for p in tdir.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")])
    if not files:
        print(f"No thumbnail images found in {tdir}")
        return

    yt = build("youtube", "v3", credentials=get_credentials())
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    uploads_id = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    videos = []
    token = None
    while len(videos) < 150:
        resp = yt.playlistItems().list(
            part="snippet,contentDetails", playlistId=uploads_id, maxResults=50, pageToken=token
        ).execute()
        for it in resp.get("items", []):
            videos.append((it["contentDetails"]["videoId"], it["snippet"]["title"]))
        token = resp.get("nextPageToken")
        if not token:
            break

    updated = []
    missed = []
    for fpath in files:
        rk = find_rashi_key(fpath.name)
        if not rk:
            missed.append(fpath.name)
            continue
        kws = RASHI_MAP[rk]
        match = None
        for vid, vtitle in videos:
            vt = vtitle.lower()
            if is_matching_series(vt, args.folder) and any(k.lower() in vt for k in kws):
                match = (vid, vtitle)
                break
        if not match:
            missed.append(fpath.name)
            continue
        vid, vtitle = match
        if args.dry_run:
            print(f"[DRY RUN] Would set {fpath.name} -> '{vtitle[:50]}' ({vid})")
        else:
            mime = "image/png" if fpath.suffix.lower() == ".png" else "image/jpeg"
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(fpath), mimetype=mime)).execute()
            print(f"Updated thumbnail {fpath.name} -> '{vtitle[:50]}' ({vid})")
        updated.append(f"{fpath.name} → {vtitle[:36]}")

    lines = [f"🖼️ कस्टम थंबनेल ऑटो-अपडेट पूर्ण! ({len(updated)} अपडेट, {len(missed)} अजून प्रलंबित)"]
    for u in updated[:15]:
        lines.append(f"  ✅ {u}")
    if missed:
        lines.append(f"  ⏭️ व्हिडिओ अपलोड बाकी: {', '.join(missed[:12])}")
    report = "\n".join(lines)
    print(report)
    send_telegram(report)


if __name__ == "__main__":
    main()
