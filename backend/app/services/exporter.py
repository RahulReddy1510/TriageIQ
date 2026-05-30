import io
from sqlalchemy.orm import Session
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd

from app.models import GeneratedTicket


EXPORT_COLUMNS = [
    "Ticket ID",
    "Incident Title",
    "Severity",
    "Affected System",
    "Duplicate Status",
    "Confidence Score",
    "Root Cause",
    "Suggested Fix",
    "Created Timestamp",
]


class ExportService:
    def _frame(self, db: Session) -> pd.DataFrame:
        tickets = db.query(GeneratedTicket).order_by(GeneratedTicket.created_at.desc()).all()
        rows = [
            {
                "Ticket ID": str(ticket.id),
                "Incident Title": ticket.incident_title,
                "Severity": ticket.severity_level,
                "Affected System": ticket.affected_system,
                "Duplicate Status": "Duplicate" if ticket.duplicate_incident_flag else "Unique",
                "Confidence Score": round(ticket.confidence_score, 2),
                "Root Cause": ticket.likely_root_cause,
                "Suggested Fix": ticket.suggested_fix,
                "Created Timestamp": ticket.created_at.isoformat(),
            }
            for ticket in tickets
        ]
        return pd.DataFrame(rows, columns=EXPORT_COLUMNS)

    def to_csv(self, db: Session) -> bytes:
        frame = self._frame(db)
        return frame.to_csv(index=False).encode("utf-8")

    def to_excel(self, db: Session) -> bytes:
        frame = self._frame(db)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            frame.to_excel(writer, index=False, sheet_name="Incident Report")
            sheet = writer.sheets["Incident Report"]
            header_fill = PatternFill("solid", fgColor="1F2937")
            header_font = Font(color="FFFFFF", bold=True)

            for cell in sheet[1]:
                cell.fill = header_fill
                cell.font = header_font

            for column_cells in sheet.columns:
                length = max(len(str(cell.value or "")) for cell in column_cells)
                column_letter = get_column_letter(column_cells[0].column)
                sheet.column_dimensions[column_letter].width = min(max(length + 2, 14), 48)

            sheet.freeze_panes = "A2"

        output.seek(0)
        return output.getvalue()

