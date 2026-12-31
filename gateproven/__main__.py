"""Commands for working with policies and reports. None of them contact an app or a gateway."""

import argparse
import sys
from pathlib import Path

from .crossing import standing
from .pack import check_pack, make_pack
from .policy import PolicyError, load


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m gateproven", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("fingerprint", help="show the fingerprint an approver adds to a policy")
    one.add_argument("policy", nargs="+")
    for name, text in (("status", "say whether every CLEAR still counts"),
                       ("pack", "bundle policies, reports and exceptions into one file")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--policies", default="policies")
        command.add_argument("--reports", required=True)
        command.add_argument("--setup", required=True, help="the gateway's version and settings, as used for the reports")
    command.add_argument("--exceptions")
    command.add_argument("--out", default="evidence.zip")
    commands.add_parser("check-pack", help="look for changes made to a pack").add_argument("pack")
    args = parser.parse_args(argv)
    try:
        if args.command == "fingerprint":
            for path in args.policy:
                policy = load(path)
                missing = policy.missing_approvals
                print(f"{policy.digest}  {path}  {'waiting for ' + ', '.join(missing) if missing else 'approved'}")
            return 0
        if args.command == "check-pack":
            problems = check_pack(args.pack)
            print("\n".join(problems) or "Nothing was changed, and every decision matches its measurements.")
            return 1 if problems else 0
        paths = sorted(Path(args.policies).glob("*.yaml"))
        if not paths:
            raise PolicyError(f"no policies found in {args.policies}")
        policies = [load(path) for path in paths]
        if args.command == "pack":
            print(f"{args.out}\nfingerprint {make_pack(policies, paths, args.reports, args.setup, args.out, args.exceptions)}")
            return 0
        good = True
        for policy in policies:
            now_at = standing(policy, args.reports, args.setup)
            why = now_at.reason or ", ".join(check["label"].lower() for check in now_at.failed)
            print(f"{policy.app}: {now_at.status}{f' ({why})' if why else ''}")
            good &= now_at.current
        return 0 if good else 1
    except (PolicyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
