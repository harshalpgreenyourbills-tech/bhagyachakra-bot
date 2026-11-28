import datetime
import json
import os
from pathlib import Path

import pytz
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

IST = pytz.timezone("Asia/Kolkata")
STRATEGY_FILE = Path(__file__).resolve().parent / "strategy_notes.json"


def get_credentials() -> Credentials:
    return Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly",
            "https://www.googleapis.com/auth/yt-analytics.readonly",
        ],
    )


def main():
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    yt_analytics = build("youtubeAnalytics", "v2", credentials=creds)

    end_date = datetime.datetime.now(IST).date()
    start_date = end_date - datetime.timedelta(days=14)

    # 1. Fetch recent uploaded videos
    ch_resp = youtube.channels().list(part="contentDetails,statistics", mine=True).execute()
    uploads_pl = ch_resp["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl_items = youtube.playlistItems().list(part="snippet", playlistId=uploads_pl, maxResults=15).execute()

    video_ids = [item["snippet"]["resourceId"]["videoId"] for item in pl_items.get("items", [])]
    if not video_ids:
        print("No videos found.")
        return

    vids_resp = youtube.videos().list(part="snippet,statistics,contentDetails", id=",".join(video_ids)).execute()
    video_summaries = []
    for v in vids_resp.get("items", []):
        st = v.get("statistics", {})
        video_summaries.append({
            "id": v["id"],
            "title": v["snippet"]["title"],
            "publishedAt": v["snippet"]["publishedAt"],
            "duration": v["contentDetails"]["duration"],
            "views": int(st.get("viewCount", 0)),
            "likes": int(st.get("likeCount", 0)),
            "comments": int(st.get("commentCount", 0)),
        })

    # 2. Fetch Analytics summary
    analytics_data = {}
    try:
        rep = yt_analytics.reports().query(
            ids="channel==MINE",
            startDate=start_date.strftime("%Y-%m-%d"),
            endDate=end_date.strftime("%Y-%m-%d"),
            metrics="views,estimatedMinutesWatched,averageViewDuration,likes,subscribersGained",
            dimensions="day",
            sort="day",
        ).execute()
        analytics_data = rep.get("rows", [])
    except Exception as e:
        print(f"Analytics API query note (ensure YouTube Analytics API is enabled & token updated): {e}")

    # 3. Ask Gemini to synthesize actionable SEO & Hook strategy
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
You are a Marathi YouTube Growth & SEO Strategist for 'भाग्यचक्र - आजचे राशीभविष्य'.
Analyze the last 14 days of video performance and analytics below and produce a concise JSON strategy to improve CTR, retention, and Shorts views for next week:

Videos: {json.dumps(video_summaries, ensure_ascii=False)}
Daily Analytics (day, views, watch_mins, avg_view_sec, likes, subs_gained): {json.dumps(analytics_data, ensure_ascii=False)}

Return ONLY valid JSON:
{{
  "updated_at": "{end_date.isoformat()}",
  "best_title_pattern": "मराठी + इंग्रजी कीवर्ड्स असलेला सर्वोत्तम टायटल पॅटर्न",
  "recommended_hook_style": "थंबनेल आणि पहिल्या ३ सेकंदांसाठी सर्वोत्तम हुक",
  "shorts_tip": "Shorts साठी खास सूचना",
  "extra_seo_tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
}}
"""
    resp = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    strategy = json.loads(resp.text)
    STRATEGY_FILE.write_text(json.dumps(strategy, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Updated strategy_notes.json successfully!")


if __name__ == "__main__":
    main()
