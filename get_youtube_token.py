"""
फक्त एकदाच तुमच्या लॅपटॉपवर चालवून नवीन YOUTUBE_REFRESH_TOKEN मिळवा
(यामध्ये अपलोडसोबत YouTube Studio Analytics वाचण्याचीही परवानगी आहे).
"""
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def main():
    flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", SCOPES)
    creds = flow.run_local_server(port=0)
    print("\n=== खालील नवीन टोकन GitHub Secrets (YOUTUBE_REFRESH_TOKEN) मध्ये अपडेट करा ===")
    print("YOUTUBE_REFRESH_TOKEN:", creds.refresh_token)
    print("===============================================================================\n")


if __name__ == "__main__":
    main()
