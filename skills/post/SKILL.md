---
name: post
description: Post or schedule the page's ready clips after one yes for the batch. On a page that opted in to browser posting, Claude fills in and schedules YouTube Shorts and Instagram Reels in the user's own browser profile and the user only picks the files; otherwise it hands over an approval table. Records every post in status.md and the learning loop, and checks scheduled posts went live. Use when the user says /post, when next.py says "post on …" or "check it went live", or when asked to post, upload or schedule clips.
---

# Post

Posting is public: nothing is posted or scheduled without the human's yes in chat for that batch.

## 0. Which mode

- **Browser posting** when the page's `CLAUDE.md` has a `Browser posting:` line, for example:
  `- Browser posting: Brave profile "My Page". YouTube: My Page (UCxxxxxxxx). Instagram: @mypage.`
  Claude drives that browser profile through Claude in Chrome (load the `chrome-browser` skill first) for YouTube and Instagram. Other platforms stay hand-over.
- **Hand-over** otherwise: the human posts. To opt in, ask the human for the browser profile, the YouTube channel name and id, and the Instagram handle, write the line, and change the page's "Never upload anything" line to: "Nothing is posted or scheduled without the human's yes for the batch. `post` may fill and schedule YouTube and Instagram in the browser profile on the `Browser posting:` line; the human picks the files."
- Always hand-over: a platform with fewer than 10 posts in `scoreboard.csv` (playbook section 8: the first posts go from the phone app).

## 1. Get the yes

Run `.venv/bin/python "${CLAUDE_PLUGIN_ROOT}/scripts/next.py"`: it lists each ready clip with its platforms and slot. Each clip needs a `rule-check` PASS from this session; run it now if not.

Campaign clips aren't scheduled: the campaign counts a post only if its link is submitted within 30 minutes of going live. Post them now, while the human is here, then submit the link (section 5). Everything else takes the slot `next.py` gave.

Ask once for the whole batch, as a table: clip, platform, slot (or "now, campaign"), caption (from `captions.md`), credit, ad disclosure (`#ad` in the caption or the platform's paid-promotion label). The yes covers exactly that table.

In hand-over mode, send the table with each file path and stop: the human posts and pastes back each link, then go to section 5.

## 2. Check the account

Browser names change between sessions, so pick the browser by what it's signed in to: `list_connected_browsers`, then open the page and read the handle or channel name. **Before every upload and again before each Schedule or Publish click, the page must show the account on the `Browser posting:` line. If it doesn't, stop.**

Never type passwords or codes, sign in, accept terms or change account settings. If a page wants any of that, ask the human to do it in their browser window.

## 3. Stage the files

The extension can't upload big videos, so the human picks them from one folder. Hard-link the batch into `outbox/` in the page folder (no extra disk space; git-ignored):

```bash
mkdir -p outbox && ln -f media/edits/<clip>/<clip>.mp4 outbox/<clip>.mp4
```

On Windows copy instead. One folder per platform only if the batches differ: `outbox/youtube/`, `outbox/instagram/`. Copy the folder's full path to the clipboard (macOS `printf '%s' "<path>" | pbcopy`, Windows `clip`) and tell the human: click **Select files**, then on macOS press **⌘⇧G**, **⌘V**, **Return**, **⌘A**, **Open** (Windows: paste the path into the file name box, Enter, Ctrl+A, Open).

## 4. Upload

**YouTube Shorts**

1. Open `https://studio.youtube.com/channel/<channel id>/videos/upload?d=ud`. The human selects every YouTube file in `outbox/` at once.
2. For each draft, copy exactly from the clip's `captions.md` YouTube section: title (its first line), description (the rest), tags if it lists any (under "Show more", comma-separated). Audience: not made for kids. Paid promotion: on for a campaign clip whose disclosure is the platform label. "Altered or synthetic content": No for a straight clip of real footage; ask the human if anything in it is generated.
3. Visibility: a campaign clip is **Public** now. Otherwise **Schedule**: type the date into the picker's text field (for example `Dec 8, 2026`, Return), pick the time from the dropdown list (typing doesn't stick), and set the page's time zone. Check the channel, then click. Copy the video link from the confirmation.

**Instagram Reels** (Meta Business Suite)

Don't use "Bulk upload reels": it has dropped reels silently. Use **Create reel**, one at a time:

1. Content → Scheduled (`https://business.facebook.com/latest/posts/scheduled_posts`), check the account, then **Create reel**. Check "Share to" shows the handle.
2. Type the caption from `captions.md` (Instagram section), then have the human click **Add video** and pick the clip from `outbox/`.
3. If the table's disclosure is the paid-partnership label and the page has no such toggle, stop and ask.
4. Wait for "Your reel is safe to publish", Next, Next. The default is **Share now**: keep it for a campaign clip, otherwise switch to **Schedule**, pick the date, and set hours and minutes by clicking each and typing; confirm with the page's `[role=spinbutton]` values. Business Suite only schedules 20 minutes to 25 days ahead.
5. Click Share or Schedule. Reload Scheduled (or the profile): the reel must be there before you record it.

If a page doesn't match these steps (labels move), read it and adapt. Stop and ask after two or three failed tries.

## 5. Record and tidy

- In each clip's `status.md`, set the platform's line: `- YouTube: scheduled YYYY-MM-DD HH:MM <link>` (Instagram has no link until it's live), or `live YYYY-MM-DD HH:MM <link>` for a post that's up.
- For each post that is live now: `learning-loop` "When a post goes out". For a campaign clip, submit the link on the campaign's page within 30 minutes of going live (part of the approved batch; the submit form is the only thing filled there), and log it in `payouts.csv` as `submitted`.
- `rm -r outbox` (hard links: the originals stay in `media/edits/`). Close the tabs you opened. Run `next.py` again.

## After the slots

`next.py` lists "check it went live" for each past slot:

1. Open the link, or the profile for Instagram. If it's up, set the line to `live` with the link and run `learning-loop` "When a post goes out".
2. If it didn't go up, tell the human. Don't re-post without a new yes.
