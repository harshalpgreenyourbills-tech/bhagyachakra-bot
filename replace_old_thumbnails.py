"""
V10.2 Retroactive Thumbnail Updater for Bhagya Chakra Long Videos.
- Uses the approved V10 unified Daily Long style (pure black, NO chakra,
  bright golden glow, ~600px Swami Samarth, big '॥ श्री स्वामी समर्थ ॥' with NO pill).
- Always skips Shorts (duration < 240s).
- Paginates through uploads playlist back to --since-date (default: 2026-11-25).
- Optional --skip-daily flag to update only Weekly / Monthly / Annual / Festival Longs.
- Default is --dry-run for safety.
"""
import argparse
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

import generate_and_upload as gu

RASHI_PATTERNS = [
    ("मेष", "मेष"),
    ("वृषभ", "वृषभ"),
    ("मिथुन", "मिथुन"),
    ("कर्क", "कर्क"),
    ("सिंह", "सिंह"),
    ("कन्या", "कन्या"),
    ("तूळ", "तूळ"),
    ("तुळ", "तूळ"),
    ("तुला", "तूळ"),
    ("वृश्चिक", "वृश्चिक"),
    ("धनु", "धनु"),
    ("मकर", "मकर"),
    ("कुंभ", "कुंभ"),
    ("मीन", "मीन"),
]

MARATHI_MONTH_NAMES = [
    "जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून",
    "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर",
]

FESTIVAL_KEYWORDS = (
    "जयंती", "एकादशी", "अमावस्या", "अमावास्या", "पौर्णिमा",
    "संक्रांत", "चतुर्थी", "प्रदोष", "शिवरात्री", "महालक्ष्मी व्रत",
    "मार्गशीर्ष गुरुवार", "विशेष पर्व", "दसरा", "दिवाळी", "गुढीपाडवा",
)

DEVA_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")


def iso_duration_seconds(dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur or "")
    if not m:
        return 0
    h, mn, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mn * 60 + s


def extract_rashi(title: str) -> str:
    for pat, canonical in RASHI_PATTERNS:
        if pat in (title or ""):
            return canonical
    return ""


def extract_weekday(title: str) -> tuple[int, str]:
    days_map = gu.MARATHI_DAYS
    for idx, name in days_map.items():
        if name in (title or ""):
            return idx, name
    return 0, "विशेष"


def extract_date_str(title: str, published_at: str = "") -> str:
    t = (title or "").translate(DEVA_TO_ASCII)
    m = re.search(r"(\d{1,2}\s+[\u0900-\u097F]+)", t)
    if m:
        candidate = m.group(1).strip()
        if any(mo in candidate for mo in MARATHI_MONTH_NAMES):
            return candidate
    if published_at:
        try:
            dt = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            month_mr = MARATHI_MONTH_NAMES[dt.month - 1]
            return f"{dt.day} {month_mr}"
        except ValueError:
            pass
    return "विशेष दिन"


def detect_video_meta(title: str, published_at: str = "") -> dict:
    """
    Accurately classify title into mode + thumbnail text fields.
    Checks 'साप्ताहिक' and 'आजचे राशीभविष्य' FIRST so Thursday Daily Longs
    are NEVER misclassified as festivals.
    """
    t = (title or "").strip()
    t_ascii = t.translate(DEVA_TO_ASCII)
    rashi = extract_rashi(t)
    weekday_idx, weekday_mr = extract_weekday(t)
    month_in_title = next((m for m in MARATHI_MONTH_NAMES if m in t), "")

    # 1. Weekly
    if "साप्ताहिक" in t:
        return {
            "mode": "weekly",
            "date_str": extract_date_str(t, published_at),
            "weekday_idx": weekday_idx,
            "weekday_mr": weekday_mr,
            "festival_badge": "",
            "special_heading": "",
            "hook_line": "७ दिवस १२ राशींचा वेग",
            "is_daily": False,
        }

    # 2. Daily Long (MUST come before festival keywords like गुरुवार)
    if "आजचे राशीभविष्य" in t:
        return {
            "mode": "long",
            "date_str": extract_date_str(t, published_at),
            "weekday_idx": weekday_idx,
            "weekday_mr": weekday_mr if weekday_mr != "विशेष" else "आजचे",
            "festival_badge": "",
            "special_heading": "",
            "hook_line": "",
            "is_daily": True,
        }

    # 3. Monthly (covers both 'मासिक' AND titles like 'जानेवारी 2027 राशीभविष्य')
    has_year = bool(re.search(r"202[6-9]", t_ascii))
    if "मासिक" in t or (month_in_title and has_year and "वार्षिक" not in t and "डिसेंबर" not in t):
        yr_m = re.search(r"(202[6-9])", t_ascii)
        yr_str = yr_m.group(1) if yr_m else "2027"
        yr_deva = yr_str.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
        mo_str = month_in_title or "मासिक"
        return {
            "mode": "monthly",
            "date_str": f"{mo_str} {yr_deva}",
            "weekday_idx": 0,
            "weekday_mr": "विशेष",
            "festival_badge": f"{rashi} राशी" if rashi else "मासिक विशेष",
            "special_heading": f"{rashi} राशी" if rashi else "",
            "hook_line": "",
            "is_daily": False,
        }

    # 4. Annual 2027
    if "वार्षिक" in t or "2027" in t_ascii:
        return {
            "mode": "annual_2027",
            "date_str": "वर्ष २०२७",
            "weekday_idx": 0,
            "weekday_mr": "विशेष",
            "festival_badge": "",
            "special_heading": f"{rashi} राशी" if rashi else "",
            "hook_line": "",
            "is_daily": False,
        }

    # 5. Festival / Special
    if any(k in t for k in FESTIVAL_KEYWORDS):
        left = t.split("|")[0].strip()
        left_clean = re.sub(r"\d{1,2}\s+[\u0900-\u097F]+(\s+202\d)?", "", left).strip(" -|:,")
        fest_label = left_clean if left_clean else "विशेष पर्व"
        return {
            "mode": "festival",
            "date_str": extract_date_str(t, published_at),
            "weekday_idx": weekday_idx,
            "weekday_mr": weekday_mr,
            "festival_badge": fest_label,
            "special_heading": fest_label,
            "hook_line": "",
            "is_daily": False,
        }

    # 6. Fallback Long
    return {
        "mode": "long",
        "date_str": extract_date_str(t, published_at),
        "weekday_idx": weekday_idx,
        "weekday_mr": weekday_mr,
        "festival_badge": "",
        "special_heading": "",
        "hook_line": "",
        "is_daily": True,
    }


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


