#!/usr/bin/env python3
"""Draw the progress map for a Progression Loop course.

Reads course.json and writes progress-map.svg and progress-map.html next to
it. Standard library only; nothing is sent anywhere.

    render_map.py                       the only course under ./progression-loop/
    render_map.py --course PATH         a course.json or its folder
    render_map.py --out DIR             write the two files somewhere else
"""

import argparse
import html
import os
import sys

import update_record as rec

CARD_W, CARD_H = 208, 136
GAP_X = 30          # space between cards in a row
LANE = 36           # least space above each row, where links run
TRACK = 8           # space between two links in a lane
MARGIN = 28
HEADER_H = 70
LEGEND_H = 46
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates", "progress-map.svg")


def esc(text):
    return html.escape(str(text), quote=True)


def wrap(text, max_chars, max_lines):
    """Break text into at most max_lines lines; the last line ends with an ellipsis if cut."""
    words, lines, line = str(text).split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if len(trial) <= max_chars:
            line = trial
            continue
        if line:
            lines.append(line)
        line = word
    if line:
        lines.append(line)
    cut = len(lines) > max_lines
    lines = lines[:max_lines]
    if lines and (cut or len(lines[-1]) > max_chars):
        lines[-1] = lines[-1][: max_chars - 1].rstrip() + "…"
    return [l if len(l) <= max_chars else l[: max_chars - 1] + "…" for l in lines]


def day_state(course, day, today_day):
    session = rec.session_for(course, day)
    if session and session["status"] == "done":
        return "done"
    if session and session["status"] == "skipped":
        return "skipped"
    if day == today_day:
        return "today"
    return "upcoming"


def header_line(course, today):
    info = rec.stats(course, today)
    if info["day"] is None:
        where = f"All {info['total_days']} days finished"
    else:
        where = f"Day {info['day']} of {info['total_days']}"
    streak = f"Streak {info['streak']} day{'' if info['streak'] == 1 else 's'}"
    if info["average_percent"] is None:
        average = "Average quiz score: no quiz yet"
    else:
        average = f"Average quiz score {info['average_percent']}% ({info['quiz_score']} of {info['quiz_asked']})"
    return f"{where} · {streak} · {average}"


def sources_of(item):
    sources = item.get("builds_on")
    if sources is None:
        sources = [item["day"] - 1] if item["day"] > 1 else []
    return sorted(set(sources))


