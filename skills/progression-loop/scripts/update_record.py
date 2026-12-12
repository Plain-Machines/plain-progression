#!/usr/bin/env python3
"""Read and write a Progression Loop course file (course.json).

Standard library only. Every command reads the course file, changes it and
writes it back in one step. Nothing is sent anywhere: the only file written
is the learner's own course.json.

Usage (run from the learner's working folder):

    update_record.py init --topic "Storytelling" --goal "..." --level beginner \
        --curriculum curriculum.json
    update_record.py start            start (or resume) the next planned day
    update_record.py lap --block recall   record the end of a block, print the clock
    update_record.py recall --asked 3 --recalled 2 --partly 1 --not-yet "1:log vs story"
    update_record.py revisit add --idea "log vs story" --day 1
    update_record.py revisit review --idea "log vs story" --result recalled
    update_record.py close --data -   close the session (JSON on stdin)
    update_record.py status           day, sessions done, ideas to revisit

Run any command with -h for its options.
"""

import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import tempfile

REVIEW_GAPS = (1, 3, 7)            # days until an idea comes back, inside the course
FINAL_REVIEW_GAPS = (1, 3, 7, 30)  # days after the final review
STATUSES = ("planned", "in_progress", "done", "skipped")
RESULTS = ("not_yet", "recalled", "unasked")
# Block budgets in minutes for a 15-minute session; scaled to minutes_per_day.
BLOCKS = (("open", 1), ("recall", 3), ("lesson", 6), ("reflect", 2), ("produce", 3))
BASE_MINUTES = 15
DEFAULT_ROOT = "progression-loop"

DEFAULT_COURSE = {
    "topic": "",
    "slug": "",
    "goal": "",
    "level_at_start": "",
    "settings": {
        "days": 7,
        "minutes_per_day": 15,
        "teaching_style": "story-led",
        "numbered_lists_in_lessons": False,
        "run_in_headings": True,
        "recall_first": True,
        "timer": True,
        "rejected_techniques": [],
    },
    "curriculum": [],
    "sessions": [],
    "revisit": [],
    "detours": [],
    "final": None,
}


class RecordError(Exception):
    """A problem the learner or the agent can fix; printed without a traceback."""


# ---------------------------------------------------------------- helpers

def parse_now(text=None):
    """Return an aware local datetime. --now and PROGRESSION_LOOP_NOW override the clock."""
    text = text or os.environ.get("PROGRESSION_LOOP_NOW")
    if not text:
        return dt.datetime.now().astimezone().replace(microsecond=0)
    try:
        value = dt.datetime.fromisoformat(text)
    except ValueError:
        raise RecordError(f"--now must be an ISO date or time, got {text!r}")
    if value.tzinfo is None:
        value = value.astimezone()
    return value.replace(microsecond=0)


def parse_date(text):
    return dt.date.fromisoformat(text)


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "course"


def clock(seconds):
    seconds = max(0, int(round(seconds)))
    return f"{seconds // 60}:{seconds % 60:02d}"


def resolve_course(path=None):
    """Find course.json: an explicit file or folder, or the only course under ./progression-loop/."""
    if path:
        if os.path.isdir(path):
            path = os.path.join(path, "course.json")
        return path
    found = sorted(glob.glob(os.path.join(DEFAULT_ROOT, "*", "course.json")))
    if len(found) == 1:
        return found[0]
    if not found:
        raise RecordError(
            f"No course found under ./{DEFAULT_ROOT}/. Run 'init' first or pass --course PATH."
        )
    raise RecordError("More than one course found; pass --course PATH:\n  " + "\n  ".join(found))


def load_course(path):
    try:
        with open(path, encoding="utf-8") as handle:
            course = json.load(handle)
    except FileNotFoundError:
        raise RecordError(f"Course file not found: {path}")
    except json.JSONDecodeError as error:
        raise RecordError(f"{path} is not valid JSON ({error}). Fix it by hand; nothing was changed.")
    validate(course)
    return course


