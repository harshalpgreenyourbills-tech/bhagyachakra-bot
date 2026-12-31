"""
Bhagya Chakra V10.6.1 — Auto YouTube Playlist Sync
Reads ALL playlists on the authenticated channel, classifies every video by type
(Monthly, Annual 2027, Weekly, Festival/Margashirsha, Shorts, Daily Long),
adds missing videos safely without duplicates, and sends a Telegram completion report.
"""
import argparse
import json
import os
import urllib.request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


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
        print(f"[PLAYLIST] Telegram error: {exc}", flush=True)


# V10.6.1 Fix: monthly MUST be checked before annual_2027 so "जानेवारी 2027 मासिक"
# goes strictly to the Monthly playlist rather than Annual 2027.
RULES = [
    ("monthly", ("मासिक", "monthly"), ("मासिक", "monthly")),
    ("annual_2027", ("2027", "२०२७", "वार्षिक"), ("2027", "२०२७", "वार्षिक", "annual")),
    ("weekly", ("साप्ताहिक", "आठवडा", "weekly"), ("साप्ताहिक", "weekly")),
    ("festival", ("मार्गशीर्ष", "महालक्ष्मी", "व्रत", "सण", "एकादशी", "festival", "उपाय"), ("व्रत", "सण", "मार्गशीर्ष", "विशेष", "उपाय", "festival")),
    ("shorts", ("shorts", "#shorts", "एका मिनिटात", "१ मिनिटात", "शॉर्ट्स"), ("short", "शॉर्ट्स", "एका मिनिटात")),
    ("daily_long", ("आजचे राशीभविष्य", "दैनिक राशीभविष्य", "पंचांग व १२ राशींचे भविष्य"), ("आजचे", "दैनिक", "daily", "राशीभविष्य")),
]


def classify_video(title: str) -> str | None:
    t = (title or "").lower()
    for bucket, v_kws, _ in RULES:
        if any(k.lower() in t for k in v_kws):
            return bucket
    return None


def match_playlist_for_bucket(playlists: list[dict], bucket: str) -> dict | None:
    rule = next((r for r in RULES if r[0] == bucket), None)
    if not rule:
        return None
    _, _, p_kws = rule
    for pl in playlists:
        ptitle = pl["snippet"]["title"].lower()
        if any(k.lower() in ptitle for k in p_kws):
            return pl
    return None


def fetch_playlist_video_ids(yt, playlist_id: str) -> set[str]:
    vids = set()
    token = None
    while True:
        resp = yt.playlistItems().list(
            part="contentDetails", playlistId=playlist_id, maxResults=50, pageToken=token
        ).execute()
        for it in resp.get("items", []):
            vids.add(it["contentDetails"]["videoId"])
        token = resp.get("nextPageToken")
        if not token:
            break
    return vids


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-videos", type=int, default=150)
    args = parser.parse_args()

    yt = build("youtube", "v3", credentials=get_credentials())
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    uploads_id = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    playlists = []
    token = None
    while True:
        resp = yt.playlists().list(part="snippet,contentDetails", mine=True, maxResults=50, pageToken=token).execute()
        playlists.extend(resp.get("items", []))
        token = resp.get("nextPageToken")
        if not token:
            break

    print(f"[PLAYLIST] Found {len(playlists)} playlists on channel.", flush=True)
    bucket_to_pl = {}
    pl_existing = {}
    for bucket, _, _ in RULES:
        pl = match_playlist_for_bucket(playlists, bucket)
        if pl:
            pid = pl["id"]
            bucket_to_pl[bucket] = pl
            pl_existing[pid] = fetch_playlist_video_ids(yt, pid)
            print(f"  - {bucket} -> '{pl['snippet']['title']}' ({len(pl_existing[pid])} existing)", flush=True)

    videos = []
    token = None
    while len(videos) < args.max_videos:
        resp = yt.playlistItems().list(
            part="snippet,contentDetails", playlistId=uploads_id, maxResults=50, pageToken=token
        ).execute()
        for it in resp.get("items", []):
            videos.append((it["contentDetails"]["videoId"], it["snippet"]["title"]))
        token = resp.get("nextPageToken")
        if not token:
            break

    added_counts = {}
    skipped = 0
    errors = 0
    for vid, vtitle in videos:
        bucket = classify_video(vtitle)
        if not bucket or bucket not in bucket_to_pl:
            skipped += 1
            continue
        pl = bucket_to_pl[bucket]
        pid = pl["id"]
        if vid in pl_existing[pid]:
            continue
        if args.dry_run:
            print(f"[DRY RUN] Would add '{vtitle[:45]}' -> '{pl['snippet']['title']}'")
            added_counts[pl["snippet"]["title"]] = added_counts.get(pl["snippet"]["title"], 0) + 1
            pl_existing[pid].add(vid)
            continue
        try:
            yt.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": pid,
                        "resourceId": {"kind": "youtube#video", "videoId": vid},
                    }
                },
            ).execute()
            pl_existing[pid].add(vid)
            added_counts[pl["snippet"]["title"]] = added_counts.get(pl["snippet"]["title"], 0) + 1
            print(f"[PLAYLIST] Added '{vtitle[:45]}' -> '{pl['snippet']['title']}'", flush=True)
        except Exception as exc:
            errors += 1
            print(f"[PLAYLIST] Insert error ({vid}): {exc}", flush=True)

    total_added = sum(added_counts.values())
    mode_tag = " (DRY RUN)" if args.dry_run else ""
    lines = [f"✅ प्लेलिस्ट ऑटो-सिंक पूर्ण{mode_tag}!"]
    lines.append(f"• तपासलेले व्हिडिओ: {len(videos)} | नवीन जोडलेले: {total_added} | त्रुटी: {errors}")
    if added_counts:
        for pname, cnt in added_counts.items():
            lines.append(f"  + {pname}: {cnt}")
    else:
        lines.append("• सर्व व्हिडिओ आधीपासूनच योग्य प्लेलिस्टमध्ये आहेत.")
    report = "\n".join(lines)
    print(report, flush=True)
    send_telegram(report)


if __name__ == "__main__":
    main()
