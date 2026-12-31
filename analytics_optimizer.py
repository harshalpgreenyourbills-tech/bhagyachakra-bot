import datetime
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

import pytz
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

IST = pytz.timezone("Asia/Kolkata")
ROOT_DIR = Path(__file__).resolve().parent
STRATEGY_FILE = ROOT_DIR / "assets" / "strategy.json"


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


def send_telegram_alert(message: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram alert skipped (missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID).")
        return
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
        print("Telegram analytics alert sent.")
    except Exception as exc:
        print(f"Telegram alert failed: {exc}")


def main():
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    yt_analytics = build("youtubeAnalytics", "v2", credentials=creds)

    # V10.6 Thinking Brain: use finalized data up to 2 days prior (YouTube Analytics lag)
    today_ist = datetime.datetime.now(IST).date()
    end_date = today_ist - datetime.timedelta(days=2)
    start_date = end_date - datetime.timedelta(days=14)
    target_date_2027 = datetime.date(2027, 1, 22)
    days_to_target = max(1, (target_date_2027 - today_ist).days)

    ch_resp = youtube.channels().list(part="contentDetails,statistics", mine=True).execute()
    ch_item = ch_resp["items"][0]
    ch_stats = ch_item.get("statistics", {})
    total_subs = int(ch_stats.get("subscriberCount", 0))
    total_ch_views = int(ch_stats.get("viewCount", 0))

    uploads_pl = ch_item["contentDetails"]["relatedPlaylists"]["uploads"]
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

    analytics_rows = []
    analytics_error = ""
    try:
        rep = yt_analytics.reports().query(
            ids="channel==MINE",
            startDate=start_date.strftime("%Y-%m-%d"),
            endDate=end_date.strftime("%Y-%m-%d"),
            metrics="views,estimatedMinutesWatched,averageViewDuration,likes,subscribersGained",
            dimensions="day",
            sort="day",
        ).execute()
        analytics_rows = rep.get("rows", [])
    except Exception as e:
        analytics_error = str(e)
        print(f"Analytics API query note: {e}")

    views_14d = sum(r[1] for r in analytics_rows) if analytics_rows else 0
    watch_hours_14d = round(sum(r[2] for r in analytics_rows) / 60.0, 1) if analytics_rows else 0.0
    total_w_views = sum(r[1] for r in analytics_rows) if analytics_rows else 0
    avg_avd_sec = int(sum(r[1] * r[3] for r in analytics_rows) / total_w_views) if total_w_views > 0 else 0
    subs_14d = sum(r[5] for r in analytics_rows) if analytics_rows else 0
    avd_m, avd_s = divmod(avg_avd_sec, 60)

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
You are a Marathi YouTube Growth & SEO Strategist for 'भाग्यचक्र - आजचे राशीभविष्य'.
Analyze the last 14 days of video performance and analytics below and produce a concise Marathi JSON strategy to improve CTR, retention, and subscribers:

Videos: {json.dumps(video_summaries, ensure_ascii=False)}
Daily Analytics (day, views, watch_mins, avg_view_sec, likes, subs_gained): {json.dumps(analytics_rows, ensure_ascii=False)}

Return ONLY valid JSON:
{{
  "updated_at": "{end_date.isoformat()}",
  "best_title_pattern": "मराठी कीवर्ड्स असलेला सर्वोत्तम टायटल पॅटर्न",
  "recommended_hook_style": "पहिल्या २० सेकंदांसाठी सर्वोत्तम हुक व सल्ला",
  "shorts_tip": "Shorts साठी खास सूचना",
  "extra_seo_tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
}}
"""
    strategy = {}
    try:
        resp = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        strategy = json.loads(resp.text)
        STRATEGY_FILE.parent.mkdir(parents=True, exist_ok=True)
        STRATEGY_FILE.write_text(json.dumps(strategy, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Updated assets/strategy.json successfully!")
    except Exception as e:
        print(f"Strategy generation note: {e}")

    ai_insight_text = ""
    try:
        insight_prompt = f"""
तू 'भाग्यचक्र - आजचे राशीभविष्य' YouTube चॅनेलचा अनुभवी मराठी Growth Analyst आहेस.
मुख्य उद्दिष्ट: वॉच-अवर्स आणि सबस्क्रायबर्स वेगवान वाढवून चॅनेल मोनेटाइज व स्थिर उत्पन्नक्षम करणे.

मागील १४ दिवसांचा डेटा:
- एकूण Subscribers: {total_subs} (१४ दिवसांत +{subs_14d})
- एकूण Views: {total_ch_views:,} | १४ दिवसांत Watch Time: {watch_hours_14d} तास ({views_14d:,} views)
- सरासरी AVD: {avd_m}:{avd_s:02d}
- व्हिडिओ यादी: {json.dumps(video_summaries, ensure_ascii=False)}
- रोजचा डेटा: {json.dumps(analytics_rows, ensure_ascii=False)}

कृपया फक्त शुद्ध मराठीत, Telegram वर वाचायला सोपा असा थेट विश्लेषण रिपोर्ट द्या (कच्चे आकडे पुन्हा लिहू नका):
१) ✅ काय चालले आणि का? (सर्वोत्तम २-३ व्हिडिओंचे कारण — विषय, टायटल शब्द, कालावधी, वेळ)
२) ⚠️ कुठे गळती झाली आणि का? (कमी कामगिरी करणारे व्हिडिओ/तफावत)
३) 🎯 पुढच्या ७ दिवसांसाठी ३ ठोस आणि मोजता येणारे बदल (नेमके छोटे प्रयोग)
"""
        ir = client.models.generate_content(model="gemini-3.5-flash-lite", contents=insight_prompt)
        ai_insight_text = (ir.text or "").strip()
    except Exception as e:
        print(f"AI insight generation note: {e}")

    top_vids = sorted(video_summaries, key=lambda x: x["views"], reverse=True)[:3]
    top_lines = "\n".join([f"  {i+1}. {v['views']} views — {v['title'][:42]}..." for i, v in enumerate(top_vids)])
    est_total_wh = watch_hours_14d
    msg = (
        f"📊 भाग्यचक्र AI Analytics रिपोर्ट (अंतिम डेटा: {end_date.strftime('%d %b %Y')} पर्यंत)\n\n"
        f"👥 Subscribers: {total_subs} (१४ दिवसांत +{subs_14d}) | ⏱️ १४ दिवसांत Watch Time: {est_total_wh} तास | ⏳ AVD: {avd_m}:{avd_s:02d}\n"
        f"🎯 लक्ष्य (22 Jan 2027): फक्त {days_to_target} दिवस बाकी (4,000 तासांसाठी Studio मधील एकूण तास तपासा)\n"
        f"🏆 टॉप ३ व्हिडिओ:\n{top_lines}"
    )
    if ai_insight_text:
        msg += f"\n\n🧠 AI कारणमीमांसा व नियोजन:\n{ai_insight_text[:2800]}"
    elif strategy.get("recommended_hook_style"):
        msg += f"\n\n💡 सल्ला: {strategy['recommended_hook_style']}"
    if analytics_error:
        msg += "\n\n⚠️ टीप: Watch Time साठी Google Cloud मध्ये 'YouTube Analytics API' Enable करा आणि yt-analytics.readonly स्कोपसह नवीन Refresh Token घ्या."
    send_telegram_alert(msg)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        send_telegram_alert(f"❌ भाग्यचक्र Analytics रिपोर्ट फेल झाला!\n⚠️ कारण: {str(exc)[:300]}")
        raise
