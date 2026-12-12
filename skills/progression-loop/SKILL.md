---
name: progression-loop
description: Teach the user any topic as a self-paced course of short daily sessions (recall of earlier days, one story-led lesson, a reflection, a short exercise), with a progress map, a session timer, a record kept in a file, and a final review. Use when the user wants to learn a topic step by step, asks for a daily course or study plan, or says "teach me X over a week". Also use to resume when the working folder holds progression-loop/<topic>/course.json.
license: MIT
compatibility: Works in any agent that reads SKILL.md. The scripts need Python 3 (standard library only); without a shell, follow "Without a shell".
---

# The Progression Loop

A course has three phases: setup, a daily session, a final review. Each ends by writing the course file, so the next session resumes from the file, never from chat memory. Read the file named in each phase before doing it; do not load the others.

- Course file: `progression-loop/<topic-slug>/course.json` in the learner's working folder.
- Scripts in this skill's `scripts/` folder, run from the learner's working folder: `update_record.py` (the record and the clock) and `render_map.py` (the progress map).

## Which phase

Look for `progression-loop/*/course.json`.

- None, or a new topic: Phase 0.
- Days left: Phase 1 for the next planned day. Several courses: ask which.
- All days done, `final` is `null`: offer Phase 2.
- `final` set: a review visit. Run a quick recall round on the revisit list.

## Phase 0: setup (once)

Read `references/recall-rules.md` (tone, starting questions) and `references/memory-types.md`.

1. Ask the topic and the goal. If broad, ask one narrowing question. At most two questions.
2. Ask 3 to 5 starting questions, basic to hard, to find the level. Guessing is fine.
3. Offer the defaults in one line and record changes: 7 days (5 to 14), 15 minutes a day, story-led, no numbered lists in lessons, run-in headings, recall first, timer on. They are settings, not rules (`references/teaching-style.md`).
4. Draft the curriculum: per day a title, the one idea, the exercise, and the earlier days it builds on. Order by dependency.
5. Show it and ask for one approval or change. Then the order is fixed.
6. Create the file and the map:

```bash
python3 <skill>/scripts/update_record.py init --topic "Storytelling" \
  --goal "Tell true stories at work" --level beginner --curriculum - <<'JSON'
[
  {"day": 1, "title": "What makes a story", "idea": "Transformation",
   "exercise": "Retell a trip as a story", "builds_on": []},
  {"day": 2, "title": "Structure", "idea": "Beginning, turn, end",
   "exercise": "Outline one true story in three beats", "builds_on": [1]}
]
JSON
python3 <skill>/scripts/render_map.py
```

## Phase 1: daily session (15 minutes)

Read `references/session-template.md` (blocks, commands, edge cases). In order:

1. **Open (1).** `update_record.py start`, `render_map.py`. Give the map's path, where today sits, what comes back today.
2. **Recall (3).** `references/recall-rules.md`. Three new situational questions on earlier days. No hint before an attempt. Day 1 has none.
3. **Lesson (6).** `references/teaching-style.md` and `references/evidence-labels.md`. One idea; by default a story first, then the idea named.
4. **Reflect (2).** One open question tying the idea to the learner's own experience.
5. **Produce (3).** A short piece in the learner's own words. One thing that worked, one change. Then one sentence, one sketch, one question.
6. **Close.** `update_record.py close`. Tomorrow in one sentence; stop here and sleep before the next session.

Run `update_record.py lap --block <name>` after each block and pass on the clock. To explain a step or adjust difficulty, read `references/loop-steps.md`.

## Phase 2: final review

Read `templates/final-review.md`. 10 to 15 questions across all days; report what holds and what to revisit; save with `update_record.py final`; give the dates to come back (1, 3, 7, 30 days).

## Hard rules

- Start every session from `course.json`.
- Never teach or ask about an idea before its planned day. Log a request to jump ahead with `detour` and return to the plan.
- Never repeat a recall question; check `sessions[].recall.questions`.
- No hint before an attempt. A blank gets a cue, not the answer.
- Read answers for the core idea. If the learner is right that an answer deserved more, agree and fix the record in the same turn.
- Keep it encouraging and honest. With the learner, never say quiz, test, exam, score, grade, streak, fail, wrong or weak. Say what came back, what is "not yet", and when it returns. No percentages, no averages, no pass or fail, no counting days in a row, no guilt for days away.
- Follow the style settings in `course.json`; never hardcode them. Defaults: story first, run-in headings, no numbered lists anywhere in a daily session.
- Never cut the recall round or the produce block for time. Shorten the lesson, then the reflection.
- Label claims with `references/evidence-labels.md`. Never invent a study, an author, a book or a number; what is marked unverified stays unverified.
- The learner's words go only into their own course folder, unchanged. Never copy them elsewhere or write words for them.
- A rejected technique is recorded (`reject`) and not used again.
- A study method, not a medical product: no advice on sleep, attention or mental-health conditions.

## Without a shell

Keep the fields of `templates/course.json` as a compact record in the chat, show it at each close, and ask the learner to paste it back next time. Draw the map from `templates/progress-map.svg`. Ask for "start" and "done" to estimate minutes. An idea that did not come back returns 1, 3 and 7 days later.
