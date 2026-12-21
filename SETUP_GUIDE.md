# Setup (about 15 minutes, you have done most of this before for Little Trunk Tales)

1. **Gemini key**: reuse the same free key from Little Trunk Tales. Add it as the repository
   secret `GEMINI_API_KEY`.
2. **YouTube access for the NEW channel**: run `python get_youtube_token.py` on your computer with the
   same `client_secret.json`. When Google asks which account or channel, pick **AI and Automation**
   (not Little Trunk Tales). Add the three printed values as secrets `YT_CLIENT_ID`,
   `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
3. Optional: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` for alerts (same bot works).
4. Each Short uploads as private and YouTube makes it public at 12 AM, 8 AM or 4 PM
   New York time (`publish_times` in config.json). To keep them private instead, add a repository variable
   `YT_PRIVACY` = `private`.
5. Test: Actions tab, "Daily 3D AI Short", Run workflow, untick Upload, and download the video
   from the run's artifacts.

GitHub Actions minutes: this repository is public, so render minutes are free and unlimited on a 4 core runner. Never put keys or tokens in the code, only in GitHub Secrets.

## Facebook Reels (optional)

Every Short can also go to the Facebook Page as a Reel, scheduled for the same time it goes public on YouTube. If the two secrets below are missing, this step is skipped.

**1. Rename the old Page** (only someone with Facebook access to the Page, not just Business Suite task access, can do this)
facebook.com > profile photo > See all profiles > pick the Page > profile photo again > Settings and privacy > Settings > Page setup > Name > Edit > Review change > password > Request change. Meta reviews it (usually minutes to a few days). Avoid all caps, symbols, slogans, and the words "official", "Facebook" or "Meta".

**2. Make a Meta app** at https://developers.facebook.com/apps > Create app > use case "Manage everything on your Page" (type Business), and connect it to your business portfolio. You are its admin, so it can post to your own Page without App Review. Note the App ID and App Secret (App settings > Basic).

**3. Get the Page token**: open https://developers.facebook.com/tools/explorer/, pick the app, User Token, add `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, Generate Access Token, allow the Page. Then run:

    python get_facebook_token.py --app-id APP_ID --app-secret APP_SECRET --user-token PASTED_TOKEN

**4. Add GitHub Secrets** `FB_PAGE_ID` and `FB_PAGE_TOKEN` with the printed values. The next daily run posts the Reel and the Telegram alert shows its link.

**Instagram Reels:** link an Instagram professional (Business or Creator) account to the Page (Page settings > Linked accounts), and tick `instagram_basic` and `instagram_content_publish` too when generating the token in step 3. The same `FB_PAGE_TOKEN` secret is used. Instagram has no API scheduling, so Instagram Reels go live as soon as the run finishes (about 3 h before the YouTube time).

Limits: Reels must be 3 to 90 s and 9:16 (our Shorts are), max 30 API posts per Page per day. The weekly 16:9 video is not posted to Facebook.
