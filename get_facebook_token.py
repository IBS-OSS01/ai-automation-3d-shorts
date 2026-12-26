"""Make the Facebook Page token that lets the daily workflow post Reels. Run once on your own computer.

1. Graph API Explorer (https://developers.facebook.com/tools/explorer/): pick your Meta app, choose
   "Get User Access Token", tick pages_show_list, pages_read_engagement, pages_manage_posts,
   instagram_basic, instagram_content_publish (for Instagram Reels), and, so Nexo can answer comments:
   instagram_manage_comments, pages_read_user_content, pages_manage_engagement,
   click Generate Access Token, allow your Page, and copy the token.
2. python get_facebook_token.py --app-id APP_ID --app-secret APP_SECRET --user-token PASTED_TOKEN
3. Put the two printed values into GitHub Secrets: FB_PAGE_ID and FB_PAGE_TOKEN.

Most robust option (not tied to your personal login, survives log-outs and password changes):
    Business settings > Users > System users > Add (Admin) > Assign assets: the Page (full control)
    and the Instagram account; Business settings > Accounts > Apps: add your app; then on the system
    user click Generate token, pick the app, expiry Never, tick the 8 permissions above, and run:
    python get_facebook_token.py --system-token PASTED_SYSTEM_USER_TOKEN

Optional test (posts a real public Reel to the Page):
    python get_facebook_token.py --test-video output/nexo_short.mp4   (with FB_PAGE_ID / FB_PAGE_TOKEN set)
"""
import argparse
import os
import sys

import requests

GRAPH = "https://graph.facebook.com/v25.0"
NEEDED = {"pages_show_list", "pages_read_engagement", "pages_manage_posts", "instagram_basic", "instagram_content_publish"}
FOR_REPLIES = {"instagram_manage_comments", "pages_read_user_content", "pages_manage_engagement"}


def get(url, **params):
    r = requests.get(url, params=params, timeout=60)
    if not r.ok:
        sys.exit(f"Facebook said: {r.text[:400]}")
    return r.json()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app-id")
    ap.add_argument("--app-secret")
    ap.add_argument("--user-token")
    ap.add_argument("--system-token", help="a never-expiring system user token from Business settings")
    ap.add_argument("--page-id", default="881514618551362", help="which Page to print the token for")
    ap.add_argument("--test-video")
    a = ap.parse_args()

    if a.test_video:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from agent.facebook import post_reel, reel_url
        vid, state = post_reel(a.test_video, "Test Reel", "Test post from the AI and Automation pipeline #AI")
        print(reel_url(vid) if vid else state)
        return

    if a.system_token:
        long_user = a.system_token.strip()
    elif a.app_id and a.app_secret and a.user_token:
        long_user = get(f"{GRAPH}/oauth/access_token", grant_type="fb_exchange_token", client_id=a.app_id,
                        client_secret=a.app_secret, fb_exchange_token=a.user_token)["access_token"]
    else:
        ap.error("give --system-token, or --app-id, --app-secret and --user-token (see the top of this file)")
    granted = {p["permission"] for p in get(f"{GRAPH}/me/permissions", access_token=long_user)["data"]
               if p.get("status") == "granted"}
    if NEEDED - granted:
        print("Warning, these permissions were not granted:", ", ".join(sorted(NEEDED - granted)))
    if FOR_REPLIES - granted:
        print("Posting will work, but not answering comments. Not granted:", ", ".join(sorted(FOR_REPLIES - granted)))
    pages = get(f"{GRAPH}/me/accounts", access_token=long_user, fields="id,name,access_token,tasks")["data"]
    if not pages:
        sys.exit("No Pages found. In the Explorer, make sure you allowed the Page when generating the token.")
    for p in pages:
        print(f"  found Page: {p['name']}  (id {p['id']})")
    page = next((p for p in pages if p["id"] == a.page_id), pages[0] if len(pages) == 1 else None)
    if not page:
        sys.exit(f"Page {a.page_id} is not in the list above. Re-run with --page-id <id>.")
    if "CREATE_CONTENT" not in page.get("tasks", []):
        print("Warning: your account can't create content on this Page; posting will fail.")
    exp = get(f"{GRAPH}/debug_token", input_token=page["access_token"],
              access_token=f"{a.app_id}|{a.app_secret}" if a.app_id and a.app_secret else long_user
              )["data"].get("expires_at", 0)
    print("\nAdd these as GitHub Secrets (Settings > Secrets and variables > Actions):\n")
    print(f"FB_PAGE_ID     = {page['id']}")
    print(f"FB_PAGE_TOKEN  = {page['access_token']}")
    print("\nToken expiry:", "never" if not exp else exp)


if __name__ == "__main__":
    main()
