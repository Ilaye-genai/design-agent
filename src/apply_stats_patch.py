"""One-time patch: shows tokens and response time. Run it in the folder with core.py
(after apply_cost_patch.py and with the new costs.py in place), then delete this file.
A backup is saved as core.py.bak2."""
import shutil

s = open("core.py", encoding="utf-8").read()


def sub(old, new):
    global s
    if old not in s:
        raise SystemExit("Could not find this text in core.py, nothing was changed:\n" + old[:90])
    s = s.replace(old, new, 1)


sub("message_cost = costs.message_cost", "message_stats = costs.message_stats")
sub("                cost = message_cost(m)\n", "                stats = message_stats(m)\n")
sub('emit("agent", text=t, cost=cost)', 'emit("agent", text=t, **stats)')
sub('emit("tool_call", name=c["name"], args=args, cost=cost if (i == 0 and not t) else None)',
    'emit("tool_call", name=c["name"], args=args, **(stats if (i == 0 and not t) else {}))')
sub('''            critic_before = cost_summary()["critic"]
            c = critique(final)
            critic_cost = cost_summary()["critic"] - critic_before
''', '''            before = cost_summary()
            c = critique(final)
            after = cost_summary()
            critic_cost = after["critic"] - before["critic"]
            critic_tokens = after["critic_tokens"] - before["critic_tokens"]
            critic_seconds = after["critic_seconds"] - before["critic_seconds"]
''')
sub("round=round_no + 1, rounds=MAX_CRITIC_ROUNDS + 1, cost=critic_cost)",
    "round=round_no + 1, rounds=MAX_CRITIC_ROUNDS + 1, cost=critic_cost,\n                 tokens=critic_tokens, seconds=round(critic_seconds, 1))")
sub("def run_request(text, blobs):\n    try:\n", "def run_request(text, blobs):\n    started = time.time()\n    try:\n")
sub('        STATE["busy"] = False\n        emit("idle")',
    '        emit("status", text=f"This request took {time.time() - started:.0f} seconds.")\n        STATE["busy"] = False\n        emit("idle")')

shutil.copy("core.py", "core.py.bak2")
open("core.py", "w", encoding="utf-8").write(s)
print("Done. core.py was updated and the old version is saved as core.py.bak2.")