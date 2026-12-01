"""Start the scheduled workflows of private repositories on time. Run by the clock workflow.

GitHub's scheduler has been starting runs about 14 hours late, and on the free plan a private repository
cannot use the environment wait timer this repository's clock runs on. So each clock tick also checks the
private repositories listed in the CLOCK_TARGETS secret, one per line (times in IST):

    owner/repo workflow.yml 06:00,18:00 [input=value ...]

and starts a workflow when one of its times has passed and no scheduled or started run has succeeded (or is
still running) since then, with at most 3 tries per time. GH_TOKEN is the CLOCK_TOKEN secret: a fine-grained
token with Actions read and write on those repositories only. Repository names are kept out of the public log.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
TRIES = 3


def last_slot(now, times):
    """The most recent of the given HH:MM times (IST) at or before `now`."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return max(t for day in (midnight - timedelta(days=1), midnight) for hm in times
               if (t := day + timedelta(hours=int(hm[:2]), minutes=int(hm[3:]))) <= now)


def due(runs, slot):
    """runs: the workflow's recent runs from `gh run list`. Due if nothing since the slot succeeded or is running."""
    since = [r for r in runs if r["event"] in ("schedule", "workflow_dispatch")
             and datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")) >= slot]
    if any(r["status"] != "completed" or r["conclusion"] == "success" for r in since):
        return False
    return len(since) < TRIES


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def main():
    targets = [line.split() for line in os.environ.get("CLOCK_TARGETS", "").splitlines() if line.strip()]
    if not targets or not os.environ.get("GH_TOKEN"):
        print("No CLOCK_TARGETS or no CLOCK_TOKEN: private repositories run on their own schedules.")
        return
    for repo, *_ in targets:
        print(f"::add-mask::{repo}")
    now, alert = datetime.now(IST), False
    for n, (repo, workflow, times, *inputs) in enumerate(targets, 1):
        slot = last_slot(now, times.split(","))
        try:
            runs = json.loads(gh("run", "list", "-R", repo, "--workflow", workflow, "--limit", "20",
                                 "--json", "createdAt,event,status,conclusion"))
            if due(runs, slot):
                gh("workflow", "run", workflow, "-R", repo, *[a for i in inputs for a in ("-f", i)])
                print(f"target {n}: started for the {slot:%H:%M} IST slot")
            else:
                print(f"target {n}: done or running for the {slot:%H:%M} IST slot")
        except subprocess.CalledProcessError as e:
            print(f"::warning::target {n}: could not check or start it: {e.stderr.strip()[:300]}")
            # Fail the tick (and so send one email) only on the first tick after a slot, not every 30 minutes.
            alert |= now - slot < timedelta(minutes=31)
    sys.exit(1 if alert else 0)


if __name__ == "__main__":
    main()
