"""
Bhagya Chakra V10.6 — Auto YouTube Playlist Sync
Reads ALL playlists on the authenticated channel, classifies every video by type
(Daily Long, Shorts, Weekly, Monthly, Annual 2027, Festival/Margashirsha),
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


RULES = [
    ("annual_2027", ("2027", "२०२७", "वार्षिक"), ("2027", "२०२७", "वार्षिक", "annual")),
    ("monthly", ("मासिक", "जानेवारी", "फेब्रुवारी", "डिसेंबर", "monthly"), ("मासिक", "monthly")),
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


def match_playlist(bucket: str, playlists: list[tuple[str, str]]) -> tuple[str, str] | None:
    for b, _, p_kws in RULES:
        if b != bucket:
            continue
        for pid, ptitle in playlists:
            pt = ptitle.lower()
            if any(k.lower() in pt for k in p_kws):
                return pid, ptitle
    return None


def fetch_existing_items(yt, playlist_id: str) -> set[str]:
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
        resp = yt.playlists().list(part="snippet", mine=True, maxResults=50, pageToken=token).execute()
        for it in resp.get("items", []):
            playlists.append((it["id"], it["snippet"]["title"]))
        token = resp.get("nextPageToken")
        if not token:
            break

    print(f"Found {len(playlists)} playlists:")
    for pid, pt in playlists:
        print(f"  - {pt} ({pid})")

    bucket_map = {}
    existing_cache = {}
    for b, _, _ in RULES:
        m = match_playlist(b, playlists)
        if m:
            bucket_map[b] = m
            existing_cache[m[0]] = fetch_existing_items(yt, m[0])
            print(f"Mapped bucket '{b}' -> '{m[1]}' ({len(existing_cache[m[0]])} existing)")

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

    added = {}
    skipped = 0
    for vid, vtitle in videos:
        b = classify_video(vtitle)
        if not b or b not in bucket_map:
            skipped += 1
            continue
        pid, ptitle = bucket_map[b]
        if vid in existing_cache[pid]:
            continue
        if args.dry_run:
            print(f"[DRY RUN] Would add '{vtitle[:45]}' -> '{ptitle}'")
        else:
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
                existing_cache[pid].add(vid)
                print(f"Added '{vtitle[:45]}' -> '{ptitle}'")
            except Exception as exc:
                print(f"Failed adding {vid} to {ptitle}: {exc}")
                continue
        added[ptitle] = added.get(ptitle, 0) + 1

    total_added = sum(added.values())
    lines = [f"📂 भाग्यचक्र Auto-Playlist सिंक पूर्ण! (नवीन ॲड: {total_added}, मॅच न झालेले: {skipped})"]
    for pt, cnt in added.items():
        lines.append(f"  • {pt}: +{cnt} व्हिडिओ")
    if not bucket_map:
        lines.append("⚠️ कोणत्याही प्लेलिस्टचे नाव जुळले नाही. कृपया प्लेलिस्ट नावे तपासा.")
    report = "\n".join(lines)
    print(report)
    send_telegram(report)


if __name__ == "__main__":
    main()
