import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const ticket = {
  id: "11111111-1111-1111-1111-111111111111",
  incident_title: "Broker API: Timeout during order placement",
  issue_summary: "Broker API timeout prevents order placement during market open.",
  severity_level: "High",
  affected_system: "Broker API",
  input_source_type: "broker_api_error",
  reproduction_steps: ["Open trading workflow", "Submit order"],
  expected_behavior: "Order should be accepted.",
  actual_behavior: "Order submission times out.",
  likely_root_cause: "Upstream timeout in broker integration.",
  suggested_fix: "Review retry policy and broker latency.",
  customer_facing_response: "The incident has been logged.",
  internal_developer_notes: "Check broker gateway logs.",
  duplicate_incident_flag: false,
  similar_incidents: [],
  confidence_score: 0.81,
  citations: [],
  status: "Open",
  redacted_input: "Broker API timeout prevents order placement.",
  cleaned_text: "Issue: Broker API timeout prevents order placement.\nTechnical signals: timeout",
  created_at: "2026-05-28T10:00:00"
};

describe("TriageIQ dashboard", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: RequestInfo | URL, init?: RequestInit) => {
        const target = String(url);
        if (target.includes("/tickets/generate")) {
          return Response.json(ticket);
        }
        if (target.includes("/transcripts")) {
          return Response.json({
            id: "22222222-2222-2222-2222-222222222222",
            source_type: "broker_api_error",
            original_text: "raw",
            redacted_text: "redacted",
            cleaned_text: "Issue: cleaned",
            created_at: "2026-05-28T10:00:00"
          });
        }
        if (target.includes("/documents")) {
          return Response.json({
            id: "33333333-3333-3333-3333-333333333333",
            filename: "runbook.md",
            chunks_created: 2
          });
        }
        return Response.json({ items: [ticket], total: 1 });
      })
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("loads the dashboard and renders tickets", async () => {
    render(<App />);

    expect(screen.getByText("TriageIQ")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getAllByText("Broker API: Timeout during order placement").length).toBeGreaterThan(0)
    );
    expect(screen.getByText("Issue summary")).toBeInTheDocument();
    expect(screen.getByText("Cleaned incident brief")).toBeInTheDocument();
    expect(screen.getByText("Redacted source input")).toBeInTheDocument();
  });

  it("submits a text incident", async () => {
    render(<App />);

    await userEvent.click(screen.getByRole("button", { name: /generate ticket/i }));

    await waitFor(() => expect(screen.getByText("Ticket generated")).toBeInTheDocument());
    expect(fetch).toHaveBeenCalledWith(expect.stringContaining("/tickets/generate"), expect.anything());
  });

  it("has export actions", async () => {
    render(<App />);

    expect(screen.getByRole("link", { name: /csv/i })).toHaveAttribute(
      "href",
      expect.stringContaining("/exports/tickets.csv")
    );
    expect(screen.getByRole("link", { name: /excel/i })).toHaveAttribute(
      "href",
      expect.stringContaining("/exports/tickets.xlsx")
    );
  });
});
