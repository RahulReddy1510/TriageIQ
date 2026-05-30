# Broker API Runbook

Broker timeout incidents should be checked against upstream latency, retry limits, circuit breaker state, and request timeout configuration.

For order placement failures:

1. Confirm whether order requests reached the broker gateway.
2. Compare gateway response time with the configured timeout.
3. Check retry queue depth and dead-letter entries.
4. Confirm that duplicate order protection is active before replaying failed requests.
5. Notify operations after reconciliation confirms final order state.

Recommended severity:

- Critical when live order placement is unavailable for all users.
- High when order placement fails for a segment of users during market hours.
- Medium when confirmations are delayed but orders are accepted.