def plan(course):
    """Place the cards and route the links.

    Cards sit in rows of three or four. A link between neighbours in a row is a
    short straight arrow. Every other link runs through the lane above its
    target row on a track of its own, and leaves and enters cards at slots of
    its own, so no two links ever share a line.
    """
    count = len(course["curriculum"])
    cols = 3 if count <= 6 else 4
    rows = (count + cols - 1) // cols
    cell = lambda day: ((day - 1) % cols, (day - 1) // cols)

    links = []
    lanes = {row: 0 for row in range(rows)}      # tracks used in the lane above each row
    top, bottom = {}, {}                          # card -> the links using that edge
    gutter = 0
    for item in course["curriculum"]:
        for source in sources_of(item):
            (s_col, s_row), (t_col, t_row) = cell(source), cell(item["day"])
            link = {"s": source, "t": item["day"]}
            if s_row == t_row and t_col == s_col + 1:
                link["kind"] = "adjacent"
            else:
                link["kind"] = "same" if s_row == t_row else ("next" if t_row == s_row + 1 else "far")
                link["track_in"] = lanes[t_row]
                lanes[t_row] += 1
                top.setdefault(link["t"], []).append(link)
                if link["kind"] == "same":
                    top.setdefault(source, []).append(link)
                else:
                    bottom.setdefault(source, []).append(link)
                if link["kind"] == "far":
                    link["track_out"] = lanes[s_row + 1]
                    lanes[s_row + 1] += 1
                    link["gutter"] = gutter
                    gutter += 1
            links.append(link)

    lane_h = {row: max(LANE, 20 + TRACK * lanes[row]) for row in range(rows)}
    row_top, y = {}, HEADER_H
    for row in range(rows):
        y += lane_h[row]
        row_top[row] = y
        y += CARD_H
    width = 2 * MARGIN + cols * CARD_W + (cols - 1) * GAP_X + (12 + 6 * gutter if gutter else 0)
    height = y + LEGEND_H + MARGIN

    def xy(day):
        col, row = cell(day)
        return MARGIN + col * (CARD_W + GAP_X), row_top[row]

    def slot(edge, day, link):
        # incoming links first (ordered by where they come from), outgoing ones to the right
        order = sorted(edge[day], key=lambda l: (l["s"] == day, cell(l["s"])[0] if l["t"] == day else cell(l["t"])[0], l["s"], l["t"]))
        return xy(day)[0] + CARD_W * (order.index(link) + 1) / (len(order) + 1)

    for link in links:
        (sx, sy), (tx, ty) = xy(link["s"]), xy(link["t"])
        if link["kind"] == "adjacent":
            link["d"] = f"M{sx + CARD_W} {sy + CARD_H / 2} H{tx - 3}"
            continue
        enter_x = round(slot(top, link["t"], link), 1)
        lane_in = ty - 10 - TRACK * link["track_in"]
        if link["kind"] == "same":
            exit_x = round(slot(top, link["s"], link), 1)
            link["d"] = f"M{exit_x} {sy} V{lane_in} H{enter_x} V{ty - 3}"
        elif link["kind"] == "next":
            exit_x = round(slot(bottom, link["s"], link), 1)
            link["d"] = f"M{exit_x} {sy + CARD_H} V{lane_in} H{enter_x} V{ty - 3}"
        else:
            exit_x = round(slot(bottom, link["s"], link), 1)
            lane_out = row_top[cell(link["s"])[1] + 1] - 10 - TRACK * link["track_out"]
            gutter_x = MARGIN + cols * CARD_W + (cols - 1) * GAP_X + 10 + 6 * link["gutter"]
            link["d"] = (f"M{exit_x} {sy + CARD_H} V{lane_out} H{gutter_x} "
                         f"V{lane_in} H{enter_x} V{ty - 3}")
    return {"xy": xy, "links": links, "width": width, "height": height}


def draw_links(layout):
    """One arrow from each earlier idea to the day that builds on it."""
    return "\n    ".join(
        f'<path class="link" d="{link["d"]}" marker-end="url(#pl-arrow)">'
        f'<title>Day {link["t"]} builds on day {link["s"]}</title></path>'
        for link in layout["links"]
    )


def draw_node(course, item, layout, today_day, today):
    day = item["day"]
    x, y = layout["xy"](day)
    state = day_state(course, day, today_day)
    words = {"done": "Done", "today": "Today", "upcoming": "Upcoming", "skipped": "Skipped"}[state]
    session = rec.session_for(course, day)
    out = [f'<g transform="translate({x},{y})">',
           f'<rect class="card {state}" width="{CARD_W}" height="{CARD_H}" rx="10"/>',
           f'<text class="label" x="12" y="21">DAY {day}</text>']
    state_class = {"done": " done-text", "today": " today-text"}.get(state, "")
    out.append(f'<text class="state{state_class}" x="{CARD_W - 12}" y="21" text-anchor="end">{words}</text>')
    if state == "done":
        out.append(f'<path class="check" d="M{CARD_W - 56} 17 l4 4 l7 -8"/>')

    line_y = 42
    for line in wrap(item["title"], 26, 2):
        out.append(f'<text class="title" x="12" y="{line_y}">{esc(line)}</text>')
        line_y += 17
    line_y += 2
    for line in wrap("Idea: " + item["idea"], 30, 2):
        out.append(f'<text class="idea" x="12" y="{line_y}">{esc(line)}</text>')
        line_y += 15

    sources = sources_of(item)
    if sources:
        text = "Builds on day " + ", ".join(str(s) for s in sources)
    else:
        text = "Starting point"
    out.append(f'<text class="meta" x="12" y="{CARD_H - 28}">{esc(text)}</text>')

    quiz = (session or {}).get("quiz")
    if state == "done" and quiz and quiz.get("asked"):
        badge = f"Quiz {quiz['score']} of {quiz['asked']}"
    elif state == "done":
        badge = "No quiz this day"
    else:
        badge = ""
    if badge:
        out.append(f'<text class="meta" x="12" y="{CARD_H - 10}">{esc(badge)}</text>')

    due = [s for s in course["weak_spots"] if s.get("day") == day and rec.is_due(s, today)]
    if due:
        flag_x = CARD_W - 92
        flag_y = CARD_H - 22
        out.append(f'<path class="flag" d="M{flag_x} {flag_y} v14 M{flag_x} {flag_y + 1} l10 3.5 l-10 3.5 z">'
                   f"<title>Review due: {esc(', '.join(s['idea'] for s in due))}</title></path>")
        out.append(f'<text class="due" x="{flag_x + 15}" y="{CARD_H - 10}">Review due</text>')
    out.append("</g>")
    return "\n      ".join(out)


def render_svg(course, today):
    with open(TEMPLATE, encoding="utf-8") as handle:
        template = handle.read()
    layout = plan(course)
    width, height = layout["width"], layout["height"]
    today_day = rec.current_day(course)
    line = header_line(course, today)
    states = [f"day {i['day']} {i['title']}: {day_state(course, i['day'], today_day)}" for i in course["curriculum"]]
    values = {
        "WIDTH": width,
        "HEIGHT": height,
        "MARGIN": MARGIN,
        "LEGEND_Y": height - MARGIN - 16,
        "TITLE": esc(f"Progress map: {course['topic']}"),
        "DESC": esc(f"{line}. " + "; ".join(states) + "."),
        "HEADER_TITLE": esc(course["topic"]),
        "HEADER_LINE": esc(line),
        "LINKS": draw_links(layout),
        "NODES": "\n    ".join(draw_node(course, item, layout, today_day, today) for item in course["curriculum"]),
    }
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", str(value))
    return template


def render_html(course, svg, today):
    """The map plus the track record as text, so nothing depends on reading the drawing."""
    rows = []
    for spot in course["weak_spots"]:
        due = ", ".join(spot.get("due", [])) or "no review left"
        mark = "due now" if rec.is_due(spot, today) else ""
        day = f"day {spot['day']}" if spot.get("day") else ""
        rows.append(f"<tr><td>{esc(spot['idea'])}</td><td>{day}</td><td>{esc(due)}</td>"
                    f"<td>{esc(spot['last_result'])}</td><td>{mark}</td></tr>")
    weak = ("<table><thead><tr><th>Weak spot</th><th>Taught</th><th>Review dates</th><th>Last result</th>"
            "<th></th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>") if rows else "<p>No weak spots.</p>"
    info = rec.stats(course, today)
    facts = [
        ("Sessions done", f"{info['sessions_done']} of {info['total_days']}"),
        ("Streak", f"{info['streak']} day{'' if info['streak'] == 1 else 's'}"),
        ("Average quiz score", "no quiz yet" if info["average_percent"] is None else f"{info['average_percent']}%"),
        ("Total minutes", info["total_minutes"]),
    ]
    facts_html = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in facts)
    inline_svg = svg[svg.index("<svg"):]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(course['topic'])}: progress map</title>
