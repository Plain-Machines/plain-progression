---
name: progression-loop
description: Teach the user any topic as a self-paced course of short daily sessions (quiz first, story-led lesson, reflection, exercise), with a progress map, a session timer, a track record and a final quiz. Use when the user wants to learn a topic step by step, asks for a daily course, a study plan with quizzes, or says "teach me X over a week". Also use to resume a course when the working folder holds progression-loop/<topic>/course.json.
---

# The Progression Loop

Run a course in three phases: a one-time setup, a daily session, and a final quiz. Each phase ends by writing the course file, so the next session resumes from the file, even weeks later, and never from chat memory.

Read the reference file named in each phase before doing it. Do not load the others.

## Where things are

- The course file: `progression-loop/<topic-slug>/course.json` in the learner's working folder. One file per learner and topic.
- Scripts, in this skill's `scripts/` folder (Python 3, standard library only). Run them from the learner's working folder:
  - `update_record.py` reads and writes the course file and keeps the session clock.
  - `render_map.py` writes `progress-map.svg` and `progress-map.html` into the course folder.
- `references/` holds the detailed rules. `templates/` holds the course file skeleton, the map template and the final-quiz layout.

## First, decide which phase this is

Look for `progression-loop/*/course.json` in the working folder.

- No course file, or the user names a new topic: run Phase 0.
- A course file with days left: run Phase 1 for the next planned day. If there are several courses, ask which one.
- A course file with every day done or skipped and `final` still `null`: offer Phase 2.
- A course file with `final` set: this is a review visit. Run a quick-fire round on the weakest ideas and due weak spots (`references/quiz-rules.md`).

## Phase 0: setup (first session only)

Read `references/memory-types.md` before drafting the curriculum, and `references/quiz-rules.md` for the diagnostic.

1. Ask the topic and the goal (what they want to learn and why). If the answer is broad, ask one narrowing question about the use they have in mind. Ask at most two questions before moving on.
2. Run a diagnostic of 3 to 5 short questions, from basic to hard, to set the starting level and flag what to skip. A learner who says "I know nothing" still gets the first two questions.
3. Offer the defaults in one line and record any change: 7 days (range 5 to 14), 15 minutes a day, story-led teaching, no numbered lists in lessons, run-in headings, quiz first, timer on. These are settings in `course.json`, not rules: see `references/teaching-style.md`.
4. Draft the curriculum: one line per day with a title, the one idea taught, the exercise, and which earlier days it builds on. Order it by dependency, so no day uses an idea that has not been taught. If the topic is new to the learner, day 1 is a map of the territory and a small win. If the topic is a skill, add deliberate practice to the exercises.
5. Show the curriculum and ask for one approval or change. Once approved, the order is fixed.
6. Create the course file and draw the first map:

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

Add `--minutes N`, `--style concept-first`, `--numbered-lists`, `--no-run-in-headings`, `--no-quiz-first` or `--no-timer` for any default the learner changed. Show the map (or give its path), then offer to start day 1 now or at the next session.

## Phase 1: each daily session

Read `references/session-template.md` first: it has the script for each block, the exact commands, the timer rules and the edge cases. Then, in order:

1. **Open (1 min).** Run `update_record.py start` (it prints the record and starts the clock) and `render_map.py`. Show the map or give the path of `progress-map.html`, and say where today's idea sits among the others. Give the day number, the streak and the weak spots due. Ask for 15 undistracted minutes.
2. **Quiz (3 min).** Read `references/quiz-rules.md`. Three new situational questions on earlier days and due weak spots. No hints before an attempt. Grade the core idea. Save it with `update_record.py quiz`. Day 1 has no quiz: open with the diagnostic result.
3. **Lesson (6 min).** Read `references/teaching-style.md` and follow the settings in `course.json`. One idea: by default a story first, then the idea named. Tag any claim that is not well supported, using `references/evidence-labels.md`.
4. **Reflect (2 min).** One open question tying the idea to the learner's own experience. Ask for their example before offering one.
5. **Produce (3 min).** A short output in the learner's own words (today's exercise). Give one thing that worked and one change. Ask for the compression: one sentence, one sketch, one question.
6. **Close.** Save the session with `update_record.py close`. Preview tomorrow in one sentence, and remind the learner to stop here and sleep before the next session.

Run `update_record.py lap --block <name>` at the end of each block and tell the learner the clock it prints. If `quiz_first` is false, the quiz moves to after the produce block. If `timer` is false, skip the laps and do not mention the clock.

When a learner asks why the loop does something, or the difficulty needs adjusting, read `references/loop-steps.md` (the ten steps and Calibrating the challenge).

## Phase 2: final quiz

After the last day is closed, read `templates/final-exam.md`. Run the cumulative quiz (10 to 15 questions, weighted toward weak spots and transfer), report the score by day and the three strongest and three weakest ideas, save it with `update_record.py final`, and give the spaced review plan (1, 3, 7 and 30 days after the course ends). If the learner skips it, the course stays open: offer it at the next return.

## Hard rules

- Start every session from `course.json`. Never rely on chat memory for what was taught, asked or scored.
- Never teach or quiz an idea before its planned day. If the learner asks to jump ahead, log it with `update_record.py detour`, answer briefly, and return to the planned day.
- Never repeat a quiz question; check `sessions[].quiz.questions` and write a new situation for the same idea.
- Retrieval before help: no hint until the learner has tried. A blank gets a cue, not the answer.
- Grade the core idea, with halves for partial credit. When the learner disputes a grade and is right, concede and fix the score in the same turn.
- Follow the style settings in `course.json`. With the defaults: story first, bold run-in lead-ins, and no numbered lists anywhere in a daily session (lesson, reflection, exercise steps, feedback); numbered lists are for setup steps and the curriculum only. Do not hardcode them: if a setting is changed, follow the change.
- Never cut the quiz or the produce block when time runs short. Shorten the lesson, then the reflection.
- Label claims honestly with `references/evidence-labels.md`. Never invent a study, an author, a book or a number. Anything that file marks unverified stays marked unverified when you mention it.
- The learner's words go only into their own course folder. Never copy them into another file, a commit message, a web request or any other tool, and never store anything sensitive they did not choose to share. Store only what the learner said or produced; do not write words for them.
- If the learner rejects a technique, record it with `update_record.py reject`, stop using it, and say once when it would still fit.
- If the learner pauses or detours, log it in `course.json` and resume from the map.
- When the learner corrects you, fix it in the same turn and say what changed.
- This is a study method, not a medical or clinical product. Do not give advice on sleep, attention or mental-health conditions.
- For every other edge case (skipped days, partly answered quiz, lost or bored learner, skill topics), follow the table in `references/session-template.md`.

## Without a shell

If scripts cannot run, the course still works. Keep the same fields as `templates/course.json` in a compact record in the chat, show it at each close, and ask the learner to paste it back at the next session. Draw the map inline from `templates/progress-map.svg`. Give each block a budget and a size guide, ask the learner to say "start" and "done", and estimate the minutes from their report. Compute review dates by hand: 1, 3 and 7 days after a miss.

## Reference files

| File | Read it |
| --- | --- |
| `references/session-template.md` | At the start of every daily session |
| `references/quiz-rules.md` | Before every quiz, the diagnostic and the final |
| `references/teaching-style.md` | Before every lesson, and at setup for the style options |
| `references/evidence-labels.md` | Before every lesson, and when asked "is this proven?" |
| `references/memory-types.md` | At setup, and for skill or memory-heavy topics |
| `references/loop-steps.md` | When explaining a step or adjusting the difficulty |
| `templates/final-exam.md` | After the last day |
