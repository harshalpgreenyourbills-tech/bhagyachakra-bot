/**
 * Bhagya Chakra V10.3 — Free Cloudflare Worker for Telegram Bot
 * Handles:
 *  1) "/newvideo" command -> opens GitHub Pages single-page form
 *  2) WebApp form submission (web_app_data) -> triggers custom_video.yml
 *  3) Inline Button clicks (callback_query): cmt_ok / cmt_no / cmt_ed / cmt_proceed
 *
 * Environment Variables (already configured in Cloudflare Worker Settings):
 *  - TELEGRAM_BOT_TOKEN
 *  - TELEGRAM_CHAT_ID
 *  - GITHUB_TOKEN (Fine-grained PAT with Actions: write on bhagyachakra-bot)
 *  - GITHUB_REPO (harshalpgreenyourbills-tech/bhagyachakra-bot)
 *  - FORM_URL (https://harshalpgreenyourbills-tech.github.io/bhagyachakra-bot/custom_video_form.html)
 */

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Bhagya Chakra Telegram Worker V10.3 OK", { status: 200 });
    }
    try {
      const update = await request.json();

      // 0) Handle Inline Keyboard Button clicks (callback_query)
      if (update.callback_query) {
        const cq = update.callback_query;
        const cqId = cq.id;
        const data = String(cq.data || "");
        const msg = cq.message || {};
        const chatId = String(msg.chat?.id || cq.from?.id || "");

        const allowedIds = String(env.TELEGRAM_CHAT_ID || "").split(",").map((s) => s.trim()).filter(Boolean);
        const fromId = String(cq.from?.id || "");
        if (allowedIds.length > 0 && !allowedIds.includes(chatId) && !allowedIds.includes(fromId)) {
          await tgAnswerCallback(env.TELEGRAM_BOT_TOKEN, cqId, `Unauthorized (chat:${chatId} from:${fromId})`, true);
          return new Response("Unauthorized", { status: 200 });
        }


        if (data === "cmt_proceed") {
          const ghRes = await fetch(
            `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/comments_auto_reply.yml/dispatches`,
            {
              method: "POST",
              headers: {
                Authorization: `Bearer ${env.GITHUB_TOKEN}`,
                Accept: "application/vnd.github+json",
                "User-Agent": "bhagyachakra-telegram-worker",
              },
              body: JSON.stringify({
                ref: "main",
                inputs: { mode: "send", dry_run: "false" },
              }),
            }
          );
          const ok = ghRes.status === 204;
          await tgAnswerCallback(
            env.TELEGRAM_BOT_TOKEN,
            cqId,
            ok ? "✅ मंजूर कमेंट्ससाठी रिप्लाय वर्कफ्लो सुरू झाला!" : `❌ GitHub एरर: HTTP ${ghRes.status}`,
            true
          );
          await tgSend(env.TELEGRAM_BOT_TOKEN, {
            chat_id: chatId,
            text: ok
              ? "🚀 मंजूर कमेंट्सचे रिप्लाय पाठवणे GitHub Actions वर सुरू झाले आहे (स्मार्ट IST वेळेनुसार)."
              : `❌ कमेंट रिप्लाय वर्कफ्लो सुरू झाला नाही: HTTP ${ghRes.status}`,
          });
          return new Response("OK", { status: 200 });
        }

        if (data.startsWith("cmt_ok:")) {
          const idx = data.split(":")[1];
          await tgAnswerCallback(env.TELEGRAM_BOT_TOKEN, cqId, `✅ #${Number(idx) + 1} मंजूर (Approve) केली!`, false);
          return new Response("OK", { status: 200 });
        }

        if (data.startsWith("cmt_no:")) {
          const idx = data.split(":")[1];
          await tgAnswerCallback(env.TELEGRAM_BOT_TOKEN, cqId, `❌ #${Number(idx) + 1} वगळली (Reject)!`, false);
          return new Response("OK", { status: 200 });
        }

        if (data.startsWith("cmt_ed:")) {
          const idx = data.split(":")[1];
          await tgAnswerCallback(env.TELEGRAM_BOT_TOKEN, cqId, `✏️ #${Number(idx) + 1} बदलासाठी खाली रिप्लाय पाठवा.`, false);
          await tgSend(env.TELEGRAM_BOT_TOKEN, {
            chat_id: chatId,
            text: `✏️ कमेंट #${Number(idx) + 1} साठी तुमचा नवीन मराठी रिप्लाय खाली फॉरमॅटमध्ये पाठवा:
/reply ${Number(idx) + 1} तुमचा मजकूर`,
          });
          return new Response("OK", { status: 200 });
        }

        await tgAnswerCallback(env.TELEGRAM_BOT_TOKEN, cqId, "बटण नोंदवले!", false);
        return new Response("OK", { status: 200 });
      }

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

async function tgAnswerCallback(token, callbackQueryId, text, showAlert = false) {
  await fetch(`https://api.telegram.org/bot${token}/answerCallbackQuery`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      callback_query_id: callbackQueryId,
      text,
      show_alert: showAlert,
    }),
  });
}
