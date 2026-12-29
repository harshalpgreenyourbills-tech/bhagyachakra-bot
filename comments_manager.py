"""
Bhagya Chakra V10 — YouTube Unanswered Comments AI Manager
1) Daily review (11:00 AM IST): Fetches unanswered comments, drafts warm Marathi replies via Gemini AI,
   saves state to state/pending_comments.json, and sends Telegram review message with
   Approve / Reject / Modify + Proceed / Go buttons + direct YouTube comment links.
2) Reply dispatch: Smart IST window so viewers aren't disturbed late at night:
   - Proceed clicked before 18:00 IST -> send between 18:00 and 20:00 IST
   - Proceed clicked between 18:00 and 20:00 IST -> send right away with 25-75s human-like random gaps
   - Proceed clicked after 20:00 IST -> wait until next morning 08:30-10:30 IST
Note: YouTube Data API v3 does NOT expose endpoints for channel-owner Comment Like or Creator Heart.
Those remain a quick 1-tap action in YouTube Studio via the direct link included in Telegram.
"""
import argparse
import datetime
import json
import os
import random
import time
import urllib.request
from pathlib import Path

import pytz
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

IST = pytz.timezone("Asia/Kolkata")
ROOT_DIR = Path(__file__).resolve().parent
STATE_FILE = ROOT_DIR / "state" / "pending_comments.json"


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


def tg_call(method: str, data: dict) -> dict:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print(f"Telegram skipped ({method}): missing TELEGRAM_BOT_TOKEN")
        return {}
    url = f"https://api.telegram.org/bot{token}/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def compute_send_window(now_ist: datetime.datetime) -> tuple[datetime.datetime, str]:
    hour = now_ist.hour
    if hour < 18:
        start = now_ist.replace(hour=18, minute=0, second=0, microsecond=0)
        return start, "आज संध्याकाळी ६:०० ते ८:०० IST"
    if 18 <= hour < 20:
        return now_ist, "आता लगेच (मानवी पद्धतीने २५-७५ सेकंद अंतराने)"
    next_morning = (now_ist + datetime.timedelta(days=1)).replace(hour=8, minute=30, second=0, microsecond=0)
    return next_morning, "उद्या सकाळी ८:३० ते १०:३० IST"


def fetch_unanswered_comments(youtube, max_threads: int = 30) -> list[dict]:
    ch = youtube.channels().list(part="id", mine=True).execute()
    my_channel_id = ch["items"][0]["id"]
    resp = youtube.commentThreads().list(
        part="snippet,replies",
        allThreadsRelatedToChannelId=my_channel_id,
        maxResults=max_threads,
        order="time",
        textFormat="plainText",
    ).execute()

    pending = []
    for item in resp.get("items", []):
        top = item["snippet"]["topLevelComment"]
        top_sn = top["snippet"]
        if top_sn.get("authorChannelId", {}).get("value") == my_channel_id:
            continue
        replied_by_me = False
        for rep in item.get("replies", {}).get("comments", []):
            if rep["snippet"].get("authorChannelId", {}).get("value") == my_channel_id:
                replied_by_me = True
                break
        if replied_by_me:
            continue

        video_id = item["snippet"].get("videoId", "")
        pending.append({
            "thread_id": item["id"],
            "video_id": video_id,
            "author": top_sn.get("authorDisplayName", "दर्शक"),
            "text": top_sn.get("textDisplay", "").strip(),
            "published_at": top_sn.get("publishedAt", ""),
            "comment_url": f"https://www.youtube.com/watch?v={video_id}&lc={item['id']}" if video_id else "",
            "status": "pending",
            "reply": "",
        })
    return pending


