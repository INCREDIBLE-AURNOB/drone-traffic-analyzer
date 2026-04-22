"""
Generates an Excel report with three sheets:
  1. Summary      – top-level KPIs
  2. Vehicle Log  – one row per unique counted vehicle
  3. Type Breakdown – pivot of vehicle types
"""

from __future__ import annotations
import os
from typing import Dict, List
from datetime import datetime

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def generate_report(
    job_id: str,
    detection_log: List[Dict],
    type_counts: Dict[str, int],
    unique_count: int,
    total_frames: int,
    fps: float,
    processing_duration: float,
) -> str:
    os.makedirs("outputs", exist_ok=True)
    out_path = f"outputs/{job_id}_report.xlsx"

    wb = openpyxl.Workbook()

    _write_summary_sheet(wb, job_id, unique_count, type_counts,
                         total_frames, fps, processing_duration)
    _write_log_sheet(wb, detection_log)
    _write_breakdown_sheet(wb, type_counts)

    # Remove default sheet
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    wb.save(out_path)
    return out_path


# ── Sheet writers ─────────────────────────────────────────────────────────────

_HEADER_FILL = PatternFill("solid", fgColor="1A1A2E")
_HEADER_FONT = Font(color="FFFFFF", bold=True, name="Calibri", size=11)
_ACCENT_FILL = PatternFill("solid", fgColor="16213E")
_ACCENT_FONT = Font(color="E94560", bold=True, name="Calibri", size=11)
_BORDER = Border(
    left=Side(style="thin", color="444444"),
    right=Side(style="thin", color="444444"),
    top=Side(style="thin", color="444444"),
    bottom=Side(style="thin", color="444444"),
)


def _style_header(cell, text: str):
    cell.value = text
    cell.font = _HEADER_FONT
    cell.fill = _HEADER_FILL
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = _BORDER


def _style_value(cell, value, bold=False):
    cell.value = value
    cell.font = Font(name="Calibri", size=11, bold=bold)
    cell.alignment = Alignment(horizontal="left", vertical="center")
    cell.border = _BORDER


def _write_summary_sheet(wb, job_id, unique_count, type_counts,
                          total_frames, fps, processing_duration):
    ws = wb.create_sheet("Summary", 0)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 30

    title_cell = ws["A1"]
    title_cell.value = "ANTS Drone Traffic Analysis Report"
    title_cell.font = Font(name="Calibri", size=16, bold=True, color="E94560")
    title_cell.alignment = Alignment(horizontal="center")
    ws.merge_cells("A1:B1")
    ws.row_dimensions[1].height = 30

    rows = [
        ("Report Generated", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")),
        ("Job ID", job_id),
        ("", ""),
        ("── Vehicle Counts ──", ""),
        ("Total Unique Vehicles", unique_count),
        *[(f"  {k.capitalize()}s", v) for k, v in type_counts.items()],
        ("", ""),
        ("── Video Stats ──", ""),
        ("Total Frames", total_frames),
        ("Video FPS", round(fps, 2)),
        ("Video Duration (s)", round(total_frames / fps, 2) if fps else "N/A"),
        ("", ""),
        ("── Processing ──", ""),
        ("Processing Duration (s)", processing_duration),
    ]

    for r, (label, value) in enumerate(rows, start=3):
        lc = ws.cell(row=r, column=1)
        vc = ws.cell(row=r, column=2)
        if label.startswith("──"):
            lc.value = label
            lc.font = _ACCENT_FONT
            lc.fill = _ACCENT_FILL
            vc.fill = _ACCENT_FILL
        else:
            _style_value(lc, label, bold=True)
            _style_value(vc, value)


def _write_log_sheet(wb, detection_log: List[Dict]):
    ws = wb.create_sheet("Vehicle Log", 1)
    headers = ["Track ID", "Vehicle Type", "First Frame",
               "First Timestamp (s)", "Detection Confidence"]
    col_widths = [12, 16, 14, 20, 22]

    for i, (h, w) in enumerate(zip(headers, col_widths), start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
        _style_header(ws.cell(row=1, column=i), h)

    ws.row_dimensions[1].height = 22

    alt_fill = PatternFill("solid", fgColor="F0F0F0")
    for row_idx, entry in enumerate(detection_log, start=2):
        fill = alt_fill if row_idx % 2 == 0 else None
        values = [
            entry["track_id"],
            entry["vehicle_type"].capitalize(),
            entry["first_frame"],
            entry["first_timestamp_sec"],
            entry["confidence"],
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.alignment = Alignment(horizontal="center")
            cell.border = _BORDER
            if fill:
                cell.fill = fill


def _write_breakdown_sheet(wb, type_counts: Dict[str, int]):
    ws = wb.create_sheet("Type Breakdown", 2)
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 16

    _style_header(ws.cell(row=1, column=1), "Vehicle Type")
    _style_header(ws.cell(row=1, column=2), "Count")

    total = sum(type_counts.values())
    for r, (vtype, count) in enumerate(
        sorted(type_counts.items(), key=lambda x: -x[1]), start=2
    ):
        ws.cell(row=r, column=1, value=vtype.capitalize()).font = Font(name="Calibri", size=11)
        ws.cell(row=r, column=2, value=count).font = Font(name="Calibri", size=11)

    # Total row
    tr = len(type_counts) + 2
    tc = ws.cell(row=tr, column=1, value="TOTAL")
    tc.font = Font(name="Calibri", size=11, bold=True)
    tc.fill = _HEADER_FILL
    tc.font = _HEADER_FONT
    vc = ws.cell(row=tr, column=2, value=total)
    vc.font = _HEADER_FONT
    vc.fill = _HEADER_FILL
