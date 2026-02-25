from __future__ import annotations

import argparse
import logging
import os
from datetime import datetime
from pathlib import Path

from .config import load_config
from .nav_client import NavClient
from .export_excel import export_to_excel


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Export NAV invoice digests to Excel (INBOUND + OUTBOUND).")
    p.add_argument("--date-from", required=True, help="Start date (YYYY-MM-DD)")
    p.add_argument("--date-to", required=True, help="End date (YYYY-MM-DD)")
    p.add_argument("--max-pages-per-slice", type=int, default=100)
    p.add_argument("--out-dir", default="docs", help="Output directory")
    p.add_argument("--open-file", action="store_true", help="Auto-open the output file (Windows only)")
    p.add_argument("--log-level", default="INFO", help="DEBUG/INFO/WARNING/ERROR")
    p.add_argument("--sleep-seconds", type=float, default=6.0, help="Delay after each NAV request")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)

    cfg = load_config()
    client = NavClient(cfg=cfg, sleep_seconds=args.sleep_seconds)

    rows_in = client.fetch_invoices_for_long_range(
        start_date=args.date_from,
        end_date=args.date_to,
        direction="INBOUND",
        max_pages_per_slice=args.max_pages_per_slice,
    )

    rows_out = client.fetch_invoices_for_long_range(
        start_date=args.date_from,
        end_date=args.date_to,
        direction="OUTBOUND",
        max_pages_per_slice=args.max_pages_per_slice,
    )

    week = datetime.now().isocalendar()[1]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.out_dir)

    out_path = out_dir / f"customers_week_{week}_{args.date_from}_to_{args.date_to}_{ts}.xlsx"
    export_to_excel(out_path, rows_out=rows_out, rows_in=rows_in)

    logger.info("Saved: %s", out_path)

    if args.open_file:
        try:
            os.startfile(out_path)  # type: ignore[attr-defined]
        except Exception as e:
            logger.warning("Could not open file automatically: %s", e)


if __name__ == "__main__":
    main()