def save_course(path, course):
    """Validate, then write through a temporary file so a crash never leaves half a record."""
    validate(course)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    handle, temp = tempfile.mkstemp(prefix=".course-", suffix=".json", dir=folder)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(course, out, indent=2, ensure_ascii=False)
            out.write("\n")
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def validate(course):
    if not isinstance(course, dict):
        raise RecordError("The course file must hold one JSON object.")
    for key in ("topic", "settings", "curriculum", "sessions", "revisit"):
        if key not in course:
            raise RecordError(f"The course file is missing '{key}'.")
    validate_curriculum(course["curriculum"])
    days = {item["day"] for item in course["curriculum"]}
    seen = set()
    for session in course["sessions"]:
        if session.get("status") not in STATUSES:
            raise RecordError(f"Session day {session.get('day')}: status must be one of {', '.join(STATUSES)}.")
        if session.get("day") not in days:
            raise RecordError(f"Session day {session.get('day')} is not in the curriculum.")
        if session["day"] in seen:
            raise RecordError(f"Day {session['day']} has more than one session entry.")
        seen.add(session["day"])
        recall = session.get("recall")
        if recall:
            check_recall(recall.get("asked", 0), recall.get("recalled", 0), recall.get("partly", 0))
    for spot in course["revisit"]:
        if not spot.get("idea"):
            raise RecordError("Every idea to revisit needs an 'idea'.")
        if spot.get("last_result") not in RESULTS:
            raise RecordError(f"Idea {spot['idea']!r}: last_result must be one of {', '.join(RESULTS)}.")
        for due in spot.get("due", []):
            parse_date(due)


def validate_curriculum(curriculum):
    if not isinstance(curriculum, list):
        raise RecordError("'curriculum' must be a list with one entry per day.")
    for index, item in enumerate(curriculum, start=1):
        for key in ("day", "title", "idea", "exercise"):
            if key not in item:
                raise RecordError(f"Curriculum entry {index} is missing '{key}'.")
        if item["day"] != index:
            raise RecordError(f"Curriculum days must run 1, 2, 3...; entry {index} says day {item['day']}.")
        for earlier in item.get("builds_on", []):
            if not isinstance(earlier, int) or not 1 <= earlier < index:
                raise RecordError(
                    f"Day {index} builds on day {earlier}, which is not an earlier day. "
                    "Order the curriculum so no day uses an idea that has not been taught."
                )


def check_recall(asked, recalled, partly):
    for value in (asked, recalled, partly):
        if not isinstance(value, int) or value < 0:
            raise RecordError("--asked, --recalled and --partly are whole numbers, 0 or more.")
    if recalled + partly > asked:
        raise RecordError(f"{recalled} recalled plus {partly} partly is more than the {asked} asked.")


def read_data(source):
    """Read a JSON object from a file path or '-' for stdin."""
    if not source:
        return {}
    try:
        if source == "-":
            text = sys.stdin.read()
        else:
            with open(source, encoding="utf-8") as handle:
                text = handle.read()
        data = json.loads(text)
    except (OSError, json.JSONDecodeError) as error:
        raise RecordError(f"Could not read JSON from {source!r}: {error}")
    return data


def split_day(text):
    """'2:log vs story' -> ('log vs story', 2); 'log vs story' -> ('log vs story', None)."""
    match = re.match(r"^\s*(\d+)\s*:\s*(.+)$", text)
    if match:
        return match.group(2).strip(), int(match.group(1))
    return text.strip(), None


def number(value):
    """Keep whole numbers as ints so the file reads 3, not 3.0."""
    return int(value) if float(value) == int(value) else float(value)


# ------------------------------------------------------- course arithmetic

def session_for(course, day):
    for session in course["sessions"]:
        if session["day"] == day:
            return session
    return None


def current_day(course):
    """The day in progress, or else the first day not yet done or skipped. None when all are finished."""
    for session in course["sessions"]:
        if session["status"] == "in_progress":
            return session["day"]
    for item in course["curriculum"]:
        session = session_for(course, item["day"])
        if session is None or session["status"] == "planned":
            return item["day"]
    return None


def last_recall(course):
    """The most recent recall round of a finished session, or None."""
    for session in sorted(course["sessions"], key=lambda s: s["day"], reverse=True):
        if session["status"] == "done" and (session.get("recall") or {}).get("asked"):
            return session["recall"]
    return None


def recall_words(recall):
    """'2 of 3 recalled, 1 partly': counts in plain words, never a percentage."""
    text = f"{recall.get('recalled', 0)} of {recall['asked']} recalled"
    if recall.get("partly"):
        text += f", {recall['partly']} partly"
    return text


