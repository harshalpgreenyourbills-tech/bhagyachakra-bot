/**
 * Bhagya Chakra V10.1 — Free Cloudflare Worker for Telegram /newvideo Bot Form
 * Handles:
 *  1) "/newvideo" command -> replies with button opening GitHub Pages single-page form
 *  2) WebApp form submission (web_app_data) -> triggers GitHub Actions custom_video.yml
 *
 * Environment Variables (set in Cloudflare Worker Settings -> Variables & Secrets):
 *  - TELEGRAM_BOT_TOKEN
 *  - TELEGRAM_CHAT_ID (your chat id for security)
 *  - GITHUB_TOKEN (Fine-grained PAT with Actions: write on bhagyachakra-bot)
 *  - GITHUB_REPO (harshalpgreenyourbills-tech/bhagyachakra-bot)
 *  - FORM_URL (https://harshalpgreenyourbills-tech.github.io/bhagyachakra-bot/custom_video_form.html)
 */

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Bhagya Chakra Telegram Worker OK", { status: 200 });
    }
    try {
      const update = await request.json();
      const msg = update.message;
      if (!msg) return new Response("OK", { status: 200 });

      const chatId = String(msg.chat.id);
      if (env.TELEGRAM_CHAT_ID && chatId !== String(env.TELEGRAM_CHAT_ID)) {
        return new Response("Unauthorized chat", { status: 200 });
      }

      // 1) /newvideo -> open single-page Google Form-like WebApp
      if (msg.text && msg.text.trim().toLowerCase().startsWith("/newvideo")) {
        await tgSend(env.TELEGRAM_BOT_TOKEN, {
          chat_id: chatId,
          text: "खालील बटणावर क्लिक करून नवीन कस्टम व्हिडिओ फॉर्म उघडा:",
          reply_markup: {
            keyboard: [[{ text: "📝 नवीन व्हिडिओ फॉर्म उघडा", web_app: { url: env.FORM_URL } }]],
            resize_keyboard: true,
            one_time_keyboard: true,
          },
        });
        return new Response("OK", { status: 200 });
      }

      // 2) Form submission -> trigger GitHub Actions custom_video.yml
      if (msg.web_app_data && msg.web_app_data.data) {
        const data = JSON.parse(msg.web_app_data.data);
        const ghRes = await fetch(
          `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/custom_video.yml/dispatches`,
          {
            method: "POST",
            headers: {
              Authorization: `Bearer ${env.GITHUB_TOKEN}`,
              Accept: "application/vnd.github+json",
              "User-Agent": "bhagyachakra-telegram-worker",
            },
            body: JSON.stringify({
              ref: "main",
              inputs: {
                yt_links: (data.yt_links || []).join("\n"),
                instructions: data.instructions || "",
                publish_mode: data.publish_mode === "scheduled" ? "scheduled" : "unlisted",
                publish_time_ist: data.publish_time_ist || "",
              },
            }),
          }
        );
        const ok = ghRes.status === 204;
        await tgSend(env.TELEGRAM_BOT_TOKEN, {
          chat_id: chatId,
          text: ok
            ? `✅ कस्टम व्हिडिओ विनंती GitHub वर पाठवली! मोड: ${data.publish_mode === "scheduled" ? "Scheduled" : "Unlisted"}`
            : `❌ GitHub ट्रिगर एरर: HTTP ${ghRes.status}`,
        });
      }
      return new Response("OK", { status: 200 });
    } catch (err) {
      return new Response(`Error: ${err.message}`, { status: 200 });
    }
  },
};

async function tgSend(token, payload) {
  await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
