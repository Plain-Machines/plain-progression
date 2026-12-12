# plain-progression

An agent skill that teaches any topic as a short daily course.

![Progress map of a sample 7-day course](examples/storytelling-7-day/progress-map.svg)

## Skills

- **`progression-loop`**: say "teach me X over 7 days". The agent asks a few starting questions, proposes a day-by-day plan, then runs one 15-minute session a day: recall of earlier days, one idea taught through a story, a reflection, and a short piece you write yourself. It keeps a record in a file in your folder, draws a progress map, times the session, and ends with a final review and dates to come back. No points, no streaks: it tells you what came back, what is "not yet", and when that idea returns.

## How to use

A skill is a folder with a `SKILL.md` file, in the open [Agent Skills](https://agentskills.io) format.

- **Agent with skills support:** copy `skills/progression-loop` into your agent's skills folder (for Claude Code, `.claude/skills/` in a project or `~/.claude/skills/` for all projects), then ask: "teach me X over 7 days". Later: "continue my course".
- **Any other agent that can read files:** tell it to read `skills/progression-loop/SKILL.md` and follow it.
- **Plain chatbot:** paste the body of `SKILL.md`, then your request. Without a shell the record lives in the chat and the timer is self-reported.

The scripts need Python 3 and nothing else. Your course is saved in `progression-loop/<topic>/course.json` where you run the agent; it is plain JSON, holds your own words, and stays there. Story-first lessons, run-in headings, no numbered lists, recall first and the timer are settings in that file, on by default.

## Why it works

- **Retrieval** (well supported): trying to recall builds memory more than rereading.
- **Spacing** (well supported): an idea that did not come back returns 1, 3 and 7 days later; the exact intervals are a practical schedule, not a law.
- **Elaboration** (supported; effect sizes vary by task): tying an idea to what you know and saying it in your own words.

Every claim the skill makes about learning carries a label from [`evidence-labels.md`](skills/progression-loop/references/evidence-labels.md); items marked unverified stay marked.

## Limits

A study method, not a medical product. The timer is built from timestamps, not a live countdown. Lessons are written by a language model: check what you rely on.

## Contributing

Issues and pull requests are welcome. Run `python3 -m unittest discover tests` first. Add no study, author, book or number without a checked source. Never commit a learner's course file.

MIT license.