def is_due(spot, today):
    if spot.get("last_result") == "unasked":
        return True
    return any(parse_date(due) <= today for due in spot.get("due", []))


def stats(course, today):
    done = [s for s in course["sessions"] if s["status"] == "done"]
    dates = [parse_date(s["date"]) for s in done if s.get("date")]
    return {
        "topic": course["topic"],
        "day": current_day(course),
        "total_days": len(course["curriculum"]),
        "sessions_done": len(done),
        "sessions_skipped": len([s for s in course["sessions"] if s["status"] == "skipped"]),
        "last_session": max(dates).isoformat() if dates else None,
        "last_recall": last_recall(course),
        "total_minutes": number(sum(s.get("minutes_used") or 0 for s in done)),
        "revisit_today": [s["idea"] for s in course["revisit"] if is_due(s, today)],
        "final_done": course.get("final") is not None,
    }


def due_dates(start, gaps=REVIEW_GAPS):
    return [(start + dt.timedelta(days=gap)).isoformat() for gap in gaps]


def add_revisit(course, idea, today, day=None, result="not_yet"):
    """Note an idea that did not come back yet; it returns at 1, 3 and 7 days.
    If it slips again, the dates start over."""
    spot = next((s for s in course["revisit"] if s["idea"].lower() == idea.lower()), None)
    if spot is None:
        spot = {"idea": idea, "first_noted": today.isoformat()}
        course["revisit"].append(spot)
    if day is not None:
        spot["day"] = day
    spot["due"] = [today.isoformat()] if result == "unasked" else due_dates(today)
    spot["last_result"] = result
    return spot


def review_revisit(course, idea, result, today):
    """Recalled: the dates that have come are dropped, so the next look is the later one.
    Not yet: the dates start over at 1, 3 and 7 days from today."""
    spot = next((s for s in course["revisit"] if s["idea"].lower() == idea.lower()), None)
    if spot is None:
        raise RecordError(f"No idea named {idea!r} on the revisit list. Use 'revisit list' to see it.")
    if result == "not_yet":
        spot["due"] = due_dates(today)
    else:
        due = spot.get("due", [])
        later = [d for d in due if parse_date(d) > today]
        if len(later) == len(due) and due:   # looked at early: still counts as one review
            later = due[1:]
        spot["due"] = later
    spot["last_result"] = result
    spot["last_reviewed"] = today.isoformat()
    return spot


def block_budgets(course):
    minutes = course["settings"].get("minutes_per_day", BASE_MINUTES)
    return [(name, base * minutes / BASE_MINUTES) for name, base in BLOCKS]


# ---------------------------------------------------------------- printing

RESULT_WORDS = {"not_yet": "not yet", "recalled": "recalled", "unasked": "not asked yet"}


def revisit_lines(course, today):
    if not course["revisit"]:
        return ["To revisit: nothing"]
    lines = ["To revisit:"]
    for spot in course["revisit"]:
        where = f" (day {spot['day']})" if spot.get("day") else ""
        due = ("comes back " + ", ".join(spot["due"])) if spot.get("due") else "settled, no date left"
        flag = "  [TODAY]" if is_due(spot, today) else ""
        lines.append(f"  - {spot['idea']}{where}: {due}; last time: {RESULT_WORDS[spot['last_result']]}{flag}")
    return lines


def status_lines(course, today):
    info = stats(course, today)
    lines = []
    if info["day"] is None:
        head = f"{info['topic']}: all {info['total_days']} days finished"
        head += " · final review done" if info["final_done"] else " · final review still open"
    else:
        head = f"{info['topic']}: day {info['day']} of {info['total_days']}"
    lines.append(head)
    lines.append(f"Sessions done: {info['sessions_done']} · Minutes so far: {info['total_minutes']}")
    if info["last_recall"]:
        lines.append(f"Last recall round: {recall_words(info['last_recall'])}")
    return lines + revisit_lines(course, today)


# ---------------------------------------------------------------- commands

