"use client";

import { useState } from "react";
import { Brain, GitBranch, Loader2, Waypoints } from "lucide-react";
import { isLiveApi, repositories } from "@/src/application/services/container";
import { useAsync } from "@/src/application/hooks/use-async";
import type { BrainAnswer, BrainBrief } from "@/src/domain/entities/brain";
import { PageHeader } from "../components/ui/page-header";
import { cn } from "../components/ui/cn";

const PROMPTS = [
  "Who owns the ECL offtake variance issue and what decision supports the response?",
  "Who owns the Jharia Fire Monitoring project?",
  "What evidence supports the House Question Turnaround project?",
  "Trace the decision to adopt human-in-loop validation",
  "What knowledge gaps exist in the company graph?",
  "List entity aliases and duplicate names",
];

// Same switch the composition root uses: with no live API every brain call hits preview fixtures.
const LIVE = isLiveApi;

function graphEngineLabel(brief: BrainBrief | null | undefined): string {
  if (!brief) return "Graph";
  if (brief.graph === "relate") return "Relate embedded graph";
  if (brief.graph === "preview") return "Preview fixtures (no graph)";
  return brief.graph;
}

// Reported by the API from the store it actually opened (GET /api/brain/brief → store).
function storeLine(brief: BrainBrief | null | undefined): string {
  const store = brief?.store;
  if (!store) return "Answers come only from graph relationships; without the graph they stop.";
  const kind = store.fileBacked ? `file-backed ${store.storageMode} store` : "in-memory store";
  const host: Record<string, string> = {
    volume: "host keeps it across restarts",
    ephemeral: "host resets it on restart (re-seeded)",
    none: "lost on restart",
  };
  const persistence = host[store.deploymentPersistence ?? ""] ?? "host persistence not declared";
  const size = store.nodes != null ? ` · ${store.nodes} nodes, ${store.relationships ?? 0} relationships` : "";
  return `Relate ${store.relateVersion ?? ""} · ${kind} · ${persistence}${size}`.replace("Relate  ·", "Relate ·");
}

