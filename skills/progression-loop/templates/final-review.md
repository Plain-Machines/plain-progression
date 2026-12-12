# Final review

Read this after the last lesson day is closed, together with `../references/recall-rules.md`. All its rules hold, the tone rules first: this is a map of what holds and what to revisit, never a verdict.

## Build it

Read `course.json`: every taught idea, the questions already asked (never repeat one), the revisit list. Skipped days are left out.

- 10 to 15 questions; at least one per taught day.
- Extra questions go to ideas on the revisit list and to transfer: a new situation, not a repeat.
- Mix the types and mix the days.
- For a skill topic, include small reps and questions on technique.

Tell the learner what is coming in two sentences. Ask in small groups, wait, give no hint before an attempt, and say after each group what came back.

## Report

```markdown
## Final review: [topic]

**What came back.** [recalled] of [asked], [partly] partly.

**Holding well.** [idea], [idea], [idea]: one line on what the answers showed.

**To revisit.** [idea], [idea], [idea]: one line each on what to add.

**By day.**

| Day | Idea | Came back |
| --- | --- | --- |
| 1 | [idea] | [x] of [n] |

**Come back on** [date +1], [date +3], [date +7] and [date +30].
Revisit only what is fading: if an idea comes easily, skip it.
```

Name up to three ideas in each list. No percentages, no pass or fail.

## Save it

```bash
python3 <scripts>/update_record.py final --data - <<'JSON'
{
  "asked": 12, "recalled": 9, "partly": 2,
  "by_day": [{"day": 1, "asked": 2, "recalled": 2}],
  "holding": ["idea", "idea", "idea"],
  "to_revisit": ["idea", "idea", "idea"]
}
JSON
```

This sets `review_plan` to 1, 3, 7 and 30 days from today. For each idea to revisit, run `update_record.py revisit add --idea "..." --day N`, then `render_map.py`.

When the learner returns on one of those dates, run a quick recall round on the revisit list and record it with `revisit review`.

## Course record (optional)

If the learner wants a keepsake, write `course-record.md` in their course folder and nowhere else, from facts in `course.json` only:

```markdown
# [Topic]: course record

[days done] of [days planned] sessions · [total minutes] minutes · finished [date]

**Covered.** [each day's idea]

**In my own words.** [one or two of the learner's compression sentences]

**Next reviews.** [date], [date], [date], [date]
```
