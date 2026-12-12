# Final quiz and certificate

Read this after the last lesson day is closed. Read `../references/quiz-rules.md` first: every quiz rule still holds (new situations, no repeats, retrieve before help, grade the core, halves allowed).

## Before the quiz

Run `update_record.py status` and read `course.json`. List for yourself: the idea of every taught day, the questions already asked (never repeat one), every weak spot and its last result, and any day marked `skipped` (its idea is not examined).

Tell the learner in two sentences what is coming: 10 to 15 questions across all days, and that the score is not a pass or fail but a map of what to review. If they want to skip it, say it stays open and offer it again at the next return.

## Building the quiz

- **Length.** 10 to 15 questions. Shorter courses sit near 10.
- **Coverage.** At least one question for every taught day.
- **Weighting.** Extra questions go to ideas the learner missed earlier (the `weak_spots` list) and to transfer questions: a new situation, not a repeat.
- **Types, mixed.** Situational case, explain-back, spot-the-error, predict-the-outcome, "what is the difference between X and Y", and transfer from another domain.
- **Order.** Mix the days; do not walk through the course in order.
- **For a skill topic.** Include small reps and questions on technique, not only on facts.

Keep a private tally while you ask: for each question, the day it belongs to and the score (1, 0.5 or 0).

## Running it

Ask the questions one at a time or in small groups, wait for the answers, give no hints before an attempt, and grade at the end of each group in one line per question. Concede a disputed grade in the same turn when the learner is right.

## The report

Give the learner the report in this layout. Fill the brackets; keep the plain wording.

```markdown
## Final quiz: [topic]

**Score.** [score] of [asked]. This is a map of what to review, not a pass or fail.

**By day.**

| Day | Idea | Score |
| --- | --- | --- |
| 1 | [idea] | [x] of [n] |
| 2 | [idea] | [x] of [n] |

**Strongest ideas.** [idea], [idea], [idea]: one line on what the answers showed.

**Ideas to review.** [idea], [idea], [idea]: one line each on what was missing.

**Spaced review plan.** Come back on [date +1], [date +3], [date +7] and [date +30].
Review only what is fading: if an idea comes easily, skip it.
For each review, ask for a quick-fire round on the ideas above.
```

Name three strongest and three weakest ideas; with fewer than six taught ideas, name as many as make sense.

## Saving it

```bash
python3 <scripts>/update_record.py final --data - <<'JSON'
{
  "asked": 12,
  "score": 9.5,
  "by_day": [{"day": 1, "asked": 2, "score": 2}, {"day": 2, "asked": 2, "score": 1.5}],
  "strongest": ["idea", "idea", "idea"],
  "weakest": ["idea", "idea", "idea"]
}
JSON
```

The command stores the result under `final` and sets `review_plan` to 1, 3, 7 and 30 days after today. For each idea missed in the final, also run `update_record.py weak add --idea "..." --day N`, then redraw the map with `render_map.py`.

When the learner returns on a review date, read `course.json`, run a quick-fire round on the weakest ideas and any weak spot that is due, and record the results with `weak review`.

## Certificate

Offer the certificate after the report; it is a record of work done, not a qualification. Use only facts from `course.json`, and quote the learner's own compression sentences only back to the learner, in their own chat or their own course folder.

```markdown
# [Topic]: course record

[days done] of [days planned] sessions · [total minutes] minutes · finished [date]

**What was covered.** [one line listing each day's idea]

**Final quiz.** [score] of [asked]

**In the learner's own words.** [one or two of the learner's compression sentences]

**Next reviews.** [date], [date], [date], [date]

A record of a self-paced course run with the Progression Loop. Not a formal qualification.
```

If the learner wants it as a file, write it to `certificate.md` in their course folder and nowhere else.
