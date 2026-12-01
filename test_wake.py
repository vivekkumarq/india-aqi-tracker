from datetime import datetime

from wake import IST, due, last_slot

at = lambda text: datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
run = lambda utc, event="schedule", status="completed", conclusion="success": \
    {"createdAt": utc, "event": event, "status": status, "conclusion": conclusion}

assert last_slot(at("2026-12-01 22:59"), ["23:00"]) == at("2026-11-30 23:00")
assert last_slot(at("2026-12-01 23:05"), ["23:00"]) == at("2026-12-01 23:00")
assert last_slot(at("2026-12-01 12:00"), ["06:00", "18:00"]) == at("2026-12-01 06:00")

slot = at("2026-12-01 18:00")  # 12:30 UTC
assert due([], slot)
assert due([run("2026-12-01T10:00:00Z")], slot)                                   # only before the slot
assert not due([run("2026-12-01T12:31:00Z", "workflow_dispatch")], slot)          # done since the slot
assert not due([run("2026-12-01T12:31:00Z", status="in_progress", conclusion="")], slot)  # running
assert due([run("2026-12-01T12:31:00Z", conclusion="failure")], slot)             # failed once: try again
assert not due([run("2026-12-01T12:3%d:00Z" % i, conclusion="failure") for i in range(3)], slot)  # 3 tries
assert due([run("2026-12-01T12:31:00Z", "push")], slot)                           # pushes do not count
print("ok")
