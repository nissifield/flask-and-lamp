"""Validate the single private teaching week. Scheduling never changes network policy."""
from datetime import date, timedelta


def validate_week(week, people):
    def check(ok):
        if not ok:
            raise ValueError("Check the learning week, profile names and teaching dates.")

    def text(value, limit):
        check(isinstance(value, str) and len(value) <= limit and value.isprintable())

    check(isinstance(week, dict) and set(week) == {"start", "days", "review", "tasks"})
    start = week["start"]
    text(start, 10)
    anchor = date.fromisoformat(start)
    check(anchor.isoformat() == start and anchor <= date.max - timedelta(days=6))
    days = week["days"]
    check(isinstance(days, list) and 1 <= len(days) <= 7)
    check(all(type(d) is int and 0 <= d <= 6 for d in days) and days == sorted(set(days)))
    check(type(week["review"]) is int and week["review"] in days)
    check(isinstance(week["tasks"], list) and len(week["tasks"]) <= 60)
    names = {p["name"] for p in people}
    for task in week["tasks"]:
        check(isinstance(task, dict) and set(task) == {
            "name", "task", "material", "day", "mode", "optional", "done", "minutes"})
        text(task["name"], 48)
        check(not task["name"] or task["name"] in names)
        text(task["task"], 120)
        check(bool(task["task"].strip()))
        text(task["material"], 160)
        check(type(task["day"]) is int and task["day"] in days)
        check(task["mode"] in ("Together", "Independent", "Adult help", "Fixed", "Outing"))
        check(type(task["optional"]) is bool and type(task["done"]) is bool)
        check(type(task["minutes"]) is int and 1 <= task["minutes"] <= 480)
