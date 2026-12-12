# plain-progression

A Claude Code skill that teaches any topic as a self-paced course of short daily sessions.

You say "teach me sourdough over 7 days". The skill asks what you want it for, runs a short diagnostic, proposes a day-by-day curriculum, and after you approve it runs one 15-minute session a day: a quiz on earlier days, one new idea taught through a story, a reflection, and a small exercise you write yourself. It keeps a track record in a file in your own folder, draws a progress map each day, times the session, and ends with a final quiz and a spaced review plan.

The method is called the Progression Loop. The skill lives in `skills/progression-loop/`.

![Progress map of a sample 7-day course: two days done, day 3 today, four upcoming, with arrows showing which idea builds on which](examples/storytelling-7-day/progress-map.svg)

## How a course runs

| Phase | When | What happens |
| --- | --- | --- |
| Setup | Once | Topic and goal (at most two questions), a diagnostic of 3 to 5 questions, the defaults, a curriculum you approve. The order is then fixed. |
| Daily session | Each day, about 15 minutes | Open with the progress map and your record (1 min). Quiz on earlier days (3). Lesson: one idea, story first (6). Reflect (2). Produce a short piece in your own words (3). Close: the record is saved. |
| Final quiz | After the last day | 10 to 15 questions across all days, a score by day, your strongest and weakest ideas, and review dates 1, 3, 7 and 30 days out. |

Every session starts from the course file, not from chat memory, so you can come back after a day or after a month.

## Why it works

The loop is built on three techniques. Each is named here with the evidence label the skill itself uses (the full table is in [`references/evidence-labels.md`](skills/progression-loop/references/evidence-labels.md)).

**Retrieval (well supported).** Trying to recall an idea, even when the try fails, builds memory more than rereading does; this is the testing effect. That is why every session opens with a quiz, why no hint comes before an attempt, and why questions are new situations instead of repeats.

**Spacing (well supported).** Reviewing just before you would forget makes the next forgetting slower. A missed idea comes back 1, 3 and 7 days later, and the final plan adds day 30. The exact intervals are a practical schedule, not a law.

**Elaboration (supported; the size of the effect varies by task).** Tying a new idea to what you already know, and producing it in your own words, gives it more ways back. The underlying effects (self-reference, generation, dual coding) are real findings. The "four hooks" the skill uses to prompt for them are a teaching framework, not a research model, and the skill says so.

The skill labels what it teaches as well supported, a theory, a teaching framework, or popular or unverified, and it is told never to invent a study, an author or a number. Some details in the method's source notes were never verified, and they stay marked that way: for example the author of a book cited for an extended list of memory hooks, and which book the popular "10,000-hours" remark came from.

## Install

You need [Claude Code](https://claude.com/claude-code) and Python 3 (standard library only; nothing to install).

For one project, copy the skill folder into that project's `.claude/skills/`:

```bash
git clone https://github.com/Plain-Machines/plain-progression.git
```

```bash
mkdir -p /path/to/your/project/.claude/skills
```

```bash
cp -r plain-progression/skills/progression-loop /path/to/your/project/.claude/skills/
```

For all your projects, copy it into `~/.claude/skills/` instead:

```bash
mkdir -p ~/.claude/skills
```

```bash
cp -r plain-progression/skills/progression-loop ~/.claude/skills/
```

Then start a new Claude Code session in the folder where you want your course to live and say:

```text
teach me <topic> over 7 days
```

To check the install, confirm that the first session runs setup, creates `progression-loop/<topic>/course.json` and draws the map, and that a second session ("continue my course") resumes from the file at the right day.

## A sample first session

This is a shortened record of a real run of the skill. The learner's lines are marked "You".

> **You:** teach me how sourdough bread works over 7 days
>
> **Claude:** Setting up your 7-day sourdough course. **Your goal.** Do you mainly want to understand the science, or do you also want to bake a loaf? **A quick diagnostic.** Answer in a line each; "no idea" is a valid answer. 1. What makes a sourdough loaf rise, given that no packaged yeast is added? ... **Defaults.** 7 days, 15 minutes a day, story-led lessons, a 3-question quiz at the start of each session, and a session timer on.
>
> **You:** Understand it and bake one loaf at the end. 1) wild yeast I think 2) no idea ... Defaults are fine.
>
> **Claude:** You start at beginner level and skip nothing. Here is the plan. *(a table of 7 days: title, the one idea, the exercise, what it builds on)* Approve this as is, or tell me one thing to change. Once you approve, the order is fixed.
>
> **You:** Approved. I will start day 1 tomorrow.
>
> **Claude:** Your course is created and the progress map is drawn. Everything is in `progression-loop/sourdough-bread/`: `course.json`, `progress-map.html`, `progress-map.svg`.