def cmd_init(args, now):
    template = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates", "course.json")
    try:
        with open(template, encoding="utf-8") as handle:
            course = json.load(handle)
    except (OSError, json.JSONDecodeError):
        course = json.loads(json.dumps(DEFAULT_COURSE))
    curriculum = read_data(args.curriculum)
    if isinstance(curriculum, dict):
        curriculum = curriculum.get("curriculum", [])
    validate_curriculum(curriculum)
    if not curriculum:
        raise RecordError("Pass the approved curriculum with --curriculum FILE (or - for stdin).")
    slug = args.slug or slugify(args.topic)
    path = os.path.join(args.root, slug, "course.json")
    if os.path.exists(path) and not args.force:
        raise RecordError(f"{path} already exists. Resume it with 'start', or pass --force to replace it.")
    course.update(topic=args.topic, slug=slug, goal=args.goal, level_at_start=args.level)
    settings = course["settings"]
    settings["days"] = len(curriculum)
    settings["minutes_per_day"] = args.minutes
    settings["teaching_style"] = args.style
    settings["numbered_lists_in_lessons"] = args.numbered_lists
    settings["run_in_headings"] = not args.no_run_in_headings
    settings["recall_first"] = not args.no_recall_first
    settings["timer"] = not args.no_timer
    course["curriculum"] = curriculum
    save_course(path, course)
    print(f"Created {path}")
    if not 5 <= len(curriculum) <= 14:
        print(f"Note: {len(curriculum)} days is outside the usual range of 5 to 14.")
    print("\n".join(status_lines(course, now.date())))


