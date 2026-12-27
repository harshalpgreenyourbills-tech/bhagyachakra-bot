"""
One-time retroactive thumbnail updater for existing Bhagya Chakra Long videos.
Uses the approved V10 unified Daily Long style (pure black, NO chakra, bright golden glow,
large Swami ~600px, big '॥ श्री स्वामी समर्थ ॥' without pill/strip).
Default is --dry-run for complete safety!
"""
import argparse
import os
import re
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import generate_and_upload as gu


def iso_duration_seconds(dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur or "")
    if not m:
        return 0
    h, mn, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mn * 60 + s


def detect_mode_and_labels(title: str) -> tuple[str, str, str]:
    t = title or ""
    if "साप्ताहिक" in t:
        return "weekly", "", "७ दिवस १२ राशींचा वेग"
    if "वार्षिक" in t or "2027" in t or "२०२७" in t:
        return "annual_2027", "२०२७ विशेष", ""
    if "मासिक" in t:
        return "monthly", "मासिक विशेष", ""
    if any(k in t for k in ("जयंती", "एकादशी", "अमावस्या", "पौर्णिमा", "संक्रांत", "गुरुवार")):
        return "festival", "विशेष पर्व", ""
    return "long", "", ""


def get_credentials() -> Credentials:
    return Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=[
            "https://www.googleapis.com/auth/youtube.force-ssl",
            "https://www.googleapis.com/auth/youtube.readonly",
        ],
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-videos", type=int, default=20)
    args = parser.parse_args()

    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    ch = youtube.channels().list(part="contentDetails", mine=True).execute()
    uploads_pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

    pl = youtube.playlistItems().list(
        part="snippet", playlistId=uploads_pl, maxResults=min(50, args.max_videos * 2)
    ).execute()
    vid_ids = [i["snippet"]["resourceId"]["videoId"] for i in pl.get("items", [])]
    if not vid_ids:
        print("No videos found.")
        return

    vids = youtube.videos().list(part="snippet,contentDetails", id=",".join(vid_ids)).execute().get("items", [])
    font_path = gu.find_marathi_font()
    out_dir = Path("tmp_thumbs")
    out_dir.mkdir(exist_ok=True)

    updated = 0
    for v in vids:
        if updated >= args.max_videos:
            break
        secs = iso_duration_seconds(v["contentDetails"]["duration"])
        if secs < 240:
            continue
        vid = v["id"]
        title = v["snippet"]["title"]
        mode, badge, hook = detect_mode_and_labels(title)
        m_date = re.search(r"(\d{1,2}\s+[\u0900-\u097F]+)", title)
        date_str = m_date.group(1) if m_date else "विशेष दिन"
        weekday_mr = next((w for w in gu.WEEKDAYS_MR if w in title), "विशेष")
        out_png = out_dir / f"{vid}.png"
        gu.render_marathi_thumbnail(
            date_str=date_str,
            weekday_idx=0,
            weekday_mr=weekday_mr,
            deity_png=gu.ASSETS_DIR / "deities" / "thursday_swami.png",
            chakra_png=gu.ASSETS_DIR / "deities" / "chakra.png",
            out_png=out_png,
            font_path=font_path,
            festival_badge=badge,
            mode=mode,
            hook_line=hook,
        )
        if args.dry_run:
            print(f"[DRY RUN] Generated {out_png} for {vid} ({mode}) | {title[:45]}")
        else:
            youtube.thumbnails().set(
                videoId=vid,
                media_body=MediaFileUpload(str(out_png), mimetype="image/png"),
            ).execute()
            print(f"UPDATED thumbnail for {vid} ({mode}) | {title[:45]}")
        updated += 1
    print(f"Done. Processed {updated} Long videos (dry_run={args.dry_run}).")


if __name__ == "__main__":
    main()
