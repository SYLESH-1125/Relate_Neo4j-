export interface BrainPathStep {
  fromLabel: string;
  relationship: string;
  toLabel: string;
}

export interface BrainSource {
  label: string;
  kind: string;
  nodeId: string;
  detail: string;
}

export interface BrainAnswer {
  answer: string;
  intent: string;
  tool?: string;
  path: BrainPathStep[];
  sources: BrainSource[];
  cypher: string;
  remembered: string[];
  /** True only for in-browser preview fixtures: no graph was queried. */
  preview?: boolean;
}

export interface BrainGraphStore {
  engine: string;
  storageMode: "file" | "directory" | "memory" | string;
  /** Relate writes to disk. Says nothing about whether the host keeps the disk. */
  fileBacked: boolean;
  storeAvailable?: boolean;
  /** Declared by the deployment (RELATE_DEPLOYMENT_PERSISTENCE), not detected. */
  deploymentPersistence?: "volume" | "ephemeral" | "unknown" | "none" | string;
  nodes?: number;
  relationships?: number;
  relateVersion?: string | null;
}

export interface BrainBrief {
  graph: string;
  store?: BrainGraphStore | null;
  counts: Record<string, number>;
  /** Ranked by undirected PageRank computed in the API over edges read from Relate. */
  centralPeople: { name: string; role: string; connections: number; score?: number }[];
  centralityMethod?: string;
  recentDecisions: { title: string; decidedOn: string; summary: string }[];
}

/** POST /api/brain/decisions: Decision -DECIDED_BY-> Person, -BASED_ON-> Document, -AFFECTS-> node. */
export interface BrainDecisionInput {
  title: string;
  summary: string;
  decidedBy: string;
  basedOn: string;
  affects: string;
}

/** @deprecated use BrainDecisionInput — this shape always recorded a Decision. */
export type BrainFact = BrainDecisionInput;

/** POST /api/brain/facts: Fact -EXTRACTED_FROM-> an existing Document (id or exact name). */
export interface BrainEvidenceFactInput {
  statement: string;
  document: string;
  confidence: number;
  pageRef: number;
}

export interface BrainWriteResult {
  id: string;
  kind: "Decision" | "Fact" | string;
  title: string;
  links?: string[];
}