def cmd_start(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    today = now.date()
    upcoming = current_day(course)
    if upcoming is None:
        raise RecordError("Every day is done or skipped. Run the final review (templates/final-review.md).")
    day = args.day or upcoming
    if day > upcoming:
        raise RecordError(
            f"Day {day} is ahead of the plan; the next day is {upcoming}. "
            "The order is fixed: log the request with 'detour' and return to the planned day."
        )
    if day < upcoming:
        raise RecordError(f"Day {day} is already {session_for(course, day)['status']}.")
    done_dates = [parse_date(s["date"]) for s in course["sessions"] if s["status"] == "done" and s.get("date")]
    session = session_for(course, day)
    resumed = bool(session and session["status"] == "in_progress" and session.get("started_at"))
    if not resumed:
        if session is None:
            session = {"day": day}
            course["sessions"].append(session)
            course["sessions"].sort(key=lambda s: s["day"])
        session.update(date=today.isoformat(), status="in_progress", started_at=now.isoformat(), laps=[])
    save_course(path, course)

    item = course["curriculum"][day - 1]
    print("\n".join(status_lines(course, today)))
    print()
    verb = "Resumed" if resumed else "Started"
    print(f"{verb} day {day}: {item['title']} (idea: {item['idea']})")
    if done_dates and (today - max(done_dates)).days > 1:
        last = max(s["day"] for s in course["sessions"] if s["status"] == "done")
        print(f"{(today - max(done_dates)).days} days since the last session: "
              f"open with a short look back at day {last}.")
    if day == 1:
        print("Recall round: none on day 1; open with what the starting questions showed.")
    else:
        due = [s["idea"] for s in course["revisit"] if is_due(s, today)]
        print(("Recall round: draw from day 1" if day == 2 else f"Recall round: draw from days 1 to {day - 1}")
              + (f"; coming back today: {', '.join(due)}" if due else "; nothing on the revisit list is due"))
    if course["settings"].get("timer", True):
        total = 0
        plan = []
        for name, minutes in block_budgets(course):
            total += minutes
            plan.append(f"{name} to {clock(total * 60)}")
        print(f"Clock started at {now.strftime('%H:%M')}. Plan: " + ", ".join(plan) + ", then close.")
    else:
        print("Timer is off for this course; keep the block order.")


def cmd_lap(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    session = next((s for s in course["sessions"] if s["status"] == "in_progress"), None)
    if session is None or not session.get("started_at"):
        raise RecordError("No session in progress. Run 'start' first.")
    elapsed = (now - dt.datetime.fromisoformat(session["started_at"])).total_seconds()
    session.setdefault("laps", []).append(
        {"block": args.block, "at": now.isoformat(), "elapsed_min": round(elapsed / 60, 1)}
    )
    save_course(path, course)

    budgets = block_budgets(course)
    names = [name for name, _ in budgets]
    total = sum(minutes for _, minutes in budgets) * 60
    line = f"{args.block.capitalize()} done at {clock(elapsed)}."
    if args.block in names and names.index(args.block) + 1 < len(names):
        index = names.index(args.block) + 1
        target = sum(minutes for _, minutes in budgets[: index + 1]) * 60
        line += f" {names[index].capitalize()} now, aim to finish by {clock(target)}."
    elif args.block in names:
        line += " Close now."
    if elapsed <= total:
        line += f" {clock(total - elapsed)} left in the session."
    else:
        line += (f" {clock(elapsed - total)} over the session budget: shorten the lesson, then the "
                 "reflection; never cut the recall round or the produce block.")
    print(line)


def cmd_recall(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    today = now.date()
    session = next((s for s in course["sessions"] if s["status"] == "in_progress"), None)
    if session is None:
        raise RecordError("No session in progress. Run 'start' first.")
    data = read_data(args.data)
    asked = data.get("asked", args.asked)
    recalled = data.get("recalled", args.recalled)
    partly = data.get("partly", args.partly) or 0
    if asked is None or recalled is None:
        raise RecordError("Give --asked and --recalled (or both in --data).")
    check_recall(asked, recalled, partly)
    pair = lambda m: (m["idea"], m.get("day")) if isinstance(m, dict) else split_day(m)
    not_yet = [pair(m) for m in list(data.get("not_yet", [])) + list(args.not_yet)]
    unasked = [pair(m) for m in list(data.get("unasked", [])) + list(args.unasked)]
    held = list(data.get("held", [])) + list(args.held)
    questions = list(data.get("questions", [])) + list(args.question)

    recall = {"asked": asked, "recalled": recalled, "partly": partly, "not_yet": [idea for idea, _ in not_yet]}
    if questions:
        recall["questions"] = questions
    session["recall"] = recall
    for idea, day in not_yet:
        add_revisit(course, idea, today, day, "not_yet")
    for idea, day in unasked:
        add_revisit(course, idea, today, day, "unasked")
    for idea in held:
        review_revisit(course, idea, "recalled", today)
    save_course(path, course)
    print(f"Recall round saved for day {session['day']}: {recall_words(recall)}.")
    find = lambda idea: next(s for s in course["revisit"] if s["idea"].lower() == idea.lower())
    for idea, _ in not_yet:
        print(f"  Not yet: {idea} · it comes back on {', '.join(find(idea)['due'])}")
    for idea, _ in unasked:
        print(f"  Not asked yet: {idea} · ask it at the next session")
    for idea in held:
        due = find(idea)["due"]
        print(f"  Came back: {idea} · " + (f"next look {due[0]}" if due else "settled, no date left"))


def cmd_revisit(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    today = now.date()
    if args.action == "list":
        print("\n".join(revisit_lines(course, today)))
        return
    if not args.idea:
        raise RecordError("Give the idea with --idea.")
    if args.action == "add":
        spot = add_revisit(course, args.idea, today, args.day, "not_yet")
        print(f"On the revisit list: {spot['idea']} · it comes back on {', '.join(spot['due'])}")
    else:
        spot = review_revisit(course, args.idea, args.result, today)
        print(f"{spot['idea']}: {RESULT_WORDS[args.result]} · " +
              (f"next look {', '.join(spot['due'])}" if spot["due"] else "settled, no date left"))
    save_course(path, course)


def cmd_close(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    session = next((s for s in course["sessions"] if s["status"] == "in_progress"), None)
    if session is None:
        raise RecordError("No session in progress. Run 'start' first.")
    data = read_data(args.data)
    for key in ("reflection", "output", "feedback"):
        value = data.get(key, getattr(args, key))
        if value:
            session[key] = value
    compression = dict(data.get("compression", {}))
    for key in ("sentence", "sketch", "question"):
        if getattr(args, key):
            compression[key] = getattr(args, key)
    if compression:
        session["compression"] = compression
    seeds = list(data.get("recall_seeds", [])) + list(args.seed)
    if seeds:
        session["recall_seeds"] = seeds
    minutes = data.get("minutes_used", args.minutes)
    if minutes is None and session.get("started_at"):
        elapsed = (now - dt.datetime.fromisoformat(session["started_at"])).total_seconds()
        minutes = max(1, round(elapsed / 60))
    if minutes is not None:
        session["minutes_used"] = number(minutes)
    session["status"] = "done"
    session["ended_at"] = now.isoformat()
    save_course(path, course)

    print(f"Day {session['day']} closed" + (f" in {session['minutes_used']} minutes." if minutes is not None else "."))
    print("\n".join(status_lines(course, now.date())))
    upcoming = current_day(course)
    if upcoming is None:
        print("That was the last lesson. Next: the final review.")
    else:
        item = course["curriculum"][upcoming - 1]
        print(f"Next: day {upcoming}, {item['title']} (idea: {item['idea']}).")


def cmd_skip(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    day = args.day or current_day(course)
    if day is None or not 1 <= day <= len(course["curriculum"]):
        raise RecordError("No such day to skip.")
    session = session_for(course, day)
    if session and session["status"] == "done":
        raise RecordError(f"Day {day} is already done.")
    if session is None:
        session = {"day": day}
        course["sessions"].append(session)
        course["sessions"].sort(key=lambda s: s["day"])
    session.update(date=now.date().isoformat(), status="skipped")
    save_course(path, course)
    print(f"Day {day} marked skipped. Its idea is not asked about until it is taught.")


def cmd_detour(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    done = [s["day"] for s in course["sessions"] if s["status"] == "done"]
    after = args.after_day if args.after_day is not None else (max(done) if done else 0)
    course.setdefault("detours", []).append({"topic": args.topic, "after_day": after, "note": args.note})
    save_course(path, course)
    print(f"Detour logged after day {after}: {args.topic}")


def cmd_reject(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    rejected = course["settings"].setdefault("rejected_techniques", [])
    if args.technique not in rejected:
        rejected.append(args.technique)
    save_course(path, course)
    print("Rejected techniques: " + ", ".join(rejected))


def cmd_set(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    for pair in args.pairs:
        if "=" not in pair:
            raise RecordError(f"Settings are written key=value, got {pair!r}.")
        key, raw = pair.split("=", 1)
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            value = raw
        if key == "days":
            raise RecordError("'days' follows the curriculum; change the curriculum instead.")
        course["settings"][key] = value
        print(f"settings.{key} = {json.dumps(value)}")
    save_course(path, course)


def cmd_final(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    data = read_data(args.data)
    asked = data.get("asked", args.asked)
    recalled = data.get("recalled", args.recalled)
    partly = data.get("partly", args.partly) or 0
    if asked is None or recalled is None:
        raise RecordError("Give --asked and --recalled (or both in --data).")
    check_recall(asked, recalled, partly)
    today = now.date()
    course["final"] = {
        "date": today.isoformat(),
        "asked": asked,
        "recalled": recalled,
        "partly": partly,
        "by_day": data.get("by_day", []),
        "holding": data.get("holding", []),
        "to_revisit": data.get("to_revisit", []),
        "review_plan": due_dates(today, FINAL_REVIEW_GAPS),
    }
    save_course(path, course)
    print(f"Final review saved: {recall_words(course['final'])}.")
    print("Come back on: " + ", ".join(course["final"]["review_plan"]))


def cmd_status(args, now):
    course = load_course(resolve_course(args.course))
    if args.json:
        print(json.dumps(stats(course, now.date()), indent=2, ensure_ascii=False))
    else:
        print("\n".join(status_lines(course, now.date())))


# -------------------------------------------------------------------- main

def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--course", help="course.json or its folder (default: the only course under ./progression-loop/)")
    common.add_argument("--now", help="override the clock (ISO date or time); for tests and late entries")

    parser = argparse.ArgumentParser(description="Read and write a Progression Loop course file.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", parents=[common], help="create course.json from the approved curriculum")
    p.add_argument("--topic", required=True)
    p.add_argument("--goal", default="")
    p.add_argument("--level", default="beginner", help="starting level from the diagnostic")
    p.add_argument("--slug", help="folder name (default: made from the topic)")
    p.add_argument("--minutes", type=int, default=15, help="minutes per day (default 15)")
    p.add_argument("--style", default="story-led", help="teaching_style (default story-led)")
    p.add_argument("--numbered-lists", action="store_true", help="allow numbered lists in lessons")
    p.add_argument("--no-run-in-headings", action="store_true")
    p.add_argument("--no-recall-first", action="store_true")
    p.add_argument("--no-timer", action="store_true")
    p.add_argument("--curriculum", required=True, help="JSON list of days (file, or - for stdin)")
    p.add_argument("--root", default=DEFAULT_ROOT, help="parent folder (default ./progression-loop)")
    p.add_argument("--force", action="store_true", help="replace an existing course file")
    p.set_defaults(run=cmd_init)

    p = sub.add_parser("start", parents=[common], help="start or resume the next planned day; starts the clock")
    p.add_argument("--day", type=int)
    p.set_defaults(run=cmd_start)

    p = sub.add_parser("lap", parents=[common], help="record the end of a block and print the clock")
    p.add_argument("--block", required=True, help="open, recall, lesson, reflect or produce")
    p.set_defaults(run=cmd_lap)

    p = sub.add_parser("recall", parents=[common], help="save the recall round and the ideas to revisit")
    p.add_argument("--asked", type=int)
    p.add_argument("--recalled", type=int, help="questions where the core idea came back")
    p.add_argument("--partly", type=int, default=0, help="questions where part of it came back")
    p.add_argument("--not-yet", action="append", default=[], metavar="[DAY:]IDEA", help="an idea that did not come back yet; repeatable")
    p.add_argument("--unasked", action="append", default=[], metavar="[DAY:]IDEA", help="an item left unanswered; repeatable")
    p.add_argument("--held", action="append", default=[], metavar="IDEA", help="an idea from the revisit list that came back; repeatable")
    p.add_argument("--question", action="append", default=[], help="a question that was asked, so it is never repeated")
    p.add_argument("--data", help="JSON with asked, recalled, partly, not_yet, unasked, held, questions (file or -)")
    p.set_defaults(run=cmd_recall)

    p = sub.add_parser("revisit", parents=[common], help="add, review or list the ideas to revisit")
    p.add_argument("action", choices=("add", "review", "list"))
    p.add_argument("--idea")
    p.add_argument("--day", type=int, help="the day that taught the idea")
    p.add_argument("--result", choices=("recalled", "not_yet"), default="recalled")
    p.set_defaults(run=cmd_revisit)

    p = sub.add_parser("close", parents=[common], help="close the session and store the learner's work")
    p.add_argument("--reflection")
    p.add_argument("--output")
    p.add_argument("--feedback")
    p.add_argument("--sentence", help="compression: one sentence")
    p.add_argument("--sketch", help="compression: the sketch, described in words")
    p.add_argument("--question", help="compression: one open question")
    p.add_argument("--seed", action="append", default=[], help="an idea or contrast worth asking about on later days; repeatable")
    p.add_argument("--minutes", type=float, help="minutes used, when the timer is off or self-reported")
    p.add_argument("--data", help="JSON with reflection, output, feedback, compression, recall_seeds (file or -)")
    p.set_defaults(run=cmd_close)

    p = sub.add_parser("skip", parents=[common], help="mark a lesson day skipped")
    p.add_argument("--day", type=int)
    p.set_defaults(run=cmd_skip)

    p = sub.add_parser("detour", parents=[common], help="log a pause or a request to jump ahead")
    p.add_argument("--topic", required=True)
    p.add_argument("--note", default="")
    p.add_argument("--after-day", type=int)
    p.set_defaults(run=cmd_detour)

    p = sub.add_parser("reject", parents=[common], help="record a technique the learner does not want")
    p.add_argument("--technique", required=True)
    p.set_defaults(run=cmd_reject)

    p = sub.add_parser("set", parents=[common], help="change settings: key=value ...")
    p.add_argument("pairs", nargs="+", metavar="key=value")
    p.set_defaults(run=cmd_set)

    p = sub.add_parser("final", parents=[common], help="save the final review and set the dates to come back (1, 3, 7, 30 days)")
    p.add_argument("--asked", type=int)
    p.add_argument("--recalled", type=int)
    p.add_argument("--partly", type=int, default=0)
    p.add_argument("--data", help="JSON with asked, recalled, partly, by_day, holding, to_revisit (file or -)")
    p.set_defaults(run=cmd_final)

    p = sub.add_parser("status", parents=[common], help="day, sessions done, minutes, ideas to revisit")
    p.add_argument("--json", action="store_true")
    p.set_defaults(run=cmd_status)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.run(args, parse_now(args.now))
    except RecordError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
