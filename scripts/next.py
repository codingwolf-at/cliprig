"""What's next for the clip page: prints the next jobs, most urgent first.

Reads media/edits/*/status.md and captions.md, scoreboard.csv, campaigns.md, the Platforms line in CLAUDE.md
and the Slots line in playbook.md. Times are the page's local time (this machine's clock).

A clip's posting state lives in its status.md, one line per platform:
  - YouTube: scheduled 2026-12-01 19:00 https://youtube.com/shorts/...
  - Instagram: live 2026-12-01 19:00 https://instagram.com/reel/...
  - X: skipped no campaign for X

usage: python next.py [--dir .]
       python next.py --self-test
"""
import argparse, csv, re, sys, tempfile
import datetime as dt
from pathlib import Path

FMT = "%Y-%m-%d %H:%M"
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DEFAULT = (set(range(7)), [dt.time(19, 0)], 3)  # daily 19:00, 3 clips in reserve
URGENT = dt.timedelta(hours=24)  # an empty slot this close comes first
READS = (12, 24, 72)
READ_UNTIL = dt.timedelta(days=8)  # stop asking for a missed 72h read after this
CAMPAIGNS_STALE = 2  # days, as in the playbook
STATUS = re.compile(r"^- ([\w ]+?):\s*(.*)$")
STATE = re.compile(r"(scheduled|live|skipped)\b\s*(\d{4}-\d\d-\d\d \d\d:\d\d)?\s*(\S+)?")


def text(p):
    return p.read_text(encoding="utf-8") if p.exists() else ""


def rows(p):
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def show(when):
    t = dt.datetime.strptime(when, FMT)
    return f"{t:%a} {t.day} {t:%b %H:%M}"  # no %-d: Windows strftime lacks it


def platforms(root):
    """First word of each item on CLAUDE.md's Platforms line: 'YouTube Shorts, Instagram Reels' -> YouTube, Instagram."""
    m = re.search(r"Platforms:\s*([^.\n]+)", text(root / "CLAUDE.md"))
    return [p.split()[0] for p in re.split(r",|\band\b", m[1]) if p.strip() and "[" not in p] if m else []


def cadence(root):
    """(weekdays, times, reserve) from playbook.md's 'Slots: daily 12:00 19:00. Reserve: 4.' line, or None."""
    line = next((l for l in text(root / "playbook.md").splitlines() if "Slots:" in l), "")
    times = [dt.time(int(h), int(m)) for h, m in re.findall(r"\b(\d{1,2}):(\d\d)\b", line)]
    if not times:
        return None
    words = re.findall(r"[a-z]+", line.lower())
    days = {DAYS.index(w[:3]) for w in words if w[:3] in DAYS} or set(range(7))  # 'daily' or no days: every day
    r = re.search(r"Reserve:\s*(\d+)", line)
    return days, sorted(times), int(r[1]) if r else DEFAULT[2]


def clips(root, plats):
    edits = root / "media/edits"
    for d in sorted(p for p in edits.iterdir() if p.is_dir()) if edits.exists() else []:
        if not (d / f"{d.name}.mp4").exists():
            continue
        st = {m[1].strip().lower(): m[2].strip() for m in map(STATUS.match, text(d / "status.md").splitlines()) if m}
        caps, cur = {}, None
        for line in text(d / "captions.md").splitlines():
            if line.startswith("## "):
                cur = line[3:].strip().lower()
                caps[cur] = ""
            elif cur and line.strip():
                caps[cur] += line
        todo = [p for p in plats if not st.get(p.lower())]
        posts = {p: STATE.match(st.get(p.lower(), "")) for p in plats}
        ready = any(caps.values()) and all(caps.get(p.lower()) for p in todo if p.lower() in caps)
        yield {"name": d.name, "todo": todo, "ready": ready,
               "posts": {p: (m[1], m[2], m[3]) for p, m in posts.items() if m}}


def slots(now, days, times, taken):
    day = now.date()
    while True:
        for t in times:
            when = dt.datetime.combine(day, t)
            if day.weekday() in days and when > now and when.strftime(FMT) not in taken:
                yield when
        day += dt.timedelta(days=1)


def due_reads(posts, now):
    for r in posts:
        try:
            t = dt.datetime.strptime(f"{r['date']} {r['time']}", FMT)
        except (KeyError, TypeError, ValueError):
            continue
        due = [h for h in READS if now - t >= dt.timedelta(hours=h)]
        if due and now - t <= READ_UNTIL and not (r.get(f"views_{due[-1]}h") or "").strip():
            yield f"{r.get('platform')} {r.get('post_id') or r['date'] + ' ' + r['time']}: fill the {due[-1]}h read (learning-loop)"


