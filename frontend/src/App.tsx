import { ChangeEvent, FormEvent, ReactNode, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Database,
  Download,
  FileSpreadsheet,
  FileText,
  Filter,
  Headphones,
  RefreshCw,
  Search,
  ShieldCheck,
  Upload
} from "lucide-react";
import { api } from "./api/client";
import type { SeverityLevel, SourceType, Ticket } from "./types";

const sourceTypes: { label: string; value: SourceType }[] = [
  { label: "Support transcript", value: "transcript" },
  { label: "System log", value: "log" },
  { label: "Broker API error", value: "broker_api_error" },
  { label: "Trading issue", value: "trading_issue" },
  { label: "Market data failure", value: "market_data_pipeline" },
  { label: "Operational file data", value: "csv_excel" }
];

const severities: SeverityLevel[] = ["Low", "Medium", "High", "Critical"];

function severityClass(severity: SeverityLevel) {
  const map: Record<SeverityLevel, string> = {
    Low: "bg-emerald-50 text-emerald-700 border-emerald-200",
    Medium: "bg-amber-50 text-amber-700 border-amber-200",
    High: "bg-orange-50 text-orange-700 border-orange-200",
    Critical: "bg-red-50 text-red-700 border-red-200"
  };
  return map[severity];
}

export default function App() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null);
  const [sourceType, setSourceType] = useState<SourceType>("broker_api_error");
  const [textInput, setTextInput] = useState(
    "Broker API timeout prevents order placement during market open. Several users report failed trade submissions."
  );
  const [affectedSystem, setAffectedSystem] = useState("");
  const [severity, setSeverity] = useState("");
  const [duplicate, setDuplicate] = useState("");
  const [status, setStatus] = useState("");
  const [message, setMessage] = useState("Ready");
  const [isBusy, setBusy] = useState(false);

  const totalCritical = useMemo(
    () => tickets.filter((ticket) => ticket.severity_level === "Critical").length,
    [tickets]
  );

  async function loadTickets() {
    const params: Record<string, string> = {};
    if (affectedSystem) params.affected_system = affectedSystem;
    if (severity) params.severity = severity;
    if (status) params.status = status;
    if (duplicate) params.duplicate = duplicate;
    const response = await api.listTickets(params);
    setTickets(response.items);
    setSelectedTicket((current) => current ?? response.items[0] ?? null);
  }

  useEffect(() => {
    loadTickets().catch((error) => setMessage(error.message));
  }, []);

  async function submitText(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!textInput.trim()) return;
    setBusy(true);
    setMessage("Generating incident ticket");
    try {
      const transcript = await api.uploadTranscript(sourceType, textInput);
      const ticket = await api.generateTicket(sourceType, "", transcript.id);
      setTickets((items) => [ticket, ...items]);
      setSelectedTicket(ticket);
      setMessage("Ticket generated");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Ticket generation failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleAudio(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setMessage("Transcribing audio");
    try {
      const transcript = await api.uploadAudio(file);
      const ticket = await api.generateTicket("audio", "", transcript.id);
      setTickets((items) => [ticket, ...items]);
      setSelectedTicket(ticket);
      setMessage("Audio processed");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Audio processing failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleOperationalFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setMessage("Processing operational file");
    try {
      const transcript = await api.uploadOperationalFile(file, "csv_excel");
      const ticket = await api.generateTicket("csv_excel", "", transcript.id);
      setTickets((items) => [ticket, ...items]);
      setSelectedTicket(ticket);
      setMessage("File processed");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "File processing failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleDocumentation(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setMessage("Indexing documentation");
    try {
      const response = await api.uploadDocument(file);
      setMessage(`${response.filename} indexed with ${response.chunks_created} chunks`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Documentation upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function applyFilters() {
    setBusy(true);
    try {
      await loadTickets();
      setMessage("Filters applied");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Filter request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-normal text-ink">TriageIQ</h1>
            <p className="text-sm text-slate-600">
              AI incident triage for FinTech and SaaS operations
            </p>
          </div>
          <div className="flex items-center gap-2">
            <a
              className="focus-ring inline-flex h-10 items-center gap-2 rounded-md border border-slate-300 bg-white px-3 text-sm font-medium text-slate-700 hover:bg-slate-50"
              href={api.exportUrl("csv")}
            >
              <Download size={16} aria-hidden="true" />
              CSV
            </a>
            <a
              className="focus-ring inline-flex h-10 items-center gap-2 rounded-md bg-signal px-3 text-sm font-medium text-white hover:bg-teal-800"
              href={api.exportUrl("xlsx")}
            >
              <FileSpreadsheet size={16} aria-hidden="true" />
              Excel
            </a>
          </div>
        </div>
      </header>

      <section className="mx-auto grid max-w-7xl grid-cols-1 gap-5 px-5 py-5 lg:grid-cols-[360px_1fr]">
        <aside className="space-y-5">
          <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex items-center gap-2">
              <AlertTriangle size={18} className="text-amberline" aria-hidden="true" />
              <h2 className="text-base font-semibold">Create incident</h2>
            </div>
            <form className="space-y-3" onSubmit={submitText}>
              <label className="block text-sm font-medium text-slate-700">
                Source type
                <select
                  className="focus-ring mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2"
                  value={sourceType}
                  onChange={(event) => setSourceType(event.target.value as SourceType)}
                >
                  {sourceTypes.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm font-medium text-slate-700">
                Transcript, log, or error text
                <textarea
                  className="focus-ring mt-1 h-40 w-full resize-none rounded-md border border-slate-300 px-3 py-2 text-sm"
                  value={textInput}
                  onChange={(event) => setTextInput(event.target.value)}
                />
              </label>
              <button
                className="focus-ring inline-flex h-10 w-full items-center justify-center gap-2 rounded-md bg-ink px-3 text-sm font-medium text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:bg-slate-400"
                disabled={isBusy}
                type="submit"
              >
                <ShieldCheck size={16} aria-hidden="true" />
                Generate ticket
              </button>
            </form>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex items-center gap-2">
              <Upload size={18} className="text-signal" aria-hidden="true" />
              <h2 className="text-base font-semibold">Upload inputs</h2>
            </div>
            <div className="space-y-3">
              <FilePicker label="Audio voice note" icon={<Headphones size={16} />} onChange={handleAudio} />
              <FilePicker
                label="Operational file"
                icon={<FileSpreadsheet size={16} />}
                onChange={handleOperationalFile}
                hint="TXT, PDF, DOCX, CSV, Excel"
              />
              <FilePicker
                label="Internal documentation"
                icon={<FileText size={16} />}
                onChange={handleDocumentation}
              />
            </div>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex items-center gap-2">
              <Filter size={18} aria-hidden="true" />
              <h2 className="text-base font-semibold">Filters</h2>
            </div>
            <div className="grid gap-3">
              <input
                className="focus-ring rounded-md border border-slate-300 px-3 py-2 text-sm"
                placeholder="Affected system"
                value={affectedSystem}
                onChange={(event) => setAffectedSystem(event.target.value)}
              />
              <select
                className="focus-ring rounded-md border border-slate-300 px-3 py-2 text-sm"
                value={severity}
                onChange={(event) => setSeverity(event.target.value)}
              >
                <option value="">All severities</option>
                {severities.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
              <select
                className="focus-ring rounded-md border border-slate-300 px-3 py-2 text-sm"
                value={duplicate}
                onChange={(event) => setDuplicate(event.target.value)}
              >
                <option value="">All duplicate states</option>
                <option value="true">Duplicates only</option>
                <option value="false">Unique only</option>
              </select>
              <input
                className="focus-ring rounded-md border border-slate-300 px-3 py-2 text-sm"
                placeholder="Status"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
              />
              <button
                className="focus-ring inline-flex h-10 items-center justify-center gap-2 rounded-md border border-slate-300 bg-white text-sm font-medium hover:bg-slate-50"
                onClick={applyFilters}
                type="button"
              >
                <Search size={16} aria-hidden="true" />
                Apply filters
              </button>
            </div>
          </section>
        </aside>

        <section className="space-y-5">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <Metric label="Tickets" value={tickets.length.toString()} icon={<Database size={18} />} />
            <Metric label="Critical" value={totalCritical.toString()} icon={<AlertTriangle size={18} />} />
            <Metric label="Status" value={message} icon={<RefreshCw size={18} />} />
          </div>

          <div className="grid grid-cols-1 gap-5 xl:grid-cols-[420px_1fr]">
            <section className="rounded-lg border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-200 px-4 py-3">
                <h2 className="text-base font-semibold">Incident tickets</h2>
              </div>
              <div className="max-h-[720px] overflow-auto">
                {tickets.length === 0 ? (
                  <p className="p-4 text-sm text-slate-600">No tickets yet.</p>
                ) : (
                  tickets.map((ticket) => (
                    <button
                      className={`block w-full border-b border-slate-100 px-4 py-3 text-left hover:bg-slate-50 ${
                        selectedTicket?.id === ticket.id ? "bg-teal-50" : ""
                      }`}
                      key={ticket.id}
                      onClick={() => setSelectedTicket(ticket)}
                      type="button"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <h3 className="text-sm font-semibold text-ink">{ticket.incident_title}</h3>
                        <span
                          className={`shrink-0 rounded-full border px-2 py-0.5 text-xs font-medium ${severityClass(
                            ticket.severity_level
                          )}`}
                        >
                          {ticket.severity_level}
                        </span>
                      </div>
                      <p className="mt-1 max-h-10 overflow-hidden text-xs text-slate-600">{ticket.issue_summary}</p>
                      <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
                        <span>{ticket.affected_system}</span>
                        <span>{ticket.duplicate_incident_flag ? "Duplicate" : "Unique"}</span>
                      </div>
                    </button>
                  ))
                )}
              </div>
            </section>

            <TicketDetails ticket={selectedTicket} />
          </div>
        </section>
      </section>
    </main>
  );
}

function FilePicker({
  label,
  icon,
  onChange,
  hint
}: {
  label: string;
  icon: ReactNode;
  onChange: (event: ChangeEvent<HTMLInputElement>) => void;
  hint?: string;
}) {
  return (
    <label className="focus-ring flex cursor-pointer items-center justify-between rounded-md border border-slate-300 px-3 py-2 text-sm hover:bg-slate-50">
      <span className="flex min-w-0 items-center gap-2">
        <span className="shrink-0">{icon}</span>
        <span className="min-w-0">
          <span className="block">{label}</span>
          {hint ? <span className="block text-xs text-slate-500">{hint}</span> : null}
        </span>
      </span>
      <input className="sr-only" type="file" onChange={onChange} />
    </label>
  );
}

function Metric({ label, value, icon }: { label: string; value: string; icon: ReactNode }) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-2 flex items-center gap-2 text-slate-500">
        {icon}
        <span className="text-xs font-medium uppercase tracking-normal">{label}</span>
      </div>
      <p className="truncate text-xl font-semibold text-ink">{value}</p>
    </section>
  );
}

function TicketDetails({ ticket }: { ticket: Ticket | null }) {
  if (!ticket) {
    return (
      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
        <p className="text-sm text-slate-600">Select a ticket to view details.</p>
      </section>
    );
  }

  return (
    <section className="rounded-lg border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-200 px-5 py-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-medium uppercase tracking-normal text-slate-500">
              {ticket.input_source_type.split("_").join(" ")}
            </p>
            <h2 className="mt-1 text-xl font-semibold text-ink">{ticket.incident_title}</h2>
          </div>
          <span
            className={`rounded-full border px-2 py-1 text-xs font-medium ${severityClass(
              ticket.severity_level
            )}`}
          >
            {ticket.severity_level}
          </span>
        </div>
      </div>
      <div className="grid gap-5 p-5">
        <DetailBlock title="Issue summary" value={ticket.issue_summary} />
        <div className="grid gap-4 md:grid-cols-2">
          <DetailBlock title="Affected system" value={ticket.affected_system} />
          <DetailBlock title="Confidence score" value={`${Math.round(ticket.confidence_score * 100)}%`} />
        </div>
        <DetailBlock title="Cleaned incident brief" value={ticket.cleaned_text} multiline />
        <DetailBlock title="Redacted source input" value={ticket.redacted_input} multiline />
        <DetailBlock title="Likely root cause" value={ticket.likely_root_cause} />
        <DetailBlock title="Suggested fix" value={ticket.suggested_fix} />
        <DetailBlock title="Customer-facing response" value={ticket.customer_facing_response} />
        <DetailBlock title="Internal developer notes" value={ticket.internal_developer_notes} />
        <div>
          <h3 className="mb-2 text-sm font-semibold">Reproduction steps</h3>
          <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-700">
            {ticket.reproduction_steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
        <div>
          <h3 className="mb-2 text-sm font-semibold">Citations</h3>
          {ticket.citations.length === 0 ? (
            <p className="text-sm text-slate-600">No citations matched.</p>
          ) : (
            <div className="space-y-2">
              {ticket.citations.map((citation) => (
                <article
                  className="rounded-md border border-slate-200 bg-panel p-3 text-sm"
                  key={`${citation.source_name}-${citation.relevance_score}`}
                >
                  <div className="mb-1 flex justify-between gap-3 text-xs font-medium text-slate-500">
                    <span>{citation.source_name}</span>
                    <span>{Math.round(citation.relevance_score * 100)}%</span>
                  </div>
                  <p className="text-slate-700">{citation.chunk_text}</p>
                </article>
              ))}
            </div>
          )}
        </div>
        <div>
          <h3 className="mb-2 text-sm font-semibold">Similar incidents</h3>
          {ticket.similar_incidents.length === 0 ? (
            <p className="text-sm text-slate-600">No similar incidents found.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {ticket.similar_incidents.map((item) => (
                <li className="rounded-md border border-slate-200 p-3" key={item.ticket_id}>
                  <span className="font-medium">{item.incident_title}</span>
                  <span className="ml-2 text-slate-500">
                    {Math.round(item.similarity_score * 100)}% match
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}

function DetailBlock({ title, value, multiline = false }: { title: string; value: string; multiline?: boolean }) {
  return (
    <div>
      <h3 className="mb-1 text-sm font-semibold">{title}</h3>
      <p className={`rounded-md border border-slate-200 bg-panel p-3 text-sm leading-6 text-slate-700 ${multiline ? "whitespace-pre-line" : ""}`}>
        {value}
      </p>
    </div>
  );
}
