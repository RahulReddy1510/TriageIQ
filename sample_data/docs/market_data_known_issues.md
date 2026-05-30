# Market Data Known Issues

Missing prices are commonly caused by source feed delays, schema drift, rejected batch files, or stale cache refresh jobs.

When AED pair prices are missing:

1. Check the source feed delivery timestamp.
2. Validate schema fields for bid_price, ask_price, symbol, and effective_time.
3. Reprocess the latest failed batch only after confirming the schema mapping.
4. Clear stale dashboard cache after successful ingestion.
5. Compare downstream counts with the control file.

Recommended severity:

- Critical when live trading decisions use missing or stale prices.
- High when dashboard pricing is incomplete during market hours.
- Medium when historical reports are delayed.