The next day, in a new session:

> **You:** start day 1
>
> **Claude:** **Sourdough bread: day 1 of 7.** No streak yet, no weak spots. The clock is running. Day 1 has no quiz, so we go straight to the lesson. **The prospectors.** In the late 1890s, tens of thousands of people hauled supplies into the Yukon ... **The idea, named.** Sourdough is a living culture doing fermentation, not a recipe. ... **Where it breaks.** ... **Evidence line.** The coat-pouch detail is a popular story; treat it as illustration. **Reflect.** What have you looked after or made that you could not rush?

The session goes on through the exercise and the close. The day after, "continue my sourdough course" opens day 2 with three new questions on day 1.

## Where your course lives

In the folder where you ran Claude Code:

```text
progression-loop/
└── <topic-slug>/
    ├── course.json          the track record: settings, curriculum, sessions, weak spots
    ├── progress-map.svg     redrawn at every session
    └── progress-map.html    the map plus the record as text
```

`course.json` is plain JSON. You can read it, edit it, or keep it in your own repo. It holds your own words (reflections, exercises), so the skill is told to keep it in that folder and never copy it anywhere else. A sample is in [`examples/storytelling-7-day/`](examples/storytelling-7-day/); its learner fields hold placeholder text.

The teaching style is a set of settings in that file, all on by default, and you can change any of them at setup or later:

| Setting | Default | Meaning |
| --- | --- | --- |
| `teaching_style` | `story-led` | Each lesson opens with a story, then names the idea. `concept-first` reverses that. |
| `numbered_lists_in_lessons` | `false` | Lessons are connected prose. |
| `run_in_headings` | `true` | Paragraphs open with a bold lead-in. |
| `quiz_first` | `true` | The quiz comes before the lesson. |
| `timer` | `true` | The session clock is on. |
| `days`, `minutes_per_day` | `7`, `15` | Course length (5 to 14 days) and session length. |

## What is in the repo

```text
plain-progression/
├── README.md
├── LICENSE
├── examples/
│   └── storytelling-7-day/        a sample course file and its map
├── tests/
│   └── test_scripts.py            tests for the two scripts
└── skills/
    └── progression-loop/
        ├── SKILL.md               the flow and the hard rules
        ├── references/
        │   ├── loop-steps.md          the ten steps: do, why, core techniques
        │   ├── session-template.md    the daily session script with timings
        │   ├── quiz-rules.md          quiz design, grading, question types
        │   ├── teaching-style.md      story-led rules and the style options
        │   ├── evidence-labels.md     what is solid, what is theory, what is popular
        │   └── memory-types.md        procedural versus the rest, with per-type tactics
        ├── templates/
        │   ├── course.json            course file skeleton with the default settings
        │   ├── progress-map.svg       map template with placeholders
        │   └── final-exam.md          final quiz and certificate layout
        └── scripts/
            ├── update_record.py       reads and writes the course file
            └── render_map.py          course file in, progress-map SVG and HTML out
```

You can also run the scripts by hand, from the folder that holds `progression-loop/`:

```bash
python3 ~/.claude/skills/progression-loop/scripts/update_record.py status
```

```bash
python3 ~/.claude/skills/progression-loop/scripts/render_map.py
```

## Limits

- **A study method, not a medical product.** It is built on learning-science findings and is not a medical or clinical tool. It gives no advice on sleep, attention or mental-health conditions.
- **The timer is timestamp-based.** A chat cannot tick. The scripts record when the session and each block start and end, and Claude tells you the clock at each block boundary. It is not a live countdown, and it measures wall-clock time between messages.
- **The lessons are written by a language model.** The skill tells Claude to label uncertain claims and never to invent sources, but it can still be wrong about your topic. Check anything you will rely on.
- **One learner, one topic per course file.** Shared or classroom use is not designed for.
- **5 to 14 days.** Longer courses are untested and may need a weekly review day.
- **Without a shell** (for example in a chat app with no code execution) the skill still runs, but the record lives in the chat and the timer is self-reported.

## Contributing

Issues and pull requests are welcome.

- Run the tests before you open a pull request: `python3 -m unittest discover tests`. The scripts use the Python standard library only; keep it that way.
- `SKILL.md` holds only the flow and the hard rules and stays under about 300 lines. Detail goes in `references/`, one file per phase, so a session loads only what it needs.
- Do not add a study, an author, a book or a number without a source you have checked, and give every new claim a row in `references/evidence-labels.md`. Items marked unverified stay marked until someone verifies them and says where.
- Teaching-style preferences are settings in `course.json` with defaults, never hardcoded rules.
- Never commit a real learner's course file. `progression-loop/` is in `.gitignore` for that reason.

## License

MIT. See [LICENSE](LICENSE).
