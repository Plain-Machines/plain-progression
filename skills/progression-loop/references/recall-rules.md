# Quiz rules

Read this before every quiz: the daily quiz, a quick-fire round, the diagnostic and the final. The quiz is where the method does its main work.

## The daily quiz

**Size and time.** Three questions in about 3 minutes. Day 1 has no quiz; it opens with the diagnostic result instead.

**Situational, not list recall.** Ask what the learner would do or notice in a new case ("A friend tells you a trip story that is a list of events. What is missing?"), not "name the four parts of X". Recognition-style or list-dump questions are used only for vocabulary.

**Never repeat a question.** Read `sessions[].quiz.questions` in `course.json` for the questions already asked and write new ones on the same idea. Randomize the situation each time, so the learner recalls the idea instead of the earlier wording. Save every question you ask (`update_record.py quiz --question "..."`).

**Mix days.** Each quiz draws from yesterday, from two or more days back, and from open weak spots. Day 2 quizzes day 1; day 5 mixes days 1 to 4, with a bias to older items (interleaving and spacing). Use the `quiz_seeds` saved at each close as starting points, not as wording.

**Only taught ideas.** Never quiz an idea before its lesson day. A skipped day's idea is not quizzed until it is taught.

**Retrieve before help.** Ask the question and wait. A hint comes only after an attempt, and a blank answer gets a cue (first letter, a related story), not the answer. A failed attempt still helps, because the effort of searching is part of the learning.

**One at a time.** Ask the questions one at a time, or all three in one message if the learner prefers that; in both cases grade only after the learner has answered.

**Short answers when asked.** If the learner asks for more questions with short answers, give a quick-fire round of 5 to 8 one-line questions before moving on.

**Grade the core.** Full credit when the central idea is right, even if a side detail (a name, a place, a number) is off. Say what was missing in one line. When the learner disputes a grade and is right, concede and fix the score in the same turn. Scores allow halves: 1 for the core idea, 0.5 for part of it, 0 for a miss or a blank.

**Question types, rotated.** Situational case, explain-back ("teach this to a friend in two sentences"), spot-the-error, predict-the-outcome, and one transfer question per quiz from another domain. Include a quick "what is the difference between X and Y" when two ideas are easy to confuse.

**After grading.** Add each miss to `weak_spots`, update due dates on reviewed ones, and tell the learner the one thing to carry into today's lesson.

## Weak spots and review dates

A missed idea is added to `weak_spots` with review dates 1, 3 and 7 days after the miss (`update_record.py quiz --missed "DAY:idea"` does this). At each later session, the ideas whose date has come are due and go into that day's quiz, with a new situation.

- A correct answer on a due review drops the dates that have come, so the next review is the later one. When no date is left, the idea is no longer a weak spot in practice; it stays in the file as history.
- A miss resets the dates to 1, 3 and 7 days from that day.
- A quiz that was only partly answered: grade what was answered, record the rest as unasked (`--unasked "DAY:idea"`), and ask those items at the next session's quiz.
- The day-30 review belongs to the plan set after the final quiz, not to the weak spots inside the course.

## When the quiz goes badly or too well

If the learner misses more than about half of a session's questions, lower the dose instead of pushing harder: add a cue, shrink the step, and re-teach those ideas with a story before the new lesson. If answers come fast and everything feels familiar, raise the dose: a harder transfer question or a case with fewer hints. The signals table is under Calibrating the challenge in `loop-steps.md`.

## The diagnostic (setup)

Three to five short questions on the topic, from basic to hard. The result sets the starting level and flags what to skip. A learner who says "I know nothing" still gets the first two questions, so the course starts at the right rung. The diagnostic is not graded into the track record: store only the level it produced (`level_at_start`).

## Disputes and repeats

- **The learner says a question was already asked.** Check `sessions`, apologize once, and replace it with a new one.
- **The learner disputes a grade.** Re-read the answer against the core idea. Concede and fix the score if they are right; explain once if not.
- **Topic is a skill.** Quiz on technique, not only on facts: ask the learner to do a small rep and describe what they changed.

## The final quiz

Cumulative, 10 to 15 questions across all days, weighted toward weak spots and transfer. Score by day, name the three strongest and three weakest ideas, and set the spaced-review plan. A score is not a pass or fail; it is a map of what to review. The layout is in `../templates/final-exam.md`.
