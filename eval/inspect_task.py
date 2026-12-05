import sys

from autodev import graph
from autodev.sandbox import get_runner
from eval.tasks import TASKS

task_id = sys.argv[1]
attempts = int(sys.argv[2]) if len(sys.argv) > 2 else 4
item = next(t for t in TASKS if t["id"] == task_id)
runner = get_runner()
for i in range(attempts):
    state = None
    for _, _, state in graph.iter_run(item["prompt"], 1):
        pass
    own_ok, own_out = runner.run(state["code"], state["tests"])
    hid_ok, _ = runner.run(state["code"], item["hidden"])
    print(f"attempt {i + 1}: own={own_ok} hidden={hid_ok}")
    if hid_ok and not own_ok:
        print("\n=== SPEC ===\n" + state["spec"])
        print("\n=== GENERATED TESTS ===\n" + state["tests"])
        print("\n=== CODE ===\n" + state["code"])
        print("\n=== OWN TEST OUTPUT ===\n" + own_out)
        break