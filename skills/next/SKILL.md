---
name: next
description: Work out and do the clip page's next job (post or schedule a ready clip, fill a due 12/24/72h read, check a scheduled post went live, refresh campaigns, cut more clips) by running next.py and taking its top item. Use when the user says /next, "what's next", "what should I do now", or asks what to cut, post or check.
---

# Next

The page keeps a reserve of ready or scheduled clips (the `Slots:` line in `playbook.md`, for example `- Slots: daily 12:00 19:00. Reserve: 4.`), so every slot has a clip and the page grows at a steady pace.

1. First, as in `playbook`: handle anything new in `takedowns.md`, and in the kickoff week (under 7 days in `log.md`) do the playbook's kickoff day instead.
2. From the page folder run `.venv/bin/python "${CLAUDE_PLUGIN_ROOT}/scripts/next.py"`. Show the user the list as printed.
3. Take **item 1 only**. Do it, then run `next.py` again and show the new top item. Don't start item 2 until the user says so.

| Item | Do |
|---|---|
| `<clip>: post on …, slot …` | Use the `post` skill. |
| `… has nothing ready: finish <clip>` / `finish <clip> (write captions.md, then rule-check)` | Write that clip's `captions.md` (playbook section 6, with the credit line), then `rule-check`. |
| `… has nothing ready: cut a clip` / `cut N more clip(s)` | The playbook's Make step: `source-check`, `moment-finder`, `hook-writer`, `clip-cutter`, `rule-check`. |
| `check it went live` / `add the post link` | Use the `post` skill, section "After the slots". |
| `fill the 12h/24h/72h read` | `learning-loop`, Reads. Ask the user for the numbers; never guess them. |
| `campaigns.md …: campaign-finder` | `campaign-finder`. |
| `no Platforms line` / `no Slots line` | Ask the user, then add the line to `CLAUDE.md` or `playbook.md` section 3. |

A clip that will never be posted somewhere: set that platform's line in its `status.md` to `skipped <why>` so it stops coming back.