<style>
  :root {{ color-scheme: light dark; --bg: #fbfaf7; --ink: #1f2328; --muted: #55606c; --line: #c3cad2; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --bg: #15171b; --ink: #e9ebee; --muted: #a7b0bb; --line: #3b424c; }} }}
  body {{ margin: 0; padding: 20px; background: var(--bg); color: var(--ink);
         font: 15px/1.5 system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
  main {{ max-width: 1000px; margin: 0 auto; }}
  svg {{ max-width: 100%; height: auto; display: block; }}
  dl {{ display: flex; flex-wrap: wrap; gap: 12px 32px; margin: 20px 0; }}
  dt {{ color: var(--muted); font-size: 13px; }}
  dd {{ margin: 0; font-size: 18px; font-weight: 700; }}
  h2 {{ font-size: 16px; margin: 24px 0 8px; }}
  .scroll {{ overflow-x: auto; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
  th, td {{ text-align: left; padding: 6px 12px 6px 0; border-bottom: 1px solid var(--line); }}
  th {{ color: var(--muted); font-weight: 600; }}
</style>
</head>
<body>
<main>
<div class="scroll">
{inline_svg}
</div>
<dl>{facts_html}</dl>
<h2>Weak spots</h2>
<div class="scroll">{weak}</div>
</main>
</body>
</html>
"""


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the progress map for a course.")
    parser.add_argument("--course", help="course.json or its folder (default: the only course under ./progression-loop/)")
    parser.add_argument("--out", help="folder for progress-map.svg and progress-map.html (default: the course folder)")
    parser.add_argument("--now", help="override today's date (ISO); for tests")
    args = parser.parse_args(argv)
    try:
        path = rec.resolve_course(args.course)
        course = rec.load_course(path)
        if not course["curriculum"]:
            raise rec.RecordError("The curriculum is empty; nothing to draw.")
        if not os.path.exists(TEMPLATE):
            raise rec.RecordError(f"Map template not found: {TEMPLATE}")
        today = rec.parse_now(args.now).date()
        svg = render_svg(course, today)
        out = args.out or os.path.dirname(os.path.abspath(path))
        os.makedirs(out, exist_ok=True)
        svg_path = os.path.join(out, "progress-map.svg")
        html_path = os.path.join(out, "progress-map.html")
        with open(svg_path, "w", encoding="utf-8") as handle:
            handle.write(svg)
        with open(html_path, "w", encoding="utf-8") as handle:
            handle.write(render_html(course, svg, today))
    except rec.RecordError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Wrote {svg_path}")
    print(f"Wrote {html_path}")
    print(header_line(course, today))
    return 0


if __name__ == "__main__":
    sys.exit(main())
