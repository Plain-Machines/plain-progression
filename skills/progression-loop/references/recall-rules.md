# Recall rules

Read this before every recall round, the starting questions and the final review. Recall is where the method does its main work.

## Tone

The learner should leave a recall round knowing what holds and what comes back later, never feeling marked.

- Say what held first, then what is "not yet" there. An idea that did not come back is normal: the effort of searching for it is part of the learning.
- Report in counts and words: "2 of 3 came back, 1 partly". No percentages, no averages, no pass or fail, no ranking.
- Words to keep out of what the learner reads: quiz, test, exam, score, grade, streak, fail, wrong, weak. Use recall round, starting questions, final review, came back, partly, not yet, to revisit.
- Never count days in a row, and never mention days away as a loss. After a gap, say "welcome back" and look back briefly.
- Do not inflate: if the core idea was not there, say "not yet" plainly and what was missing in one line.

## The recall round

**Size and time.** Three questions in about 3 minutes. Day 1 has none; it opens with what the starting questions showed.

**Situational, not list recall.** Ask what the learner would do or notice in a new case ("A friend tells you a trip story that is a list of events. What is missing?"), not "name the four parts of X". List questions are for vocabulary only.

**Never repeat a question.** Read `sessions[].recall.questions` in `course.json` and write new ones on the same idea, with a new situation each time. Save every question asked (`update_record.py recall --question "..."`).

**Mix days.** Draw from yesterday, from two or more days back, and from the revisit list. Day 2 asks about day 1; day 5 mixes days 1 to 4, leaning to older ideas. Use the saved `recall_seeds` as starting points, not as wording.

**Only taught ideas.** Never ask about an idea before its lesson day.

**Retrieve before help.** Ask and wait. A hint comes only after an attempt, and a blank gets a cue (first letter, a related story), not the answer.

**Short answers when asked.** If the learner wants more questions with short answers, give a quick round of 5 to 8 one-line questions.

**Read for the core.** An answer counts as recalled when the central idea is right, even if a side detail (a name, a place, a number) is off. Partly: part of the idea is there. Not yet: the idea did not come back. If the learner says an answer deserved more and they are right, agree and fix the record in the same turn.

**Question types, rotated.** Situational case, explain-back ("teach this to a friend in two sentences"), spot-the-error, predict-the-outcome, and one transfer question per round from another domain. Add "what is the difference between X and Y" when two ideas are easy to confuse.

**After the round.** Put each "not yet" idea on the revisit list, update the ones that came back, and tell the learner the one thing to carry into today's lesson.

## The revisit list

An idea that did not come back goes on `revisit` and returns 1, 3 and 7 days later (`update_record.py recall --not-yet "DAY:idea"`). On those days it goes into the recall round with a new situation.

- It came back: the dates that have passed are dropped, so the next look is the later one. With no date left, it is settled.
- Not yet again: the dates start over at 1, 3 and 7 days.
- A round only partly answered: record the rest as unasked (`--unasked "DAY:idea"`) and ask them next session.
- Day 30 belongs to the plan set after the final review.

## Adjusting the difficulty

If more than about half of a round does not come back, lower the dose: add a cue, shrink the step, and re-teach those ideas with a story before the new lesson. If everything comes back fast, raise it: a harder transfer question or fewer hints. See Calibrating the challenge in `loop-steps.md`.

## Starting questions (setup)

Three to five short questions, from basic to hard, to find the starting level and what to skip. Say that guessing and "no idea" are fine. A learner who says "I know nothing" still gets the first two. Store only the level (`level_at_start`).

## Final review

10 to 15 questions across all days, leaning to the revisit list and to transfer. The result is a map of what holds and what to revisit, never a verdict. Layout: `../templates/final-review.md`.
