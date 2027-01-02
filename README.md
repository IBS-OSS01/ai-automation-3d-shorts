# AI and Automation: daily 3D Shorts with Nexo the robot

Makes three real-3D YouTube Shorts a day for the AI and Automation channel and uploads it.
Same idea as Little Trunk Tales, but rendered in **Blender** (free) instead of 2D drawings.

| Step | Tool |
|---|---|
| Script | Google Gemini API (free key), Pollinations text as backup |
| Voice | Microsoft Edge voices (edge-tts), `en-US-AndrewNeural` |
| 3D scene | Blender 5 as a Python package (`bpy`), Cycles renderer on the CPU |
| Captions, music, mix | pycairo + FFmpeg, music is generated in code (no copyright issues) |
| Upload | YouTube Data API, not made for kids, marked as AI-generated |
| Schedule | A Short every 8 hours, public at 12 AM, 8 AM and 4 PM US Eastern. The workflow runs every hour and `tools/due_slot.py` makes the next slot that is due, so a skipped GitHub run is caught by the next one |

What is in each video: Nexo (a glossy 3D robot) flies in, waves, reads a hook, then explains 3 points
while 3D glass cards flip in above him, his LED mouth moves with the voice, and the camera slowly
pushes in. Ends with a 3D Subscribe button. Word-by-word captions sit at the bottom.

Files:
- `agent/scene3d.py`: the Blender scene (robot, neon studio, cards, camera) and per-frame animation
- `make_short.py`: voice, timeline, Blender render, captions and final MP4
- `agent/writer.py`: Gemini script writer (accuracy rules are in the prompt)
- `daily.py`: the daily run (write, render, upload, remember in history.json)
- `config.json`: formats, topics, voice, render quality, upload settings

Run locally (Python 3.13 + FFmpeg):

    pip install -r requirements.txt
    python make_short.py samples/ai_automations.json output/test.mp4

Render time: GitHub splits the Blender frames over 8 machines at once (see .github/workflows/daily.yml),
so a Short takes about 20 to 30 minutes from start to upload.

## Growth settings (growth.json)

- Titles, descriptions and tags come from `agent/growth.py`: keyword-first title, the 3 points as a list,
  a comment question, a subscribe link, the AI disclosure line and 3 hashtags.
- Each Short goes into a series playlist (by format, see `series` in growth.json). Playlists are created on first use.
- First comment: scheduled Shorts are private until they go public, so each run posts the first comment on
  earlier Shorts that are public by now. Pinning it is manual (YouTube's API can't pin).
- Comments and playlists need the `youtube.force-ssl` scope. Run `python get_youtube_token.py` again once and
  replace the `YT_REFRESH_TOKEN` secret. Until then uploads keep working and these two steps are skipped.
- Replies: every hour `agent/replies.py` answers new comments on YouTube, Instagram and Facebook as Nexo and names a
  related video when one fits. One reply per comment, 5 per run and 15 per day on each platform. Switch it off with
  `"replies": {"enabled": false}`. YouTube needs the scope above; Instagram and Facebook need `instagram_manage_comments`,
  `pages_read_user_content` and `pages_manage_engagement` on `FB_PAGE_TOKEN` (see `get_facebook_token.py`). To preview
  without posting, run the workflow "First comments and replies" with mode `dry` or `sample`.
- Turn either off with `"post_first_comment": false` or `"add_to_playlist": false`.

## Weekly 5 minute video
Every Sunday `.github/workflows/weekly.yml` makes a 16:9 video of about 5 minutes: Gemini writes
5 chapters, Nexo stands on the left and 3D chapter cards flip in on the right, the description gets
YouTube chapter timestamps, and it goes public at 11:00 AM New York time. Frames are split over 20
machines. Run it by hand from the Actions tab ("Weekly 5 minute 3D video").

## Every video looks different
`agent/looks.py` picks a new look for each video: one of 7 colour themes, 5 studio sets, 5 robot
outfits, 4 floor patterns, 5 camera moves, 4 particle shapes and 5 music chord sets, avoiding the
themes and sets used most recently. Topics used in the last 20 videos are skipped.

## Gets better every day (agent/learn.py, agent/trends.py)

- After each upload, `learn.py` pulls views, likes and comments for every past Short (plus average % viewed
  when the token has `yt-analytics.readonly`), scores them once they are about a day old, and writes `insights.json`.
