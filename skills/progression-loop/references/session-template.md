# Session template

Read this at the start of every daily session: the six blocks, the commands, the timer, the course file and the edge cases.

`<scripts>` is this skill's `scripts/` folder. Run commands from the learner's working folder (the one holding `progression-loop/`).

## The six blocks (15 minutes)

| Block | Minutes | What happens | Then run |
| --- | --- | --- | --- |
| Open | 1 | `update_record.py start`, `render_map.py`. Give the path of `progress-map.html`, say where today's idea sits among the others, and name the ideas coming back today. Ask for 15 undistracted minutes. | `lap --block open` |
| Recall | 3 | Three new situational questions on earlier days (`recall-rules.md`). Day 1 has none. | `recall ...`, `lap --block recall` |
| Lesson | 6 | Today's one idea, per `teaching-style.md` and the settings. About 500 to 700 words. Label any claim that is not well supported (`evidence-labels.md`). | `lap --block lesson` |
| Reflect | 2 | One open question tying the idea to the learner's own experience. Their example first. | `lap --block reflect` |
| Produce | 3 | Today's exercise: 3 to 5 sentences, a sketch, or an explanation in their own words. Feedback: one thing that worked, one change. Then the compression: one sentence, one sketch, one question. | `lap --block produce` |
| Close | | Save. Say tomorrow's idea in one sentence, and to stop here and sleep before the next session. | `close --data -` |

If `minutes_per_day` is not 15, keep these proportions. If `recall_first` is false, the recall round moves to after Produce. If `start` reports days away, open with a short look back at the last taught day.

```bash
python3 <scripts>/update_record.py recall --asked 3 --recalled 2 --partly 1 \
  --question "first question as asked" --question "second" --question "third" \
  --not-yet "1:log vs story" --held "an idea from the revisit list that came back"
```

```bash
python3 <scripts>/update_record.py close --data - <<'JSON'
{
  "reflection": "the learner's words, unchanged",
  "output": "the learner's exercise text, unchanged",
  "feedback": "one thing that worked, one change",
  "compression": {"sentence": "...", "sketch": "...", "question": "..."},
  "recall_seeds": ["an idea or contrast from today worth asking about later"]
}
JSON
```

## Timer

A chat cannot tick, so the timer is built from timestamps. `start` records the start, each `lap` prints the elapsed time and the target for the next block ("Recall done at 3:40. Lesson now, aim to finish by 10:00."), and `close` stores `minutes_used`. Pass the clock on in a few words.

**Running over.** Never cut the recall round or the produce block. Shorten the lesson, then the reflection, and carry unfinished teaching to tomorrow's opener. Running under: add no content; offer a quick recall round.

**Timer off** (`timer: false`): skip the laps, do not mention the clock, keep the block order.

## Commands

| Command | When |
| --- | --- |
| `init --topic T --goal G --level L --curriculum FILE` | After the curriculum is approved. Flags: `--minutes N`, `--style concept-first`, `--numbered-lists`, `--no-run-in-headings`, `--no-recall-first`, `--no-timer`. |
| `start` | Start or resume the next planned day. Refuses a day ahead of the plan. |
| `lap --block open\|recall\|lesson\|reflect\|produce` | End of each block. |
| `recall --asked N --recalled N [--partly N] [--not-yet "DAY:idea"] [--unasked "DAY:idea"] [--held "idea"] [--question "..."]` | After a recall round. |
| `revisit add\|review\|list [--idea I] [--day N] [--result recalled\|not_yet]` | The revisit list outside a round. |
| `close --data -` | End of the session. |
| `status [--json]` | The record at any time. |
| `skip --day N` / `detour --topic T --note N` / `reject --technique T` / `set key=value` | Edge cases below. |
| `final --data -` | Save the final review. |
| `render_map.py` | Draw the map. |

All are subcommands of `update_record.py` except the last. Add `--course PATH` when there is more than one course.

## The course file

| Field | Holds |
| --- | --- |
| `topic`, `slug`, `goal`, `level_at_start` | What, the folder name, why, the starting level |
| `settings` | `days`, `minutes_per_day`, `teaching_style`, `numbered_lists_in_lessons`, `run_in_headings`, `recall_first`, `timer`, `rejected_techniques` |
| `curriculum[]` | `day`, `title`, `idea`, `exercise`, `builds_on` |
| `sessions[]` | `day`, `date`, `status`, `started_at`, `laps`, `minutes_used`, `recall` (`asked`, `recalled`, `partly`, `not_yet`, `questions`), `reflection`, `output`, `feedback`, `compression`, `recall_seeds` |
| `revisit[]` | `idea`, `day`, `first_noted`, `due`, `last_result` (`not_yet`, `recalled`, `unasked`) |
| `detours[]` | `topic`, `after_day`, `note` |
| `final` | `null`, then `date`, `asked`, `recalled`, `partly`, `by_day`, `holding`, `to_revisit`, `review_plan` |

`status` is `planned`, `in_progress`, `done` or `skipped`. The learner's fields hold their words unchanged; never write words for them. The file stays in the learner's folder: never copy its contents anywhere else, and never put in it anything sensitive they did not choose to share.

## Edge cases

| Situation | What to do |
| --- | --- |
| Days away | Resume at the next planned day with a short look back at the last taught day. Never compress or drop lessons, and never treat the gap as a loss. `skip --day N` only if the learner chooses to skip a lesson. |
| Pause for another topic | `detour`, serve it briefly or start a second course, then offer to resume with the map. |
| Wants to jump ahead | `detour`, answer a short question, return to the planned day. |
| Recall round partly answered | Record what was answered, the rest as `--unasked`, and ask those next session. |
| "You already asked that" | Check `sessions`, apologize once, ask a new one. |
| Disagrees with how an answer was read | Re-read it against the core idea. Agree and fix the record if they are right; explain once if not. |
| Rejects a technique | `reject --technique`, stop using it, say once when it still fits (a memory palace suits exact sequences, not meaning). |
| Finishes early or bored | Raise the dose: a harder transfer question, fewer hints (`loop-steps.md`, Calibrating the challenge). |
| Lost or frustrated | Lower the dose: more scaffolding, a smaller step, an example first. |
| Topic is a skill | Add deliberate practice: targeted reps with feedback, spaced across days. Ask about technique too (`memory-types.md`). |
| Topic is new to the learner | Day 1 is a map of the territory and a small win. |
| Memory-heavy topic | Spaced recall and meaning-based hooks. Offer, never require, mnemonics. |
| Final review skipped | The course stays open; offer it at the next return. |
| "Is this proven?" | Give the label and the reason from `evidence-labels.md`. |
| Session interrupted | `start` resumes the day in progress and keeps its clock. |
| No shell | Keep the same fields as a compact record in the chat, show it at the close, ask the learner to paste it back next time. Draw the map from `../templates/progress-map.svg`. Ask for "start" and "done" to estimate minutes. |
