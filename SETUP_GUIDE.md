# Setup (about 15 minutes, you have done most of this before for Little Trunk Tales)

1. **Gemini key**: reuse the same free key from Little Trunk Tales. Add it as the repository
   secret `GEMINI_API_KEY`.
2. **YouTube access for the NEW channel**: run `python get_youtube_token.py` on your computer with the
   same `client_secret.json`. When Google asks which account or channel, pick **AI and Automation**
   (not Little Trunk Tales). Add the three printed values as secrets `YT_CLIENT_ID`,
   `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
3. Optional: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` for alerts (same bot works).
4. Each Short uploads as private and YouTube makes it public at 8 AM, 1 PM or 5 PM
   New York time (`publish_times` in config.json). To keep them private instead, add a repository variable
   `YT_PRIVACY` = `private`.
5. Test: Actions tab, "Daily 3D AI Short", Run workflow, untick Upload, and download the video
   from the run's artifacts.

GitHub Actions minutes: this repository is public, so render minutes are free and unlimited on a 4 core runner. Never put keys or tokens in the code, only in GitHub Secrets.