RULEBOOK_FILE = ROOT_DIR / "assets" / "comment_replies_mr.json"
RASHI_KEYWORDS = ("मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तूळ", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन", "mesh", "vrushabh", "vrishabh", "mithun", "kark", "singh", "kanya", "tula", "vrishchik", "dhanu", "makar", "kumbh", "meen")


def _load_reply_rulebook() -> dict:
    try:
        if RULEBOOK_FILE.exists():
            return json.loads(RULEBOOK_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[COMMENTS] Rulebook load note: {exc}", flush=True)
    return {}


def _match_rulebook_reply(text: str, rb: dict, used: set[str]) -> str | None:
    t = (text or "").strip().lower()
    if not t:
        return None
    # Personal / long / custom question comments -> always go to AI
    custom_hints = ("?", "फायदा", "धनलाभ", "घर", "गाडी", "प्रॉपर्टी", "लग्न", "नोकरी", "आरोग्य", "खरे", "खरी", "सांगा", "उपाय", "कृपया", "माहिती")
    if len(t) > 55 or any(h in t for h in custom_hints):
        return None

    bucket = None
    if any(k in t for k in ("स्वामी", "swami", "अक्कलकोट", "akalkot", "samarth")):
        bucket = "swami_samarth"
    elif any(k in t for k in ("श्रीराम", "shriram", "jai shri ram", "जय श्री राम", "राम")):
        bucket = "shriram"
    elif any(k in t for k in ("महादेव", "mahadev", "shiva", "हर हर", "ओम नमः शिवाय")):
        bucket = "mahadev"
    elif any(k in t for k in ("गणपती", "ganpati", "मोरया", "morya", "bappa", "बाप्पा")):
        bucket = "ganpati"
    elif any(k in t for k in ("छान", "आवडला", "सुंदर", "खूप छान", "मस्त", "nice", "good", "super", "great")):
        bucket = "liked_video"
    elif any(k in t for k in ("धन्यवाद", "आभार", "thanks", "thank you")):
        bucket = "general_thanks"
    elif any(k in t for k in ("आशीर्वाद", "शुभेच्छा", "bless")):
        bucket = "blessings"
    elif len(t) <= 22 and any(r in t for r in RASHI_KEYWORDS):
        bucket = "rashi_only"

    if not bucket:
        return None
    opts = rb.get(bucket) or []
    if not opts:
        return None
    fresh = [o for o in opts if o not in used] or opts
    pick = random.choice(fresh)
    used.add(pick)
    return pick


def draft_ai_replies(comments: list[dict]) -> list[dict]:
    if not comments:
        return []
    rb = _load_reply_rulebook()
    used_replies: set[str] = set()
    need_ai: list[tuple[int, dict]] = []
    rb_count = 0

    for idx, c in enumerate(comments):
        rep = _match_rulebook_reply(c.get("text", ""), rb, used_replies)
        if rep:
            c["reply"] = rep
            c["status"] = "approved"
            c["source"] = "rulebook"
            rb_count += 1
        else:
            need_ai.append((idx, c))

    print(f"[COMMENTS] Rulebook handled {rb_count}/{len(comments)} comments (0 AI calls); AI queue: {len(need_ai)}", flush=True)
    if not need_ai:
        return comments

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    payload = [{"i": idx, "author": c["author"], "text": c["text"]} for idx, c in need_ai]
    prompt = (
        "तू 'भाग्यचक्र - आजचे राशीभविष्य' YouTube चॅनेलचा विनम्र मराठी कम्युनिटी मॅनेजर आहेस.\n"
        "खालील न दिलेल्या (unanswered) कमेंट्स वाचून प्रत्येकीसाठी लहान (१-२ ओळींचा), नैसर्गिक, आपुलकीचा मराठी रिप्लाय तयार कर.\n"
        "नियम:\n"
        "- भक्तीभाव असेल तर 'श्री स्वामी समर्थ!' ने सुरुवात किंवा शेवट कर.\n"
        "- धनलाभ, घर, गाडी किंवा भविष्यवाणी खरी ठरल्यास मनापासून अभिनंदन व ईश्वरी कृपेच्या शुभेच्छा दे.\n"
        "- स्पॅम/असभ्य कमेंट असेल तर action='reject' आणि reply='' ठेव.\n"
        "- आर्थिक लाभ किंवा भविष्यवाणीबाबत कोणतीही खोटी खात्री देऊ नकोस.\n\n"
        f"कमेंट्स: {json.dumps(payload, ensure_ascii=False)}\n\n"
        'फक्त JSON यादी परत कर: [{"i": 0, "action": "reply", "reply": "..."}]'
    )
    try:
        r = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        drafts = json.loads(r.text)
        by_i = {d["i"]: d for d in drafts if isinstance(d, dict) and "i" in d}
        for idx, c in need_ai:
            d = by_i.get(idx, {})
            if d.get("action") == "reject":
                c["status"] = "rejected"
                c["reply"] = ""
            else:
                c["reply"] = (d.get("reply") or "श्री स्वामी समर्थ! 🙏 आपल्या प्रेमळ प्रतिसादाबद्दल मनःपूर्वक धन्यवाद!").strip()
                c["status"] = "approved"
            c["source"] = "ai"
    except Exception as exc:
        print(f"[COMMENTS] AI reply draft fallback: {exc}", flush=True)
        for _, c in need_ai:
            c["reply"] = "श्री स्वामी समर्थ! 🙏 आपल्या प्रेमळ प्रतिसादाबद्दल मनःपूर्वक धन्यवाद!"
            c["status"] = "approved"
            c["source"] = "fallback"
    return comments


def send_telegram_review(comments: list[dict]) -> None:
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not chat_id:
        print("[COMMENTS] Missing TELEGRAM_CHAT_ID", flush=True)
        return
    if not comments:
        print("[COMMENTS] 0 unanswered comments found. Sending quiet status.", flush=True)
        tg_call("sendMessage", {
            "chat_id": chat_id,
            "text": "💬 भाग्यचक्र कमेंट्स रिपोर्ट: सध्या एकही न दिलेला (unanswered) कमेंट नाही. सर्व शांत आहे!",
        })
        return

    now_ist = datetime.datetime.now(IST)
    # V10.4.2 Fix: Paginate ALL comments (10 per Telegram message) so none are approved unseen,
    # and show accurate dispatch timing (since there is no 6 PM IST cron yet).
    page_size = 10
    total_pages = (len(comments) + page_size - 1) // page_size
    for page in range(total_pages):
        start_i = page * page_size
        end_i = min(start_i + page_size, len(comments))
        batch = comments[start_i:end_i]
        lines = [
            f"💬 भाग्यचक्र कमेंट्स रिपोर्ट ({now_ist.strftime('%d %b %Y, %I:%M %p')}) — भाग {page+1}/{total_pages}",
            f"एकूण: {len(comments)} (दाखवत आहोत: #{start_i+1} ते #{end_i})",
            "रिप्लाय वेळ: Proceed दाबताच लगेच (२५-७५ सेकंद मानवी अंतराने)",
            "━━━━━━━━━━━━━━━━━━",
        ]
        kb_rows = []
        for offset, c in enumerate(batch):
            idx = start_i + offset
            status_icon = "✅" if c.get("status") == "approved" else "🚫"
            short_cmt = (c["text"] or "").replace("\n", " ")[:65]
            short_rep = (c["reply"] or "(स्पॅम/वगळा)").replace("\n", " ")[:65]
            lines.append(
                f"{idx+1}) {status_icon} {c['author']}: {short_cmt}\n"
                f"   ↳ {short_rep} [लिंक]({c['comment_url']})"
            )
            kb_rows.append([
                {"text": f"✅ #{idx+1}", "callback_data": f"cmt_ok:{idx}"},
                {"text": f"❌ #{idx+1}", "callback_data": f"cmt_no:{idx}"},
                {"text": f"✏️ #{idx+1}", "callback_data": f"cmt_ed:{idx}"},
            ])

        lines.append("━━━━━━━━━━━━━━━━━━")
        if page == total_pages - 1:
            lines.append("टीप: Creator Heart साठी [लिंक] वर क्लिक करा.")
            kb_rows.append([{"text": f"🚀 Proceed / Go (सर्व {len(comments)} मंजूर रिप्लाय पाठवा)", "callback_data": "cmt_proceed"}])

        body_text = "\n".join(lines)[:3950]
        print(f"[COMMENTS] Sending digest page {page+1}/{total_pages} (#{start_i+1}-#{end_i})...", flush=True)
        res = tg_call("sendMessage", {
            "chat_id": chat_id,
            "text": body_text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
            "reply_markup": {"inline_keyboard": kb_rows},
        })
        print(f"[COMMENTS] Telegram sendMessage page {page+1} ok={res.get('ok')}", flush=True)
        if page < total_pages - 1:
            time.sleep(0.8)


def dispatch_approved_replies(youtube, dry_run: bool = False) -> None:
    if not STATE_FILE.exists():
        print("No pending_comments.json found.")
        return
    data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    now_ist = datetime.datetime.now(IST)
    scheduled_str = data.get("scheduled_send_ist")
    if scheduled_str and not dry_run:
        target = datetime.datetime.fromisoformat(scheduled_str)
        if now_ist < target:
            print(f"Waiting for smart window: {target.isoformat()} (now {now_ist.isoformat()})")
            return

    sent_count = 0
    for c in data.get("comments", []):
        if c.get("status") != "approved" or not c.get("reply"):
            continue
        if dry_run:
            print(f"[DRY RUN] Would reply to {c['thread_id']}: {c['reply']}")
            sent_count += 1
            continue
        try:
            youtube.comments().insert(
                part="snippet",
                body={
                    "snippet": {
                        "parentId": c["thread_id"],
                        "textOriginal": c["reply"],
                    }
                },
            ).execute()
            c["status"] = "sent"
            c["sent_at"] = datetime.datetime.now(IST).isoformat()
            sent_count += 1
            delay = random.randint(25, 75)
            print(f"Replied to {c['thread_id']}; sleeping {delay}s for human-like pacing...")
            time.sleep(delay)
        except Exception as exc:
            print(f"Reply failed for {c['thread_id']}: {exc}")
            c["status"] = "error"
            c["error"] = str(exc)[:200]

    STATE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if chat_id:
        tg_call("sendMessage", {
            "chat_id": chat_id,
            "text": f"✅ कमेंट्स रिप्लाय पूर्ण झाले: {sent_count} रिप्लाय पाठवले (मानवी २५-७५ सेकंद अंतराने).",
        })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["review", "send", "check_scope"], default="review")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    if args.mode == "check_scope":
        ch = youtube.channels().list(part="id,snippet", mine=True).execute()
        print("Token check OK for channel:", ch["items"][0]["snippet"]["title"])
        youtube.commentThreads().list(
            part="id", allThreadsRelatedToChannelId=ch["items"][0]["id"], maxResults=1
        ).execute()
        print("youtube.force-ssl comment read permission OK!")
        return

    if args.mode == "review":
        comments = fetch_unanswered_comments(youtube)
        print(f"[COMMENTS] Fetched {len(comments)} unanswered comments", flush=True)
        comments = draft_ai_replies(comments)
        print(f"[COMMENTS] Drafted replies for {len(comments)} comments", flush=True)
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps({
            "created_at": datetime.datetime.now(IST).isoformat(),
            "comments": comments,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        send_telegram_review(comments)
    elif args.mode == "send":
        dispatch_approved_replies(youtube, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
