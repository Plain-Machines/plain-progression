#!/usr/bin/env python3
"""Read and write a Progression Loop course file (course.json).

Standard library only. Every command reads the course file, changes it and
writes it back in one step. Nothing is sent anywhere: the only file written
is the learner's own course.json.

Usage (run from the learner's working folder):

    update_record.py init --topic "Storytelling" --goal "..." --level beginner \
        --curriculum curriculum.json
    update_record.py start            start (or resume) the next planned day
    update_record.py lap --block quiz record the end of a block, print the clock
    update_record.py quiz --asked 3 --score 2.5 --missed "1:log vs story"
    update_record.py weak add --idea "log vs story" --day 1
    update_record.py weak review --idea "log vs story" --result correct
    update_record.py close --data -   close the session (JSON on stdin)
    update_record.py status           day, streak, average score, weak spots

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

REVIEW_GAPS = (1, 3, 7)            # days after a miss, inside the course
FINAL_REVIEW_GAPS = (1, 3, 7, 30)  # days after the final quiz
STATUSES = ("planned", "in_progress", "done", "skipped")
RESULTS = ("missed", "correct", "unasked")
# Block budgets in minutes for a 15-minute session; scaled to minutes_per_day.
BLOCKS = (("open", 1), ("quiz", 3), ("lesson", 6), ("reflect", 2), ("produce", 3))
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
        "quiz_first": True,
        "timer": True,
        "rejected_techniques": [],
    },
    "curriculum": [],
    "sessions": [],
    "weak_spots": [],
    "detours": [],
    "final": None,
}


class RecordError(Exception):
    """A problem the learner or Claude can fix; printed without a traceback."""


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
    for key in ("topic", "settings", "curriculum", "sessions", "weak_spots"):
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
        quiz = session.get("quiz")
        if quiz:
            check_score(quiz.get("asked", 0), quiz.get("score", 0))
    for spot in course["weak_spots"]:
        if not spot.get("idea"):
            raise RecordError("Every weak spot needs an 'idea'.")
        if spot.get("last_result") not in RESULTS:
            raise RecordError(f"Weak spot {spot['idea']!r}: last_result must be one of {', '.join(RESULTS)}.")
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


def check_score(asked, score):
    if asked < 0 or score < 0 or score > asked:
        raise RecordError(f"Quiz score {score} of {asked} is out of range.")
    if (score * 2) != int(score * 2):
        raise RecordError("Quiz scores go in halves (0, 0.5, 1, 1.5...).")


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
    """Keep whole scores as ints so the file reads 3, not 3.0."""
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


def streak(course, today):
    """Consecutive calendar days with a finished session, counted back from the latest one.

    The streak is 0 once a full day has passed with no session.
    """
    dates = sorted({parse_date(s["date"]) for s in course["sessions"] if s["status"] == "done" and s.get("date")})
    if not dates or (today - dates[-1]).days > 1:
        return 0
    count = 1
    for later, earlier in zip(reversed(dates), reversed(dates[:-1])):
        if (later - earlier).days != 1:
            break
        count += 1
    return count


def average_score(course):
    """(total score, total asked, percent or None) over finished sessions that had a quiz."""
    asked = score = 0
    for session in course["sessions"]:
        quiz = session.get("quiz")
        if session["status"] == "done" and quiz and quiz.get("asked"):
            asked += quiz["asked"]
            score += quiz["score"]
    percent = round(100 * score / asked) if asked else None
    return number(score), asked, percent


def is_due(spot, today):
    if spot.get("last_result") == "unasked":
        return True
    return any(parse_date(due) <= today for due in spot.get("due", []))


def stats(course, today):
    score, asked, percent = average_score(course)
    done = [s for s in course["sessions"] if s["status"] == "done"]
    return {
        "topic": course["topic"],
        "day": current_day(course),
        "total_days": len(course["curriculum"]),
        "sessions_done": len(done),
        "sessions_skipped": len([s for s in course["sessions"] if s["status"] == "skipped"]),
        "streak": streak(course, today),
        "quiz_score": score,
        "quiz_asked": asked,
        "average_percent": percent,
        "total_minutes": number(sum(s.get("minutes_used") or 0 for s in done)),
        "weak_spots_due": [s["idea"] for s in course["weak_spots"] if is_due(s, today)],
        "final_done": course.get("final") is not None,
    }


def due_dates(start, gaps=REVIEW_GAPS):
    return [(start + dt.timedelta(days=gap)).isoformat() for gap in gaps]


def add_weak_spot(course, idea, today, day=None, result="missed"):
    """Add a missed idea with reviews at 1, 3 and 7 days; a repeat miss resets the dates."""
    spot = next((s for s in course["weak_spots"] if s["idea"].lower() == idea.lower()), None)
    if spot is None:
        spot = {"idea": idea, "first_missed": today.isoformat()}
        course["weak_spots"].append(spot)
    if day is not None:
        spot["day"] = day
    spot["due"] = [today.isoformat()] if result == "unasked" else due_dates(today)
    spot["last_result"] = result
    return spot


def review_weak_spot(course, idea, result, today):
    """A correct answer drops the dates that have come due, so the next review is the later one.
    A miss resets the dates to 1, 3 and 7 days from today."""
    spot = next((s for s in course["weak_spots"] if s["idea"].lower() == idea.lower()), None)
    if spot is None:
        raise RecordError(f"No weak spot named {idea!r}. Use 'weak list' to see them.")
    if result == "missed":
        spot["due"] = due_dates(today)
    else:
        due = spot.get("due", [])
        later = [d for d in due if parse_date(d) > today]
        if len(later) == len(due) and due:   # reviewed early: still counts as one review
            later = due[1:]
        spot["due"] = later
    spot["last_result"] = result
    spot["last_reviewed"] = today.isoformat()
    return spot


def block_budgets(course):
    minutes = course["settings"].get("minutes_per_day", BASE_MINUTES)
    return [(name, base * minutes / BASE_MINUTES) for name, base in BLOCKS]


# ---------------------------------------------------------------- printing

def status_lines(course, today):
    info = stats(course, today)
    lines = []
    if info["day"] is None:
        head = f"{info['topic']}: all {info['total_days']} days finished"
        head += " · final quiz done" if info["final_done"] else " · final quiz still open"
    else:
        head = f"{info['topic']}: day {info['day']} of {info['total_days']}"
    lines.append(head)
    if info["average_percent"] is None:
        average = "no quiz yet"
    else:
        average = f"{info['average_percent']}% ({info['quiz_score']} of {info['quiz_asked']})"
    lines.append(
        f"Sessions done: {info['sessions_done']} · Streak: {info['streak']} "
        f"day{'' if info['streak'] == 1 else 's'} · Average quiz score: {average}"
    )
    lines.append(f"Total minutes: {info['total_minutes']}")
    if course["weak_spots"]:
        lines.append("Weak spots:")
        for spot in course["weak_spots"]:
            where = f" (day {spot['day']})" if spot.get("day") else ""
            due = ", ".join(spot.get("due", [])) or "no review left"
            flag = "  [DUE]" if is_due(spot, today) else ""
            lines.append(f"  - {spot['idea']}{where}: due {due}; last result: {spot['last_result']}{flag}")
    else:
        lines.append("Weak spots: none")
    return lines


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
    settings["quiz_first"] = not args.no_quiz_first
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
        raise RecordError("Every day is done or skipped. Run the final quiz (templates/final-exam.md).")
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
        print(f"Gap of {(today - max(done_dates)).days} days since the last session: "
              f"open with a quick-fire review of day {last}.")
    if day == 1:
        print("Quiz: none on day 1; open with the diagnostic result.")
    else:
        due = [s["idea"] for s in course["weak_spots"] if is_due(s, today)]
        print(("Quiz: draw from day 1" if day == 2 else f"Quiz: draw from days 1 to {day - 1}") + (f"; weak spots due: {', '.join(due)}" if due else "; no weak spot due"))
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
                 "reflection; never cut the quiz or the produce block.")
    print(line)


def cmd_quiz(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    today = now.date()
    session = next((s for s in course["sessions"] if s["status"] == "in_progress"), None)
    if session is None:
        raise RecordError("No session in progress. Run 'start' first.")
    data = read_data(args.data)
    asked = data.get("asked", args.asked)
    score = data.get("score", args.score)
    if asked is None or score is None:
        raise RecordError("Give --asked and --score (or both in --data).")
    check_score(asked, score)
    missed = [(m["idea"], m.get("day")) if isinstance(m, dict) else split_day(m)
              for m in data.get("missed", [])] + [split_day(m) for m in args.missed]
    unasked = [(m["idea"], m.get("day")) if isinstance(m, dict) else split_day(m)
               for m in data.get("unasked", [])] + [split_day(m) for m in args.unasked]
    correct = list(data.get("correct_reviews", [])) + list(args.correct)
    questions = list(data.get("questions", [])) + list(args.question)

    quiz = {"asked": asked, "score": number(score), "missed": [idea for idea, _ in missed]}
    if questions:
        quiz["questions"] = questions
    session["quiz"] = quiz
    for idea, day in missed:
        add_weak_spot(course, idea, today, day, "missed")
    for idea, day in unasked:
        add_weak_spot(course, idea, today, day, "unasked")
    for idea in correct:
        review_weak_spot(course, idea, "correct", today)
    save_course(path, course)
    print(f"Quiz saved for day {session['day']}: {number(score)} of {asked}.")
    for idea, _ in missed:
        spot = next(s for s in course["weak_spots"] if s["idea"].lower() == idea.lower())
        print(f"  Weak spot: {idea} · review on {', '.join(spot['due'])}")
    for idea, _ in unasked:
        print(f"  Not asked yet: {idea} · ask it at the next session's quiz")
    for idea in correct:
        spot = next(s for s in course["weak_spots"] if s["idea"].lower() == idea.lower())
        print(f"  Reviewed correctly: {idea} · next review {spot['due'][0] if spot['due'] else 'none left'}")


def cmd_weak(args, now):
    path = resolve_course(args.course)
    course = load_course(path)
    today = now.date()
    if args.action == "list":
        print("\n".join(status_lines(course, today)[3:]))
        return
    if not args.idea:
        raise RecordError("Give the idea with --idea.")
    if args.action == "add":
        spot = add_weak_spot(course, args.idea, today, args.day, "missed")
        print(f"Weak spot added: {spot['idea']} · review on {', '.join(spot['due'])}")
    else:
        spot = review_weak_spot(course, args.idea, args.result, today)
        print(f"Weak spot {spot['idea']}: {args.result} · " +
              (f"next review {', '.join(spot['due'])}" if spot["due"] else "no review left"))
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
    seeds = list(data.get("quiz_seeds", [])) + list(args.seed)
    if seeds:
        session["quiz_seeds"] = seeds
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
        print("That was the last lesson. Next: the final quiz.")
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
    print(f"Day {day} marked skipped. Its ideas are not quizzed until they are taught.")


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
    score = data.get("score", args.score)
    if asked is None or score is None:
        raise RecordError("Give --asked and --score (or both in --data).")
    check_score(asked, score)
    today = now.date()
    course["final"] = {
        "date": today.isoformat(),
        "asked": asked,
        "score": number(score),
        "by_day": data.get("by_day", []),
        "strongest": data.get("strongest", []),
        "weakest": data.get("weakest", []),
        "review_plan": due_dates(today, FINAL_REVIEW_GAPS),
    }
    save_course(path, course)
    print(f"Final quiz saved: {number(score)} of {asked}.")
    print("Spaced review plan: " + ", ".join(course["final"]["review_plan"]))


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
    p.add_argument("--no-quiz-first", action="store_true")
    p.add_argument("--no-timer", action="store_true")
    p.add_argument("--curriculum", required=True, help="JSON list of days (file, or - for stdin)")
    p.add_argument("--root", default=DEFAULT_ROOT, help="parent folder (default ./progression-loop)")
    p.add_argument("--force", action="store_true", help="replace an existing course file")
    p.set_defaults(run=cmd_init)

    p = sub.add_parser("start", parents=[common], help="start or resume the next planned day; starts the clock")
    p.add_argument("--day", type=int)
    p.set_defaults(run=cmd_start)

    p = sub.add_parser("lap", parents=[common], help="record the end of a block and print the clock")
    p.add_argument("--block", required=True, help="open, quiz, lesson, reflect or produce")
    p.set_defaults(run=cmd_lap)

    p = sub.add_parser("quiz", parents=[common], help="save the quiz result and its weak spots")
    p.add_argument("--asked", type=int)
    p.add_argument("--score", type=float)
    p.add_argument("--missed", action="append", default=[], metavar="[DAY:]IDEA", help="a missed idea; repeatable")
    p.add_argument("--unasked", action="append", default=[], metavar="[DAY:]IDEA", help="an item left unanswered; repeatable")
    p.add_argument("--correct", action="append", default=[], metavar="IDEA", help="a weak spot answered correctly; repeatable")
    p.add_argument("--question", action="append", default=[], help="a question that was asked, so it is never repeated")
    p.add_argument("--data", help="JSON with asked, score, missed, unasked, correct_reviews, questions (file or -)")
    p.set_defaults(run=cmd_quiz)

    p = sub.add_parser("weak", parents=[common], help="add, review or list weak spots")
    p.add_argument("action", choices=("add", "review", "list"))
    p.add_argument("--idea")
    p.add_argument("--day", type=int, help="the day that taught the idea")
    p.add_argument("--result", choices=("correct", "missed"), default="correct")
    p.set_defaults(run=cmd_weak)

    p = sub.add_parser("close", parents=[common], help="close the session and store the learner's work")
    p.add_argument("--reflection")
    p.add_argument("--output")
    p.add_argument("--feedback")
    p.add_argument("--sentence", help="compression: one sentence")
    p.add_argument("--sketch", help="compression: the sketch, described in words")
    p.add_argument("--question", help="compression: one open question")
    p.add_argument("--seed", action="append", default=[], help="a quiz seed for later days; repeatable")
    p.add_argument("--minutes", type=float, help="minutes used, when the timer is off or self-reported")
    p.add_argument("--data", help="JSON with reflection, output, feedback, compression, quiz_seeds (file or -)")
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

    p = sub.add_parser("final", parents=[common], help="save the final quiz and set the review plan (1, 3, 7, 30 days)")
    p.add_argument("--asked", type=int)
    p.add_argument("--score", type=float)
    p.add_argument("--data", help="JSON with asked, score, by_day, strongest, weakest (file or -)")
    p.set_defaults(run=cmd_final)

    p = sub.add_parser("status", parents=[common], help="day, streak, average score, weak spots, minutes")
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
