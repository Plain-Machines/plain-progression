# Session template

Read this at the start of every daily session. It holds the script for the six blocks with their timings, the commands that keep the record, the timer rules, the course file fields, and what to do in every edge case.

`<scripts>` below means the `scripts/` folder of this skill. Run the commands from the learner's working folder, the one that holds `progression-loop/`.

## Before the session

1. Find the course: `progression-loop/<topic-slug>/course.json` in the working folder. If there is more than one course, ask which one.
2. Start from the file, not from chat memory: `python3 <scripts>/update_record.py start`. It prints the day, sessions done, the streak, the average quiz score, total minutes, the weak spots with their due dates, any gap since the last session, and it starts the clock.
3. Read `settings` and follow them (see `teaching-style.md`).

## The six blocks (15 minutes)

| Block | Minutes | What happens |
| --- | --- | --- |
| Open | 1 | Show the progress map and the track record: day number, streak, weak spots from earlier quizzes. Start the session clock. |
| Quiz | 3 | Quiz on earlier material, mixed from prior days, retrieval before any hint. Day 1 has no quiz; it opens with the diagnostic result instead. |
| Lesson | 6 | One idea, taught through a story first, then the idea named. |
| Reflect | 2 | One open question that links the idea to something the learner already knows (their own example, not the teacher's). |
| Produce | 3 | A small output: 3 to 5 sentences, a sketch, an explanation in their own words. Feedback names one thing that worked and one change. |
| Close | | Update the course file: score, weak spots, answers worth keeping, next day's quiz seeds. Preview tomorrow in one sentence. |

If `minutes_per_day` is not 15, the blocks keep these proportions.

### Open (1 minute)

Ask for 15 undistracted minutes (Step 1). Draw the map: `python3 <scripts>/render_map.py` writes `progress-map.svg` and `progress-map.html` into the course folder; show it or give the path of `progress-map.html` so the learner can open it, and say in one or two sentences where today's idea sits among the others (Step 2). Give the track record in one line: day N of total, streak, average quiz score, weak spots due today. Then `python3 <scripts>/update_record.py lap --block open`.

If the `start` output reports a gap of more than a day, open with a short quick-fire review of the last taught day before the quiz.

### Quiz (3 minutes)

Read `quiz-rules.md`. Three new situational questions on earlier days and due weak spots, no hints before an attempt, grade the core. Save the result, the questions asked and the misses:

```bash
python3 <scripts>/update_record.py quiz --asked 3 --score 2.5 \
  --question "the first question as asked" --question "the second" --question "the third" \
  --missed "1:log vs story" --correct "an earlier weak spot answered correctly"
python3 <scripts>/update_record.py lap --block quiz
```

Tell the learner the one thing to carry into today's lesson. On day 1, give the diagnostic result instead and go straight to the lesson.

### Lesson (6 minutes)

Read `teaching-style.md` and `evidence-labels.md`. Teach the one idea on today's curriculum line: story first, then the idea named, then how it works and where it breaks (Steps 4 and 6). About 500 to 700 words. Tag any claim that is not well supported in one short line at the end. Then `lap --block lesson`.

### Reflect (2 minutes)

One open question that ties the idea to the learner's own experience: a personal, sensory or emotional tie, or something they generate (Step 5). Ask for their example before offering one. Wait for the answer. Then `lap --block reflect`.

### Produce (3 minutes)

A small output in the learner's own words: 3 to 5 sentences, a sketch described in words, or an explanation to an imaginary student who has never seen the idea (Step 7). Use the exercise on today's curriculum line. Give feedback that names one thing that worked and one change. Then ask for the compression (Step 8): one sentence, one sketch, one question. Then `lap --block produce`.

### Close

Save the learner's work exactly as they wrote it. Pass it as JSON on stdin so quotes and line breaks survive:

```bash
python3 <scripts>/update_record.py close --data - <<'JSON'
{
  "reflection": "the learner's reflection, in their words",
  "output": "the learner's exercise text",
  "feedback": "one thing that worked, one change",
  "compression": {"sentence": "...", "sketch": "...", "question": "..."},
  "quiz_seeds": ["an idea or contrast from today worth quizzing later"]
}
JSON
```

Then tell the learner three things, briefly: the minutes used and the updated record; tomorrow's idea in one sentence; and to stop here and sleep before the next session, with no new learning right after (Step 9). If that was the last day, offer the final quiz (`../templates/final-exam.md`).

## Timer

A chat cannot tick by itself, so the timer is built from timestamps, not a live countdown.

**With a shell.** `update_record.py start` records the session start time, and `lap --block <name>` records a lap when each block ends and prints the elapsed time and what is left, for example "Quiz done at 3:40. Lesson now, aim to finish by 10:00." Pass that on to the learner at each block boundary. `close` stores `minutes_used`.

**Without a shell.** Give each block a budget and a size guide (a lesson of about 500 to 700 words, a quiz of three questions, a produce block of 3 to 5 sentences) and ask the learner to say "start" and "done" for the session, then estimate minutes from their own report.

**If time runs over.** Never cut the quiz or the produce block, since those are where learning happens. Shorten the lesson, then the reflection, and carry any unfinished teaching to the next day's opener. If the learner runs under, do not add content; offer a quick-fire review round instead.

**Timer is a setting.** Learners who find it stressful can turn the clock off at setup (`timer: false`); the block order stays. With the timer off, do not mention the clock, and close with `--minutes N` only if the learner reports a time.

## Commands

| Command | When |
| --- | --- |
| `update_record.py init --topic T --goal G --level L --curriculum FILE` | Setup, after the curriculum is approved. Style flags: `--minutes N`, `--style concept-first`, `--numbered-lists`, `--no-run-in-headings`, `--no-quiz-first`, `--no-timer`. |
| `update_record.py start` | Start or resume the next planned day; starts the clock. Refuses a day ahead of the plan. |
| `update_record.py lap --block open\|quiz\|lesson\|reflect\|produce` | End of each block. |
| `update_record.py quiz --asked N --score X [--missed "DAY:idea"] [--unasked "DAY:idea"] [--correct "idea"] [--question "..."]` | After grading. |
| `update_record.py weak add\|review\|list [--idea I] [--day N] [--result correct\|missed]` | Weak spots outside a quiz, for example a miss in the final or a quick-fire round. |
| `update_record.py close --data -` | End of the session. |
| `update_record.py status [--json]` | The track record at any time. |
| `update_record.py skip --day N` | The learner chooses to skip a lesson day. |
| `update_record.py detour --topic T --note N` | A pause for another topic, or a request to jump ahead. |
| `update_record.py reject --technique T` | The learner rejects a technique. |
| `update_record.py set key=value` | Change a setting. |
| `update_record.py final --data -` | Save the final quiz and set the review plan. |
| `render_map.py` | Draw the map (at curriculum approval and at every open). |

Every command takes `--course PATH` when there is more than one course.

## The course file

One JSON file per course and learner holds everything needed to resume, draw the map and grade the final. Read it at the start of each session and write it at the close. The learner can open it, edit it or keep it in their own repo.

| Field | Holds |
| --- | --- |
| `topic`, `slug`, `goal`, `level_at_start` | What is being learned, the folder name, why, and the level the diagnostic gave |
| `settings` | `days`, `minutes_per_day`, `teaching_style`, `numbered_lists_in_lessons`, `run_in_headings`, `quiz_first`, `timer`, `rejected_techniques` |
| `curriculum[]` | One entry per day: `day`, `title`, `idea`, `exercise`, and `builds_on` (the earlier days it depends on) |
| `sessions[]` | One entry per day started: `day`, `date`, `status`, `started_at`, `laps`, `minutes_used`, `quiz` (`asked`, `score`, `missed`, `questions`), `reflection`, `output`, `feedback`, `compression`, `quiz_seeds` |
| `weak_spots[]` | `idea`, `day`, `first_missed`, `due` (dates), `last_result` (`missed`, `correct`, `unasked`) |
| `detours[]` | `topic`, `after_day`, `note` |
| `final` | `null` until the final quiz: then `date`, `asked`, `score`, `by_day`, `strongest`, `weakest`, `review_plan` |

**Rules for the file.** `status` is one of `planned`, `in_progress`, `done`, `skipped`. A missed idea is added to `weak_spots` with review dates at 1, 3 and 7 days; a correct answer on a due review pushes the next date out, a miss resets it. Quiz scores allow halves, since partial credit is part of the method. Never store anything the learner did not say or produce: the learner's fields hold their words unchanged, and the only text of yours in the file is the curriculum, the quiz questions and the feedback you gave. The streak and the map are computed from `sessions`, not stored.

**What the track record shows the learner.** Day number out of total, sessions done, streak, average quiz score, the weak-spot list with due dates, and total minutes. The progress map draws the same data.

**Privacy.** The course file holds the learner's own words. Keep it local to their folder, never send it elsewhere, never copy the learner's words into any other file, and do not put in it anything sensitive they did not choose to share (health, finances, or similar).

## Edge cases

| Situation | What to do |
| --- | --- |
| Learner skips days | Resume at the next planned day. Open with a short quick-fire review of the last taught day, since gaps weaken recall. Do not compress or drop lessons. Days away from the course only break the streak; if the learner chooses to skip a lesson day itself, mark it `skipped` (`skip --day N`). |
| Learner asks to pause for another topic | Log it under `detours`, serve the request briefly (or start a separate course file), then offer to resume with the progress map. |
| Learner wants to jump ahead | Note it under `detours`, answer a short question, and return to the planned day. Teaching a later idea first breaks the quiz order. |
| Quiz only partly answered | Grade what was answered, keep the rest in `weak_spots` as unasked, and ask the missing items at the next session's quiz. |
| Learner says a question was already asked | Check `sessions`, apologize once, and replace it with a new one. |
| Learner disputes a grade | Re-read the answer against the core idea. Concede and fix the score if right; explain once if not. |
| Learner rejects a technique | Record it under `settings.rejected_techniques` (`reject --technique`), stop using it, and say plainly when it still fits (the memory palace suits exact sequences, not meaning). Do not push it. |
| Learner finishes early or is bored | Raise the dose: a harder transfer question or a case with fewer hints (see Calibrating the challenge in `loop-steps.md`). |
| Learner is lost or frustrated | Lower the dose: more scaffolding, a smaller step, an example first. Check the signals table in `loop-steps.md`. |
| Topic is a skill (motor, writing, sight-reading) | Add deliberate practice: targeted reps with feedback, spaced across days. Quiz on technique, not only on facts. See `memory-types.md`. |
| Topic is new to the learner | Spend the first session on a map of the territory and a small win before depth. |
| Memory-heavy topic (names, vocabulary, routes) | Use spaced retrieval and meaning-based hooks. Offer, but do not require, mnemonics such as chaining or palaces, and say which kind of material they suit. |
| Final quiz skipped | Offer it again at the next return; the course stays open. |
| Learner asks "is this proven?" | Give the claim's label from `evidence-labels.md` and the reason. |
| Session interrupted | `start` resumes the day in progress and keeps its clock. Pick up at the block that was not finished. |
| Learner corrects an error of yours | Fix it in the same turn, say what changed, and update the course file if it matters later. |
| No shell available | Keep the course state in the chat as a compact record (the same fields as `course.json`), show it at the close, and ask the learner to paste it back at the next session. Draw the map inline from `../templates/progress-map.svg`. |
