"""Fictional records for the comparison in docs/recovery-check.md."""
from datetime import date, timedelta
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
from plans import validate
from storage import save


def fixture(folder):
    folder.mkdir(mode=0o700)
    first = dict(ref="Sketch A", date="2026-03-05", kind="Paper", status="Attempted", score=None,
                 feedback="", note="", next="", role="Parent", followup="")
    second = dict(first, ref="Sketch B", date="2026-03-06", note="Blue folder", status="Reviewed")

    def learner(name, title, records):
        goal = dict(task=title, stage="Practising", target="2026-03-06", records=records)
        return dict(name=name, devices=[], pauses=[], lists=[], goals=[goal])

    alex = learner("Alex", "Compare lengths", [])
    sam = learner("Sam", "Explain a drawing", [])
    bridge = dict(task="Bridge", name="Alex", material="Paper", day=1, mode="Together",
                  minutes=20, optional=False, done=False)
    walk = dict(bridge, task="Walk", day=4, name="")
    week = dict(start="2026-03-02", days=[1, 3, 4], review=4, tasks=[bridge, walk])
    plan = validate(dict(people=[alex, sam], lists=[], week=week))
    save(folder / "earlier.json", plan)
    previous = json.loads((folder / "earlier.json").read_bytes())["week"]
    first_task = previous["tasks"][0]
    original_day = date.fromisoformat(previous["start"]) + timedelta(days=first_task["day"])
    assert original_day == date(2026, 3, 3) and not first_task["done"]
    (folder / "original-week.txt").write_text(
        f"Tuesday 3 March 2026 · {first_task['name']} · {first_task['task']}\n", encoding="utf-8")

    bridge.update(day=3, done=True)
    alex["goals"][0]["records"] = [first, second]
    save(folder / "plan.json", validate(plan))
    compare_planner(folder / "plan.json", folder / "original-week.txt")


def compare_planner(path, original):
    """Compare opened values against the sheet, independently of the source bytes."""
    plan = validate(json.loads(path.read_bytes()))
    alex, sam = plan["people"]
    assert (alex["name"], sam["name"]) == ("Alex", "Sam")
    assert alex["goals"][0]["task"] == "Compare lengths"
    assert sam["goals"][0]["task"] == "Explain a drawing"
    assert not sam["goals"][0]["records"] and "Blue folder" not in json.dumps(sam)
    assert original.read_text(encoding="utf-8").strip() == "Tuesday 3 March 2026 · Alex · Bridge"
    week = plan["week"]
    start = date.fromisoformat(week["start"])
    assert [(t["task"], t["name"], (start + timedelta(days=t["day"])).isoformat(), t["done"])
            for t in week["tasks"]] == [("Bridge", "Alex", "2026-03-05", True), ("Walk", "", "2026-03-06", False)]
    assert [(r["ref"], r["date"], r["kind"], r["note"]) for r in alex["goals"][0]["records"]] == [
        ("Sketch A", "2026-03-05", "Paper", ""), ("Sketch B", "2026-03-06", "Paper", "Blue folder")]
