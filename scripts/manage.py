"""AegisRAG operational CLI.

One entry point replaces the legacy `scripts/` grab-bag (diagnose_all.py,
dignose.py, smoke_*.py, make_db_docs.py, init_db.py ...). Subcommands are
added here, never as new loose scripts.

Usage:
    python -m scripts.manage token --role admin --user dev@local
    python -m scripts.manage reload-config --token <admin-jwt>
    python -m scripts.manage smoke
"""
from __future__ import annotations

import argparse
import sys


def cmd_token(args: argparse.Namespace) -> int:
    """Mint a development JWT (mirrors `make token role=... user=...`)."""
    # Implementation: aegis_rag.core.security.create_access_token
    print(f"TODO: mint JWT role={args.role} user={args.user}")
    return 0


def cmd_reload_config(args: argparse.Namespace) -> int:
    """Ask a running API to drop cached settings/clients (legacy bug 06)."""
    # Implementation: POST /api/v1/health/reload-config with the admin token
    print(f"TODO: call reload-config with token={args.token[:8]}...")
    return 0


def cmd_smoke(_args: argparse.Namespace) -> int:
    """Run smoke checks against a running stack (replaces smoke_*.py)."""
    print("TODO: health + auth + upload + chat smoke flow")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manage", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_token = sub.add_parser("token", help="mint a dev JWT")
    p_token.add_argument("--role", default="user", choices=["user", "admin"])
    p_token.add_argument("--user", default="dev@local")
    p_token.set_defaults(func=cmd_token)

    p_reload = sub.add_parser("reload-config", help="invalidate app caches")
    p_reload.add_argument("--token", required=True)
    p_reload.set_defaults(func=cmd_reload_config)

    p_smoke = sub.add_parser("smoke", help="smoke-test a running stack")
    p_smoke.set_defaults(func=cmd_smoke)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
