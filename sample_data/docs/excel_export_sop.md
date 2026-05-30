# Operations Export SOP

Excel and CSV exports must preserve row counts, settlement dates, account grouping, and numeric precision.

For export failures:

1. Compare source query row count with exported row count.
2. Validate required columns before writing the workbook.
3. Freeze headers and use ISO timestamps for audit fields.
4. Check whether recent schema changes added or removed columns.
5. Re-run the export from the last successful checkpoint.

If settlement rows are missing, inspect workflow logs for filter defaults and account group joins.

