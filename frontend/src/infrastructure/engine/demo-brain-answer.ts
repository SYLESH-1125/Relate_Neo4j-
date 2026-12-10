import type { BrainAnswer } from "@/src/domain/entities/brain";
import { answerQuestion } from "./knowledge-engine";

/**
 * Preview-mode reply, used only when no API is configured (container.ts picks the mock
 * repositories). It is NOT a graph answer: no Relate store is queried, so it carries no
 * relationship path and no Cypher, and the UI labels it as a preview fixture.
 */
export function demoBrainAnswer(question: string): BrainAnswer {
  const engine = answerQuestion(question);
  return {
    answer: `Preview fixture — no Relate graph is connected, so this text comes from the in-browser sample corpus, not from graph relationships. ${engine.content}`,
    intent: "preview",
    tool: "preview-fixture",
    path: [],
    sources: engine.citations.map((c, index) => ({
      label: c.documentName,
      kind: "Sample document",
      nodeId: `preview-${index}`,
      detail: `Page ${c.page}${c.table ? ` · ${c.table}` : ""}`,
    })),
    cypher: "",
    remembered: [],
    preview: true,
  };
}
