from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import pandas as pd


def export_to_excel(
    out_path: Path,
    rows_out: List[Dict[str, Any]],
    rows_in: List[Dict[str, Any]],
) -> Path:
    """
    Export OUTBOUND, INBOUND and ALL to a single Excel file.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df_out = pd.DataFrame(rows_out)
    df_in = pd.DataFrame(rows_in)
    df_all = pd.DataFrame(rows_out + rows_in)

    # Sort by invoice issue date if present
    if "Invoice issue date" in df_all.columns:
        df_all = df_all.sort_values(by="Invoice issue date", na_position="last")

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df_out.to_excel(writer, sheet_name="OUTBOUND", index=False)
        df_in.to_excel(writer, sheet_name="INBOUND", index=False)
        df_all.to_excel(writer, sheet_name="ALL", index=False)

    return out_path