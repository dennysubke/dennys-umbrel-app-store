#!/usr/bin/env python3
"""Check replica identity/configuration separately from election metadata."""

import argparse
import difflib
import json


def assert_same_replica(before, after, *, restarted=False):
    # MongoDB 4.4 updates config.term when a PRIMARY wins a new election.
    # A restart must advance that election term, while every other setting,
    # including config.version, members and settings.replicaSetId, stays equal.
    # https://www.mongodb.com/docs/manual/reference/replica-configuration/#term
    before_term, after_term = before.get("term"), after.get("term")
    assert type(before_term) is int and type(after_term) is int, "Missing/invalid election term"
    if restarted:
        assert after_term > before_term, "Restart did not advance the PRIMARY election term"
    else:
        assert after_term == before_term, "Initializer unexpectedly changed the election term"

    original = {key: value for key, value in before.items() if key != "term"}
    current = {key: value for key, value in after.items() if key != "term"}
    if original != current:
        diff = "\n".join(difflib.unified_diff(
            json.dumps(original, indent=2, sort_keys=True).splitlines(),
            json.dumps(current, indent=2, sort_keys=True).splitlines(),
            fromfile="replica-before", tofile="replica-after", lineterm="",
        ))
        raise AssertionError("Replica identity/configuration changed:\n" + diff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--after-restart", action="store_true")
    parser.add_argument("before_json")
    parser.add_argument("after_json")
    args = parser.parse_args()
    before, after = json.loads(args.before_json), json.loads(args.after_json)
    assert_same_replica(before, after, restarted=args.after_restart)
    print("PASS: replica identity/configuration preserved; election term "
          f"{before['term']} -> {after['term']}")


if __name__ == "__main__":
    main()
