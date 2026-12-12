"""Tests for the two scripts. Standard library only: python3 -m unittest discover tests"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "progression-loop", "scripts")
RECORD = os.path.join(SCRIPTS, "update_record.py")
RENDER = os.path.join(SCRIPTS, "render_map.py")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def curriculum(days):
    items = []
    for day in range(1, days + 1):
        builds_on = [] if day == 1 else sorted({day - 1, max(1, day - 5)})
        items.append({"day": day, "title": f"Title {day}", "idea": f"Idea {day}",
                      "exercise": f"Exercise {day}", "builds_on": builds_on})
    return items


class ScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_script(self, script, *args, stdin=None, ok=True):
        result = subprocess.run([sys.executable, script, *args], cwd=self.tmp.name,
                                input=stdin, capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result.stdout + result.stderr

    def record(self, *args, **kwargs):
        return self.run_script(RECORD, *args, **kwargs)

    def init(self, days=7, topic="Test Topic", *extra, ok=True):
        return self.record("init", "--topic", topic, "--goal", "A goal", "--curriculum", "-", *extra,
                           stdin=json.dumps(curriculum(days)), ok=ok)

    def course(self, slug="test-topic"):
        with open(os.path.join(self.tmp.name, "progression-loop", slug, "course.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def day(self, date, missed=(), score="3"):
        self.record("start", "--now", f"{date}T07:00:00")
        self.record("quiz", "--asked", "3", "--score", score, "--question", f"Question on {date}",
                    *[arg for idea in missed for arg in ("--missed", idea)], "--now", f"{date}T07:04:00")
        self.record("close", "--now", f"{date}T07:15:00", "--data", "-",
                    stdin=json.dumps({"reflection": "r", "output": "o", "feedback": "f"}))

    def test_init_applies_default_style_settings(self):
        self.init()
        settings = self.course()["settings"]
        self.assertEqual(settings["teaching_style"], "story-led")
        self.assertFalse(settings["numbered_lists_in_lessons"])
        self.assertTrue(settings["run_in_headings"])
        self.assertTrue(settings["quiz_first"])
        self.assertTrue(settings["timer"])
        self.assertEqual(settings["days"], 7)

    def test_style_settings_can_be_changed(self):
        self.init(7, "Test Topic", "--style", "concept-first", "--numbered-lists", "--no-run-in-headings", "--no-timer")
        settings = self.course()["settings"]
        self.assertEqual(settings["teaching_style"], "concept-first")
        self.assertTrue(settings["numbered_lists_in_lessons"])
        self.assertFalse(settings["run_in_headings"])
        self.assertFalse(settings["timer"])
        self.record("set", "run_in_headings=true")
        self.assertTrue(self.course()["settings"]["run_in_headings"])

    def test_init_refuses_to_overwrite(self):
        self.init()
        self.assertIn("already exists", self.init(ok=False))

    def test_curriculum_must_be_in_dependency_order(self):
        bad = curriculum(5)
        bad[1]["builds_on"] = [4]
        out = self.record("init", "--topic", "X", "--curriculum", "-", stdin=json.dumps(bad), ok=False)
        self.assertIn("not an earlier day", out)

    def test_session_clock_and_minutes(self):
        self.init()
        self.record("start", "--now", "2026-12-12T07:00:00")
        out = self.record("lap", "--block", "quiz", "--now", "2026-12-12T07:03:40")
        self.assertIn("Quiz done at 3:40. Lesson now, aim to finish by 10:00.", out)
        out = self.record("lap", "--block", "produce", "--now", "2026-12-12T07:17:30")
        self.assertIn("2:30 over the session budget", out)
        self.record("close", "--now", "2026-12-12T07:18:10", "--reflection", "It's \"quoted\"")
        session = self.course()["sessions"][0]
        self.assertEqual(session["status"], "done")
        self.assertEqual(session["minutes_used"], 18)
        self.assertEqual(session["reflection"], "It's \"quoted\"")
        self.assertEqual(len(session["laps"]), 2)

    def test_start_resumes_the_day_in_progress(self):
        self.init()
        self.record("start", "--now", "2026-12-12T07:00:00")
        out = self.record("start", "--now", "2026-12-12T07:05:00")
        self.assertIn("Resumed day 1", out)
        self.assertEqual(self.course()["sessions"][0]["started_at"][:19], "2026-12-12T07:00:00")

    def test_cannot_jump_ahead(self):
        self.init()
        out = self.record("start", "--day", "3", ok=False)
        self.assertIn("ahead of the plan", out)

    def test_weak_spot_dates_at_1_3_7_days(self):
        self.init()
        self.day("2026-12-12")
        self.day("2026-12-13", missed=["1:Idea 1"], score="2.5")
        spot = self.course()["weak_spots"][0]
        self.assertEqual(spot["due"], ["2026-12-14", "2026-12-16", "2026-12-20"])
        self.assertEqual((spot["day"], spot["first_missed"], spot["last_result"]), (1, "2026-12-13", "missed"))

    def test_correct_review_pushes_out_and_miss_resets(self):
        self.init()
        self.day("2026-12-12")
        self.day("2026-12-13", missed=["1:Idea 1"], score="2")
        self.record("weak", "review", "--idea", "Idea 1", "--result", "correct", "--now", "2026-12-14")
        self.assertEqual(self.course()["weak_spots"][0]["due"], ["2026-12-16", "2026-12-20"])
        self.record("weak", "review", "--idea", "idea 1", "--result", "missed", "--now", "2026-12-16")
        spot = self.course()["weak_spots"][0]
        self.assertEqual(spot["due"], ["2026-12-17", "2026-12-19", "2026-12-23"])
        self.assertEqual(spot["first_missed"], "2026-12-13")
        self.assertEqual(len(self.course()["weak_spots"]), 1)

    def test_unasked_items_are_due_at_the_next_session(self):
        self.init()
        self.day("2026-12-12")
        self.record("start", "--now", "2026-12-13T07:00:00")
        self.record("quiz", "--asked", "2", "--score", "2", "--unasked", "1:Idea 1", "--now", "2026-12-13T07:03:00")
        status = json.loads(self.record("status", "--json", "--now", "2026-12-14"))
        self.assertEqual(status["weak_spots_due"], ["Idea 1"])

    def test_scores_go_in_halves(self):
        self.init()
        self.record("start")
        self.assertIn("halves", self.record("quiz", "--asked", "3", "--score", "2.3", ok=False))
        self.assertIn("out of range", self.record("quiz", "--asked", "3", "--score", "3.5", ok=False))

    def test_streak_and_average(self):
        self.init()
        self.day("2026-12-12", score="3")
        self.day("2026-12-13", score="2.5")
        self.day("2026-12-14", score="2")
        status = json.loads(self.record("status", "--json", "--now", "2026-12-14"))
        self.assertEqual(status["streak"], 3)
        self.assertEqual((status["quiz_score"], status["quiz_asked"], status["average_percent"]), (7.5, 9, 83))
        self.assertEqual(status["total_minutes"], 45)
        self.assertEqual(json.loads(self.record("status", "--json", "--now", "2026-12-15"))["streak"], 3)
        self.assertEqual(json.loads(self.record("status", "--json", "--now", "2026-12-16"))["streak"], 0)

    def test_gap_breaks_streak_and_asks_for_review(self):
        self.init()
        self.day("2026-12-12")
        self.day("2026-12-13")
        out = self.record("start", "--now", "2026-12-17T07:00:00")
        self.assertIn("Gap of 4 days", out)
        self.record("close", "--now", "2026-12-17T07:15:00")
        self.assertEqual(json.loads(self.record("status", "--json", "--now", "2026-12-17"))["streak"], 1)

    def test_skip_detour_reject_and_final(self):
        self.init(5)
        self.day("2026-12-12")
        self.record("skip", "--day", "2", "--now", "2026-12-13")
        self.record("detour", "--topic", "Zettelkasten", "--note", "paused, resumed")
        self.record("reject", "--technique", "memory palace")
        for date in ("2026-12-14", "2026-12-15", "2026-12-16"):
            self.day(date)
        self.assertIn("final quiz", self.record("start", ok=False))
        self.record("final", "--now", "2026-12-17", "--data", "-", stdin=json.dumps(
            {"asked": 10, "score": 8.5, "strongest": ["Idea 1"], "weakest": ["Idea 3"]}))
        course = self.course()
        self.assertEqual(course["sessions"][1]["status"], "skipped")
        self.assertEqual(course["detours"][0]["after_day"], 1)
        self.assertEqual(course["settings"]["rejected_techniques"], ["memory palace"])
        self.assertEqual(course["final"]["review_plan"], ["2026-12-18", "2026-12-20", "2026-12-24", "2027-01-16"])
        self.assertIn("final quiz done", self.record("status"))

    def test_two_courses_need_a_path(self):
        self.init(5, "First")
        self.init(5, "Second")
        self.assertIn("More than one course", self.record("status", ok=False))
        self.assertIn("Second: day 1 of 5", self.record("status", "--course", "progression-loop/second"))

    def test_broken_file_is_reported_not_overwritten(self):
        self.init()
        path = os.path.join(self.tmp.name, "progression-loop", "test-topic", "course.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{ not json")
        self.assertIn("not valid JSON", self.record("start", ok=False))
        self.assertEqual(read(path), "{ not json")

    def test_map_for_every_course_length(self):
        for days in range(5, 15):
            with self.subTest(days=days):
                topic = f"Maps & <tags> {days}"
                self.init(days, topic)
                folder = os.path.join("progression-loop", f"maps-tags-{days}")
                self.record("start", "--course", folder, "--now", "2026-12-12T07:00:00")
                self.record("close", "--course", folder, "--now", "2026-12-12T07:15:00")
                self.record("skip", "--course", folder, "--day", "2")
                self.run_script(RENDER, "--course", folder, "--now", "2026-12-13")
                svg_path = os.path.join(self.tmp.name, folder, "progress-map.svg")
                svg = read(svg_path)
                document = xml.dom.minidom.parseString(svg)
                self.assertNotIn("{{", svg.split("-->", 1)[1])
                cards = [n for n in document.getElementsByTagName("rect")
                         if n.getAttribute("class").startswith("card") and n.getAttribute("rx") == "10"]
                self.assertEqual(len(cards), days)
                classes = [c.getAttribute("class") for c in cards]
                self.assertEqual(classes[:3], ["card done", "card skipped", "card today"])
                texts = [t.firstChild.data for t in document.getElementsByTagName("text") if t.firstChild]
                for word in ("Done", "Skipped", "Today", "Upcoming", f"DAY {days}"):
                    self.assertIn(word, texts)
                links = [p for p in document.getElementsByTagName("path") if p.getAttribute("marker-end")]
                expected = sum(len(item["builds_on"]) for item in curriculum(days))
                self.assertEqual(len(links) - 1, expected)   # one more arrow sits in the legend
                self.assertTrue(os.path.exists(os.path.join(self.tmp.name, folder, "progress-map.html")))

    def test_map_flags_a_due_review(self):
        self.init()
        self.day("2026-12-12")
        self.day("2026-12-13", missed=["1:Idea 1"], score="2")
        self.run_script(RENDER, "--now", "2026-12-13")
        svg = read(os.path.join(self.tmp.name, "progression-loop", "test-topic", "progress-map.svg"))
        self.assertNotIn("Review due</text>\n      </g>", svg)
        out = self.run_script(RENDER, "--now", "2026-12-14")
        svg = read(os.path.join(self.tmp.name, "progression-loop", "test-topic", "progress-map.svg"))
        self.assertIn('<text class="due"', svg)
        self.assertIn("Quiz 2 of 3", svg)
        self.assertIn("Day 3 of 7 · Streak 2 days · Average quiz score 83% (5 of 6)", out)

    def test_map_text_is_never_smaller_than_11_5_px(self):
        import re
        template = read(os.path.join(ROOT, "skills", "progression-loop", "templates", "progress-map.svg"))
        sizes = [float(s) for s in re.findall(r"font-size:\s*([\d.]+)px", template)]
        self.assertTrue(sizes)
        self.assertGreaterEqual(min(sizes), 11.5)


if __name__ == "__main__":
    unittest.main()
