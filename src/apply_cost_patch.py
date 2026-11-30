"""One-time patch: moves cost tracking out of core.py into costs.py.
Put this file and costs.py in the same folder as core.py, run `python apply_cost_patch.py`,
then delete this file. A backup is saved as core.py.bak."""
import re
import shutil

s = open("core.py", encoding="utf-8").read()


def sub(old, new):
    global s
    if old not in s:
        raise SystemExit("Could not find this text in core.py, nothing was changed:\n" + old[:90])
    s = s.replace(old, new, 1)


sub("from dotenv import load_dotenv\n", "import costs\nfrom dotenv import load_dotenv\n")
sub('COST = {"agent": 0.0, "critic": 0.0, "speech": 0.0, "calls": 0, "missing": 0}\n'
    'COST_LOCK = threading.Lock()\n'
    'COST_BY_ID = {}  # cost of each model call, keyed by the message id (backup lookup)\n', "")
sub("    COST.update(agent=0.0, critic=0.0, speech=0.0, calls=0, missing=0)\n", "    costs.reset()\n")
sub('CostTracker("agent")', 'costs.CostTracker("agent", MODEL_NAME)')
sub('CostTracker("critic")', 'costs.CostTracker("critic", CRITIC_MODEL)')
sub('    cost = (data.get("usage") or {}).get("cost")\n    if isinstance(cost, (int, float)):\n        add_cost("speech", cost)\n',
    '    costs.add_call("speech", STT_MODEL, data.get("usage"))\n')

a = re.search(r"# -+ cost \(OpenRouter\)\n", s)
b = re.search(r"# -+ agent\n", s)
if not (a and b and a.start() < b.start()):
    raise SystemExit("Could not find the cost section in core.py, nothing was changed.")
s = s[:a.start()] + '''# ------------------------------------------------------------ cost (OpenRouter)
# All cost logic lives in costs.py.
costs.configure(emit=emit, max_cost=MAX_COST_USD, folder=lambda: dpath(), openrouter_url=OPENROUTER_URL)
cost_summary = costs.summary
over_budget = costs.over_budget
message_cost = costs.message_cost


''' + s[b.start():]

shutil.copy("core.py", "core.py.bak")
open("core.py", "w", encoding="utf-8").write(s)
print("Done. core.py was updated and the old version is saved as core.py.bak.")