- The next script uses it: formats that score better are picked more (30% of picks still explore), hooks from the
  best Shorts are shown to Gemini as style examples, hooks from the worst as styles to avoid, and about 1 in 5
  Shorts takes a new angle on a topic that did well.
- `trends.py` reads today's AI headlines (Google News RSS and Hacker News, no keys). About 1 in 4 Shorts is an
  "AI news, explained" Short built only from what a headline says; other Shorts may use them for a timely angle.
- `tutorial.yml` makes a step-by-step tutorial every Monday, Wednesday and Friday (public 11 AM ET): one subject, 6 steps, each prompt shown on screen as a "copy this prompt" panel with a pause, and every prompt in the description. Topics are in `agent/tutorial_writer.py`; `samples/tutorial_emails.json` is a ready-made one.
- `longform.yml` (`longform.py`, `agent/scenes2d.py`) makes the 10-15 minute videos on Mondays, Wednesdays and Fridays once `writer.write_long_package` exists: screen demos (labelled "Example screen"), workflow diagrams, comparison tables and callouts drawn in 2D, Nexo only in short 3D cutaways (only those frames go through Blender), chapters, a custom thumbnail, and a trailer Short queued for the next Short slot.
- `keeper.yml` starts each Short when it is due and renews itself every ~5.5 hours, because GitHub cron alone skipped most runs. To stop all automatic posting, cancel the running "Schedule keeper" run and disable both workflows.
- Stories: each vertical video is also shared to the Facebook Page's and Instagram account's Story when its Reel goes out (`"stories"` in `growth.json`; `repost_instagram.py --story-test` uploads without publishing). Meta's API can't add a link sticker or a caption to them.
- `daily_status.yml` (`tools/daily_status.py`) sends one Telegram message at about 9:30 PM IST: whether today's Short is live on YouTube, Facebook and Instagram (and the long video on YouTube), and what to do if not. The keeper starts it.
- A daily "What's working" summary goes to Telegram with the 8 AM slot. Tune it in `config.json` under `learning`.

## Shorts rules (Sandeep, 22 Dec 2026)
Every Short script is beat by beat (`beats`: say / visual / text / sfx, 2 to 4 s each, 7 to 11 beats, 80 to 105
words) with a 12-word pattern-interrupt hook and ONE copy-paste `asset` (prompt, workflow steps or before/after).
`writer._beats()` rejects weak hooks, wrong lengths and missing assets, fixes repeated visuals, and adds the ending:
"Prompt's in the description. Comment PROMPT for more." (about 3 seconds) The asset goes in the
description at publish time and in the first comment (`.github/workflows/comments.yml` posts it hourly once the
Short is public; pin it by hand). Affiliate lines appear only for tools listed in `growth.json` `affiliate_links`.

## Long videos, 10 to 15 minutes (Sandeep's rules L1-L6, `agent/long_writer.py`)
`writer.write_long_package(cfg, hist)` rotates pillars (A tutorial, B comparison, C business ROI workflow), picks a
niche + trending topic from today's headlines, writes an outline and then each chapter as beats (nexo / screen /
diagram / table / callout), checks length (1,850 to 2,700 words, about 10 to 14.5 min), the 16-word opening and visual changes, adds the
hand-off to an existing video or playlist, and writes a trailer Short. Affiliate mentions appear only for real links
in `growth.json`. `long_writer.description()` and `pinned_comment()` build the text; `samples/long_package_example.json`
is a full example (Gemini routines, about 10 minutes; already published, so never reused).

Topics Sandeep asks for go in `config.json` `long_queue` (id, pillar, topic): they are used first, in order, each
once (matched against history), before automatic topic research.

If Gemini fails, the writer tries once more after 4 minutes, then uses an unused package from `samples/long_bank/`
(fresh hand-off added, a topic or title already published is never reused). `python tools/bank_long.py` tops the bank
up to 2 spare packages while Gemini is up.

## Title page (`agent/opener.py`)
Every video opens with a 2.4 s page: channel name, the video's title and our own synthesised jingle, over moving 3D shots
from later in the same video. It is added in the finish stage, so scripts and renders don't change. Name, tagline, length
and on/off are in `config.json` `opener`; a script can set `"opener_topic"` for a shorter line than its title.