def plan(root, now):
    """Return [(priority, text)], lowest priority number first."""
    plats = platforms(root)
    if not plats:
        return [(0, "CLAUDE.md has no Platforms line: add one, for example 'Platforms: YouTube Shorts, Instagram Reels.'")]
    acts, cad = [], cadence(root)
    if not cad:
        acts.append((5, "playbook.md has no Slots line: add '- Slots: daily 12:00 19:00. Reserve: 4.' under Posting mix (using daily 19:00, reserve 3 until then)"))
        cad = DEFAULT
    days, times, reserve = cad
    stamp = now.strftime(FMT)
    cs = list(clips(root, plats))
    future = {(c["name"], w) for c in cs for s, w, _ in c["posts"].values() if s == "scheduled" and w and w > stamp}
    open_slots = slots(now, days, times, {w for _, w in future})
    ready = [c for c in cs if c["todo"] and c["ready"]]
    wip = [c for c in cs if c["todo"] and not c["ready"]]

    for c in ready:
        same = sorted(w for n, w in future if n == c["name"])
        when = same[0] if same else next(open_slots).strftime(FMT)
        acts.append((2, f"{c['name']}: post on {' + '.join(c['todo'])}, slot {show(when)}"))

    gap = next(open_slots)
    if gap - now < URGENT:
        fix = f"finish {wip[0]['name']}" if wip else "cut a clip (playbook: Make)"
        acts.append((1, f"{show(gap.strftime(FMT))} has nothing ready: {fix}"))

    for c in cs:
        for p, (s, w, url) in c["posts"].items():
            if s == "scheduled" and w and w <= stamp:
                acts.append((3, f"{c['name']} {p}: check it went live, mark it live with the link, log it (learning-loop)"))
            elif s == "live" and not url:
                acts.append((3, f"{c['name']} {p}: add the post link to status.md"))
    acts += [(2, t) for t in due_reads(rows(root / "scoreboard.csv"), now)]

    checked = re.findall(r"\|\s*(\d{4}-\d\d-\d\d)\s*\|\s*$", text(root / "campaigns.md"), re.M)
    if not checked:
        acts.append((4, "campaigns.md has no checked campaigns: campaign-finder"))
    elif (now.date() - dt.date.fromisoformat(max(checked))).days > CAMPAIGNS_STALE:
        acts.append((4, f"campaigns.md last checked {max(checked)}: campaign-finder"))

    queued = len({c["name"] for c in ready} | {n for n, _ in future})
    if queued < reserve:
        head = f"reserve {queued}/{reserve}"
        acts += [(4, f"{head}: finish {c['name']} (write captions.md, then rule-check)") for c in wip]
        if reserve - queued - len(wip) > 0:
            acts.append((4, f"{head}: cut {reserve - queued - len(wip)} more clip(s) (playbook: Make)"))
    return sorted(acts, key=lambda a: a[0])


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "CLAUDE.md").write_text("- Niche: talk. Platforms: YouTube Shorts, Instagram Reels. Time zone: IST.\n")
        assert platforms(root) == ["YouTube", "Instagram"], platforms(root)
        now = dt.datetime(2026, 11, 29, 20, 0)  # Sunday
        got = [t for _, t in plan(root, now)]
        assert got[0] == "Mon 30 Nov 19:00 has nothing ready: cut a clip (playbook: Make)", got  # default: daily 19:00
        assert "reserve 0/3: cut 3 more clip(s) (playbook: Make)" in got and "no Slots line" in got[-1], got
        (root / "playbook.md").write_text("- Slots: Tue Thu Sat 18:00. Reserve: 3.\n")
        assert cadence(root) == ({1, 3, 5}, [dt.time(18)], 3), cadence(root)

        def clip(name, caption, status):
            d = root / "media/edits" / name
            d.mkdir(parents=True)
            (d / f"{name}.mp4").touch()
            (d / "captions.md").write_text(f"# Post captions\n\nCredit: x\n\n## Instagram\n{caption}\n## YouTube\n{caption}\n")
            (d / "status.md").write_text("# Status\n\n" + status)

        clip("a_clip1", "Hook. Clip from Show with Host. #ad", "- Instagram: scheduled 2026-12-01 18:00\n- YouTube:\n")
        clip("a_clip2", "", "- Instagram:\n- YouTube:\n")
        clip("b_clip1", "x", "- Instagram: scheduled 2026-11-28 18:00\n- YouTube: live 2026-11-28 18:00 https://y/1\n")
        (root / "scoreboard.csv").write_text("post_id,date,time,platform,views_12h,views_24h,views_72h\n"
                                             "https://y/1,2026-11-28,18:00,youtube,50,,\n"
                                             "https://y/0,2026-11-01,18:00,youtube,,,\n")
        (root / "campaigns.md").write_text("| a | yt | $1 | $5k | ok | l | 2026-11-25 |\n")
        got = [t for _, t in plan(root, now)]
        assert got[0] == "a_clip1: post on YouTube, slot Tue 1 Dec 18:00", got  # joins its Instagram slot
        assert "youtube https://y/1: fill the 24h read (learning-loop)" in got, got
        assert not any("y/0" in t for t in got), got  # too old to chase
        assert not any("nothing ready" in t for t in got), got  # Tue is taken, Thu is 94 h away
        assert "b_clip1 Instagram: check it went live, mark it live with the link, log it (learning-loop)" in got, got
        assert "campaigns.md last checked 2026-11-25: campaign-finder" in got, got
        assert got[-2:] == ["reserve 1/3: finish a_clip2 (write captions.md, then rule-check)",
                            "reserve 1/3: cut 1 more clip(s) (playbook: Make)"], got
        (root / "media/edits/a_clip1/status.md").write_text("- Instagram: live 2026-12-01 18:00 https://i/1\n- YouTube: skipped\n")
        got = [t for _, t in plan(root, dt.datetime(2026, 12, 2, 20, 0))]  # Wednesday: Thu 18:00 is 22 h away
        assert got[0] == "Thu 3 Dec 18:00 has nothing ready: finish a_clip2", got
    print("self-test ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    root = Path(ap.parse_args().dir)
    if not (root / "CLAUDE.md").exists():
        sys.exit(f"no CLAUDE.md in {root.resolve()}: run this in the page folder")
    acts = plan(root, dt.datetime.now())
    print("\n".join(f"{i}. {t}" for i, (_, t) in enumerate(acts, 1)) or "Nothing to do.")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
