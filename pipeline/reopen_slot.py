"""v4.33.0. Called by the save step of the daily job when the day's run did not succeed, from the repo root.
Puts the "done" marks in status.json back to what main had before this run, so the next scheduled start does the slot again.
Changes nothing else: the prices already pulled stay saved."""
import json, subprocess

s = json.load(open("status.json", encoding="utf-8"))
r = subprocess.run(["git", "show", "HEAD:status.json"], capture_output=True, text=True)
old = json.loads(r.stdout).get("done", {}) if r.returncode == 0 and r.stdout.strip() else {}
if s.get("done", {}) == old:
    print("reopen: no slot was marked done by this run")
else:
    s["done"] = old
    s.setdefault("notes", []).append("The run failed after the pull. Its slot is left open for the next start")
    json.dump(s, open("status.json", "w", encoding="utf-8"), indent=1)
    print("reopen: this run failed, so its slot is left open for the next start")