## Machine explainers (`agent/sorter3d.py`)
A script with `"scene": "sorter"` renders in a 3D warehouse with a working linear belt sorter instead of the studio. Each
beat picks a camera with `"shot"` (hero, cell, scan, track, divert, slide, back, nexo, panel); `visual` still picks the
2D overlay, and `"lead_in"` sets the seconds before the first word. The machine is our own generic design: never add a
maker's logo or footage. To post `samples/sorter_linear_belt.json`, run "Daily 3D AI Short" by hand with it as the script.

`"scene": "singulator"` (`agent/singulator3d.py`) is the parcel singulator: bulk infeed, camera bridge, a grid of small belts
that each run at their own speed, angled rollers and a single-file exit. Shots: pile, infeed, eyes, matrix, race, rollers,
line, nexo, panel. Script: `samples/singulator.json`. A new machine subclasses `SorterWorld` and sets `shots`, `nexo`,
`sim_time`, `run` and `view`.

`"scene": "hub"` (`agent/hub3d.py`) joins the machines into one parcel warehouse with two lines: trucks, telescopic conveyors,
singulator, DWS station, linear belt sorter, roll cages, trucks. It is made for long videos (`samples/long_parcel_warehouse.json`):
beats with `"visual": "machine"` show a machine full screen, with an optional big number (`"stat": {"big", "small"}`). Shots are
listed in `SHOTS`; `"at"` and `"rate"` on a beat move or slow the simulation. To make a copy for checking, run "Long video" by
hand with the script and `review` switched on: nothing is uploaded, and the video goes into a draft release.

`"scene": "wrapper"` (`agent/wrapper3d.py`, semi-automatic pallet wrapper), `"scene": "harvest"` (`agent/harvest3d.py`, combine
harvester at night) `"scene": "conveyor"` (`agent/conveyor3d.py`, merge, divert and a 20-zone buffer) and `"scene": "picker"`
(`agent/picker3d.py`, robot arm that picks items from a tote) work the same way.
`"scene": "palletiser"`, `"crane"`, `"unloader"` and `"cube"` (robot palletiser, storage crane, truck unloading robot, cube
storage) share `agent/machine3d.py`: soft lamps that follow the camera, merged meshes, a two-link arm, and "at"/"rate" per beat.
Scripts: `samples/robot_palletiser.json`, `storage_crane.json`, `truck_unloader.json`, `cube_storage.json`.
`"scene": "welder"` (`agent/welder3d.py`, spot welding robots and a cut-open weld) and `"scene": "filler"` (`agent/filler3d.py`,
bottle filler for fizzy drinks) use the same base. Scripts: `samples/robot_welder.json`, `bottle_filler.json`.

`"scene": "soccer"` (`agent/soccer3d.py`) is a small pitch where two robots show how a two-legged machine kicks without falling.
Script: `samples/robot_soccer_kick.json`.

`"scene": "fleet"` (`agent/fleet3d.py`) is a hall with 400 stations where robots practise one job and share every try with one
computer. Script: `samples/robot_fleet_learning.json`.

`"scene": "safestop"` (`agent/safestop3d.py`) is a living room with a humanoid robot that gets lifted, loses power or kneels to
switch off, and a robot arm that brakes. Script: `samples/robot_safe_stop.json`, our own take on a clip that went viral in
December 2026 (original animation, no footage from it).

`"scene": "vision"` (`agent/vision3d.py`) is a tablet inspection machine: hopper, camera ring, laser, upper vacuum belt, air jet and
a wall of AI example pictures. Shots are listed at the top of the file.

`"scene": "robots"` (`agent/robots3d.py`) is a robot warehouse: a four-way pallet shuttle rack with a lift, an AGV, AMRs that carry
shelves to people, a humanoid that moves totes, and a test floor with a box in the way. Shots are listed in `SHOTS`; `at` and `rate`
work as in the hub scene.

## The team (.claude/agents)
`ceo.md` leads the CTO, YouTube researcher, analyst, Instagram expert, and the marketing, content, sales, finance and
trust leads. For a review, open this repo
in Claude Code and run `claude --agent ceo`, or ask any Claude session here to "run a revenue review as the CEO". The
leads only report; they never post, publish or change files. This repo is public, so plans and revenue figures stay out
of it.

Every evening `tools/kpi_report.py` (last step of daily_status.yml) sends one measured number for each member to
Telegram. The report is never printed in the public log.