export function CompanyBrainView() {
  const brief = useAsync(() => repositories.brain.brief(), []);
  const [question, setQuestion] = useState(PROMPTS[0]);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BrainAnswer | null>(null);
  const [decision, setDecision] = useState({
    title: "",
    summary: "",
    decidedBy: "Ananya Rao",
    basedOn: "Validation SOP 2026",
    affects: "Legacy Record Digitisation",
  });
  const [fact, setFact] = useState({
    statement: "",
    document: "Jharia Status Note",
    confidence: "0.9",
    pageRef: "1",
  });
  const [saved, setSaved] = useState<string | null>(null);

  async function ask(next = question) {
    const trimmed = next.trim();
    if (!trimmed || asking) return;
    setQuestion(trimmed);
    setAsking(true);
    setError(null);
    try {
      setResult(await repositories.brain.ask(trimmed));
      brief.reload();
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "The graph query failed.");
    } finally {
      setAsking(false);
    }
  }

  async function recordDecision(event: React.FormEvent) {
    event.preventDefault();
    if (!decision.title.trim() || !decision.summary.trim()) return;
    setSaved(null);
    setError(null);
    try {
      const created = await repositories.brain.recordDecision(decision);
      setSaved(`Decision ${created.id}: ${created.title}`);
      setDecision((current) => ({ ...current, title: "", summary: "" }));
      brief.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not write the decision.");
    }
  }

  async function recordFact(event: React.FormEvent) {
    event.preventDefault();
    const confidence = Number(fact.confidence);
    const pageRef = Number(fact.pageRef);
    if (!fact.statement.trim() || !fact.document.trim()) return;
    if (!(confidence >= 0 && confidence <= 1) || !Number.isInteger(pageRef) || pageRef < 1) {
      setError("Confidence must be between 0 and 1 and the page a whole number from 1.");
      return;
    }
    setSaved(null);
    setError(null);
    try {
      const created = await repositories.brain.recordFact({
        statement: fact.statement.trim(), document: fact.document.trim(), confidence, pageRef,
      });
      setSaved(`Fact ${created.id} EXTRACTED_FROM ${fact.document.trim()}`);
      setFact((current) => ({ ...current, statement: "" }));
      brief.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not write the fact.");
    }
  }

  const counts = brief.data?.counts ?? {};

  return (
    <>
      <PageHeader
        title="Company Brain"
        description="People, teams, projects, documents, tickets, and decisions in one embedded Relate graph. Answers follow the edges and name the source."
        breadcrumbs={[{ label: "Knowledge" }, { label: "Company Brain" }]}
      />

      <div className="space-y-5 p-4 sm:p-6 lg:p-8">
        <section className="overflow-hidden rounded-2xl border border-[#16324a] bg-[#07111c] text-white shadow-[0_24px_60px_-32px_rgba(8,20,32,0.7)]">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-4">
            <div className="flex items-center gap-3">
              <span className="grid size-10 place-items-center rounded-xl bg-[#123044] text-[#5eead4]">
                <Brain className="size-5" aria-hidden />
              </span>
              <div>
                <p className="text-[11px] font-semibold tracking-[0.16em] text-[#5eead4] uppercase">Company Brain · {graphEngineLabel(brief.data)}</p>
                <p className="text-[13px] text-white/70">{storeLine(brief.data)}</p>
              </div>
            </div>
            <span className={cn(
              "rounded-full px-3 py-1 text-[11px] font-semibold",
              LIVE ? "bg-[#123044] text-[#5eead4]" : "bg-white/10 text-white/70",
            )}>
              {LIVE ? "Live API" : "Preview fixtures — no graph connected"}
            </span>
          </div>

          <div className="grid gap-3 px-5 py-4 sm:grid-cols-4">
            {[
              ["Person", "People"],
              ["Team", "Teams"],
              ["Project", "Projects"],
              ["Decision", "Decisions"],
            ].map(([kind, label]) => (
              <div key={kind} className="rounded-xl border border-white/10 bg-white/5 px-3 py-3">
                <p className="text-[11px] text-white/50">{label}</p>
                <p className="mt-1 text-[22px] font-semibold tabular-nums">{counts[kind] ?? "—"}</p>
              </div>
            ))}
          </div>

          <form
            className="px-5 pb-5"
            onSubmit={(event) => {
              event.preventDefault();
              void ask();
            }}
          >
            <label htmlFor="brain-question" className="text-[12px] font-medium text-white/70">
              Ask the organisation
            </label>
            <div className="mt-2 flex flex-col gap-2 sm:flex-row">
              <input
                id="brain-question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                className="h-11 flex-1 rounded-xl border border-white/15 bg-[#0c1b2a] px-3 text-[14px] text-white outline-none placeholder:text-white/30 focus:border-[#5eead4]"
              />
              <button
                type="submit"
                disabled={asking}
                className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#5eead4] px-4 text-[13.5px] font-semibold text-[#07111c] disabled:opacity-60"
              >
                {asking ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Waypoints className="size-4" aria-hidden />}
                Follow the graph
              </button>
            </div>
          </form>

          <div className="flex gap-2 overflow-x-auto px-5 pb-5">
            {PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => void ask(prompt)}
                className="shrink-0 rounded-full border border-white/15 px-3 py-1.5 text-left text-[12px] text-white/80 hover:border-[#5eead4] hover:text-white"
              >
                {prompt}
              </button>
            ))}
          </div>
        </section>

        {error ? (
          <p className="rounded-xl border border-[#f3c1c1] bg-[#fff5f5] px-4 py-3 text-[13px] text-[#9b1c1c]">{error}</p>
        ) : null}

        {result ? (
          <section className="grid gap-4 lg:grid-cols-[1.4fr_0.8fr]">
            <article className="rounded-2xl border border-hairline bg-surface-card p-5">
              {result.preview ? (
                <p className="mb-2 rounded-lg border border-[#f5d48a] bg-[#fff8e6] px-3 py-2 text-[12px] text-[#7a5200]">
                  Preview fixture: no Relate graph was queried. Connect the API to get graph answers with relationship paths and Cypher.
                </p>
              ) : null}
              <p className="text-[11px] font-semibold tracking-[0.14em] text-primary-500 uppercase">
                {result.tool ? `${result.tool} · ${result.intent}` : result.intent}
              </p>
              <p className="mt-2 text-[15px] leading-relaxed text-ink-0">{result.answer}</p>
              {result.path.length > 0 ? (
                <ol className="mt-4 space-y-2">
                  {result.path.map((step, index) => (
                    <li key={`${step.fromLabel}-${step.relationship}-${index}`} className="flex flex-wrap items-center gap-2 text-[12.5px]">
                      <span className="rounded-md bg-surface-soft px-2 py-1 text-ink-0">{step.fromLabel}</span>
                      <span className="font-mono text-[11px] text-[#0f766e]">{step.relationship}</span>
                      <span className="rounded-md bg-surface-soft px-2 py-1 text-ink-0">{step.toLabel}</span>
                    </li>
                  ))}
                </ol>
              ) : null}
              {result.cypher ? (
                <pre className="mt-4 overflow-x-auto rounded-xl bg-[#07111c] p-3 text-[11.5px] leading-relaxed text-[#d7fff6]">{result.cypher}</pre>
              ) : null}
            </article>
            <aside className="rounded-2xl border border-hairline bg-surface-card p-5">
              <div className="flex items-center gap-2 text-[13px] font-semibold text-ink-0">
                <GitBranch className="size-4 text-[#0f766e]" aria-hidden />
                Sources
              </div>
              <ul className="mt-3 space-y-3">
                {result.sources.map((source, index) => (
                  <li key={`${source.nodeId}-${index}`}>
                    <p className="text-[13px] font-medium text-ink-0">{source.label}</p>
                    <p className="text-[12px] text-muted">{source.kind} · {source.detail}</p>
                  </li>
                ))}
                {result.sources.length === 0 ? <li className="text-[12.5px] text-muted">No source node was matched.</li> : null}
              </ul>
            </aside>
          </section>
        ) : null}

        <section className="grid gap-4 lg:grid-cols-2">
          <article className="rounded-2xl border border-hairline bg-surface-card p-5">
            <h2 className="text-[15px] font-semibold text-ink-0">Who the graph treats as central</h2>
            <p className="mt-1 text-[12px] text-muted">
              {brief.data?.centralityMethod
                ? `Ranked by ${brief.data.centralityMethod}, computed in the API over relationships read from Relate. Right column: score · direct connections.`
                : "Right column: direct connections."}
            </p>
            <ul className="mt-3 space-y-2">
              {(brief.data?.centralPeople ?? []).map((person) => (
                <li key={person.name} className="flex items-center justify-between gap-3 text-[13px]">
                  <span>
                    <span className="font-medium text-ink-0">{person.name}</span>
                    <span className="block text-[12px] text-muted">{person.role}</span>
                  </span>
                  <span className="tabular-nums text-muted">
                    {person.score != null ? `${person.score.toFixed(3)} · ` : ""}
                    {person.connections}
                  </span>
                </li>
              ))}
            </ul>
          </article>

          <div className="grid gap-4">
            <form onSubmit={recordDecision} className="rounded-2xl border border-hairline bg-surface-card p-5">
              <h2 className="text-[15px] font-semibold text-ink-0">Record a decision</h2>
              <p className="mt-1 text-[12.5px] text-muted">
                Writes Decision -DECIDED_BY-&gt; Person, -BASED_ON-&gt; Document and -AFFECTS-&gt; the named node into the Relate store.
                Whether it survives a restart depends on the host keeping the store file (see the store line above).
              </p>
              <div className="mt-3 grid gap-2">
                <input value={decision.title} onChange={(event) => setDecision({ ...decision, title: event.target.value })} placeholder="Decision title" aria-label="Decision title" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                <textarea value={decision.summary} onChange={(event) => setDecision({ ...decision, summary: event.target.value })} placeholder="What was decided" aria-label="What was decided" rows={3} className="rounded-lg border border-hairline px-3 py-2 text-[13px]" />
                <input value={decision.decidedBy} onChange={(event) => setDecision({ ...decision, decidedBy: event.target.value })} placeholder="Decided by (person)" aria-label="Decided by" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                <input value={decision.basedOn} onChange={(event) => setDecision({ ...decision, basedOn: event.target.value })} placeholder="Based on (document)" aria-label="Based on document" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                <input value={decision.affects} onChange={(event) => setDecision({ ...decision, affects: event.target.value })} placeholder="Affects (project, mine, …)" aria-label="Affects" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                <button type="submit" className="h-10 rounded-lg bg-primary-600 text-[13px] font-semibold text-white">Record decision</button>
              </div>
            </form>

            <form onSubmit={recordFact} className="rounded-2xl border border-hairline bg-surface-card p-5">
              <h2 className="text-[15px] font-semibold text-ink-0">Record a fact</h2>
              <p className="mt-1 text-[12.5px] text-muted">Writes Fact -EXTRACTED_FROM-&gt; Document. The document must already be in the graph.</p>
              <div className="mt-3 grid gap-2">
                <textarea value={fact.statement} onChange={(event) => setFact({ ...fact, statement: event.target.value })} placeholder="Fact statement" aria-label="Fact statement" rows={2} className="rounded-lg border border-hairline px-3 py-2 text-[13px]" />
                <input value={fact.document} onChange={(event) => setFact({ ...fact, document: event.target.value })} placeholder="Source document (id or exact name)" aria-label="Source document" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                <div className="grid grid-cols-2 gap-2">
                  <input value={fact.confidence} onChange={(event) => setFact({ ...fact, confidence: event.target.value })} inputMode="decimal" placeholder="Confidence 0–1" aria-label="Confidence" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                  <input value={fact.pageRef} onChange={(event) => setFact({ ...fact, pageRef: event.target.value })} inputMode="numeric" placeholder="Page" aria-label="Page" className="h-10 rounded-lg border border-hairline px-3 text-[13px]" />
                </div>
                <button type="submit" className="h-10 rounded-lg bg-primary-600 text-[13px] font-semibold text-white">Record fact</button>
              </div>
            </form>
            {saved ? <p className="text-[12.5px] text-success">Recorded: {saved}</p> : null}
          </div>
        </section>

        {brief.data?.recentDecisions?.length ? (
          <section className="rounded-2xl border border-hairline bg-surface-card p-5">
            <h2 className="text-[15px] font-semibold text-ink-0">Decisions already in the graph</h2>
            <ul className="mt-3 space-y-3">
              {brief.data.recentDecisions.map((decision) => (
                <li key={decision.title}>
                  <p className="text-[13.5px] font-medium text-ink-0">{decision.title}</p>
                  <p className="text-[12px] text-muted">{decision.decidedOn} — {decision.summary}</p>
                </li>
              ))}
            </ul>
          </section>
        ) : null}
      </div>
    </>
  );
}