def fetch_upload_ids_since(youtube, uploads_pl: str, since_dt: datetime, hard_cap: int = 300) -> list[str]:
    vid_ids: list[str] = []
    page_token = None
    while len(vid_ids) < hard_cap:
        resp = youtube.playlistItems().list(
            part="snippet,contentDetails",
            playlistId=uploads_pl,
            maxResults=50,
            pageToken=page_token,
        ).execute()
        items = resp.get("items", [])
        if not items:
            break
        reached_older = False
        for item in items:
            pub_str = item.get("contentDetails", {}).get("videoPublishedAt") or item["snippet"].get("publishedAt", "")
            vid = item["snippet"]["resourceId"]["videoId"]
            if pub_str:
                try:
                    pub_dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                    if pub_dt < since_dt:
                        reached_older = True
                        break
                except ValueError:
                    pass
            vid_ids.append(vid)
        if reached_older:
            break
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return vid_ids


def fetch_video_details_batched(youtube, vid_ids: list[str]) -> list[dict]:
    out: list[dict] = []
    for i in range(0, len(vid_ids), 50):
        chunk = vid_ids[i : i + 50]
        resp = youtube.videos().list(
            part="snippet,contentDetails,status",
            id=",".join(chunk),
        ).execute()
        out.extend(resp.get("items", []))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Generate PNGs without uploading to YouTube")
    parser.add_argument("--max-videos", type=int, default=0, help="0 = all matching videos since --since-date")
    parser.add_argument("--since-date", type=str, default="2026-11-25", help="UTC cutoff YYYY-MM-DD (inclusive)")
    parser.add_argument("--skip-daily", action="store_true", help="Skip Daily Long videos")
    args = parser.parse_args()

    since_dt = datetime.strptime(args.since_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    ch = youtube.channels().list(part="contentDetails", mine=True).execute()
    uploads_pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

    vid_ids = fetch_upload_ids_since(youtube, uploads_pl, since_dt)
    print(f"Found {len(vid_ids)} total uploads since {args.since_date} (including Shorts/Unlisted/Scheduled).")
    if not vid_ids:
        print("No videos found.")
        return

    vids = fetch_video_details_batched(youtube, vid_ids)
    font_path = gu.find_devanagari_font()
    out_dir = Path("tmp_thumbs")
    out_dir.mkdir(exist_ok=True)

    updated = 0
    skipped_shorts = 0
    skipped_daily = 0
    errors = 0

    for v in vids:
        if args.max_videos > 0 and updated >= args.max_videos:
            break
        secs = iso_duration_seconds(v.get("contentDetails", {}).get("duration", ""))
        if secs < 240:
            skipped_shorts += 1
            continue

        vid = v["id"]
        title = v["snippet"].get("title", "")
        pub_at = v["snippet"].get("publishedAt", "")
        privacy = v.get("status", {}).get("privacyStatus", "?")
        meta = detect_video_meta(title, pub_at)

        if args.skip_daily and meta["is_daily"]:
            skipped_daily += 1
            continue

        out_png = out_dir / f"{vid}.png"
        gu.render_marathi_thumbnail(
            date_str=meta["date_str"],
            weekday_idx=meta["weekday_idx"],
            weekday_mr=meta["weekday_mr"],
            deity_png=gu.ASSETS_DIR / "deities" / "thursday_swami.png",
            chakra_png=gu.ASSETS_DIR / "deities" / "chakra.png",
            out_png=out_png,
            font_path=font_path,
            festival_badge=meta["festival_badge"],
            mode=meta["mode"],
            special_heading=meta["special_heading"],
            hook_line=meta["hook_line"],
        )

        label_info = f"top='{meta['date_str']}' mid='{meta['festival_badge'] or meta['special_heading'] or meta['weekday_mr']}'"
        if args.dry_run:
            print(f"[DRY RUN] {vid} | {privacy:9s} | {meta['mode']:11s} | {label_info} | {title[:45]}")
            updated += 1
        else:
            try:
                youtube.thumbnails().set(
                    videoId=vid,
                    media_body=MediaFileUpload(str(out_png), mimetype="image/png"),
                ).execute()
                print(f"[UPDATED] {vid} | {privacy:9s} | {meta['mode']:11s} | {label_info} | {title[:45]}")
                updated += 1
                time.sleep(0.4)
            except HttpError as e:
                errors += 1
                print(f"[ERROR]   {vid} | {meta['mode']:11s} | {e}")

    print(
        f"\nSUMMARY: processed={updated}, skipped_shorts={skipped_shorts}, "
        f"skipped_daily={skipped_daily}, errors={errors}, since={args.since_date}, dry_run={args.dry_run}"
    )


if __name__ == "__main__":
    main()
