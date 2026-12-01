import argparse

from autodev import service, storage


def main():
    parser = argparse.ArgumentParser(prog="autodev")
    parser.add_argument("task")
    parser.add_argument("--max-iters", type=int, default=None)
    args = parser.parse_args()

    def on_event(event, state):
        if event["type"] == "node":
            print(
                f"[{event['node']}] {event['message']} | tokens={event['tokens']} cost=${event['cost']:.5f}",
                flush=True,
            )

    rid, state = service.execute(args.task, args.max_iters, on_event=on_event)
    print(f"run={rid} passed={state['passed']} iterations={state['iteration']} tokens={state['tokens']}")
    print(f"saved to: {storage.get_run(rid)['artifacts_path']}")


if __name__ == "__main__":
    main()