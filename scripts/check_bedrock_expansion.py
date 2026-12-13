#!/usr/bin/env python3
"""Check live progress, S3/W&B backup status, and Bedrock spend for an expansion run."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path


def summarize(root: Path) -> None:
    bp_path = root / "batch-progress.json"
    bp = json.loads(bp_path.read_text()) if bp_path.exists() else {}
    print(f"Experiment : {bp.get('experiment_id', root.name)}")
    print(f"Status     : {bp.get('status', 'starting')}")
    print(f"W&B Study  : {bp.get('wandb_url', 'pending')}")
    ib = bp.get("initial_backup") or {}
    print(
        f"Init Backup: {ib.get('status', 'pending')} "
        f"(S3={ib.get('full_s3_get_verified')}, W&B={ib.get('wandb_download_verified')})"
    )
    if bp.get("error"):
        print(f"ERROR      : {bp['error']}")
    print("-" * 118)

    total_spend = Decimal("0")
    total_reqs = 0
    total_cands = 0
    completed_jobs = 0
    search_dir = root / "bundle/search"
    if search_dir.exists():
        for folder in sorted(search_dir.iterdir()):
            if not folder.is_dir():
                continue
            prog = (
                json.loads((folder / "progress.json").read_text())
                if (folder / "progress.json").exists()
                else {}
            )
            term = (
                json.loads((folder / "terminal.json").read_text())
                if (folder / "terminal.json").exists()
                else {}
            )
            comp = (
                json.loads((folder / "completion.json").read_text())
                if (folder / "completion.json").exists()
                else {}
            )
            ckpt = (
                json.loads((folder / "checkpoint.json").read_text())
                if (folder / "checkpoint.json").exists()
                else {}
            )
            reqs = 0
            spend = Decimal("0")
            usage_log = folder / "bedrock-usage.jsonl"
            if usage_log.exists():
                for line in usage_log.read_text().splitlines():
                    if line.strip():
                        item = json.loads(line)
                        reqs += 1
                        spend += Decimal(str(item["cost_usd"]))
            total_spend += spend
            total_reqs += reqs
            comp_cands = prog.get("completed_candidates", 0)
            att_cands = prog.get("attempted_candidates", 0)
            best_del = prog.get("best_additional_deletions", 0)
            total_cands += comp_cands
            status = (
                comp.get("scientific_status")
                or term.get("status")
                or prog.get("status")
                or "booting"
            )
            if comp.get("status") == "terminal_verified":
                completed_jobs += 1
            s3_ok = ckpt.get("full_get_verified")
            wb_ok = ckpt.get("wandb_download_verified")
            print(
                f"{folder.name:62s} | {status:12s} | "
                f"cand={comp_cands:3d}/{att_cands:3d} | best={best_del:4d} | "
                f"reqs={reqs:3d} | ${spend:7.4f} | S3={s3_ok} WB={wb_ok}"
            )
    print("-" * 118)
    cap = (bp.get("approval") or {}).get("maximum_model_spend_usd", 450.0)
    print(
        f"TOTALS: terminal_verified={completed_jobs}/15 | completed_candidates={total_cands} | "
        f"bedrock_requests={total_reqs} | live_spend=${total_spend:.4f} / ${cap:.2f} cap"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    summarize(args.root)


if __name__ == "__main__":
    main()
