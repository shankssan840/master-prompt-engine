const RAW_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function parseApiUrl(raw: string): { base: string; authHeader?: string } {
  try {
    const u = new URL(raw);
    if (u.username) {
      const creds = btoa(`${decodeURIComponent(u.username)}:${decodeURIComponent(u.password)}`);
      u.username = "";
      u.password = "";
      return { base: u.origin + u.pathname.replace(/\/$/, ""), authHeader: `Basic ${creds}` };
    }
    return { base: raw.replace(/\/$/, "") };
  } catch {
    return { base: raw.replace(/\/$/, "") };
  }
}

const { base: API_BASE, authHeader: AUTH_HEADER } = parseApiUrl(RAW_URL);

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (AUTH_HEADER) headers["Authorization"] = AUTH_HEADER;
  const res = await fetch(`${API_BASE}${path}`, {
    headers,
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

// Characters
export const api = {
  // Characters
  listCharacters: () => request<Character[]>("/api/characters"),
  createCharacter: (data: CharacterCreate) =>
    request<Character>("/api/characters", { method: "POST", body: JSON.stringify(data) }),
  getCharacter: (id: string) => request<Character>(`/api/characters/${id}`),
  updateCharacter: (id: string, data: Partial<CharacterCreate>) =>
    request<Character>(`/api/characters/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteCharacter: (id: string) =>
    request<{ status: string }>(`/api/characters/${id}`, { method: "DELETE" }),

  // Traits
  addTrait: (charId: string, data: TraitCreate) =>
    request<Trait>(`/api/characters/${charId}/traits`, { method: "POST", body: JSON.stringify(data) }),
  updateTrait: (charId: string, traitId: string, data: TraitCreate) =>
    request<Trait>(`/api/characters/${charId}/traits/${traitId}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteTrait: (charId: string, traitId: string) =>
    request<{ status: string }>(`/api/characters/${charId}/traits/${traitId}`, { method: "DELETE" }),

  // Prompts
  listTemplates: () => request<PromptTemplate[]>("/api/prompts/templates"),
  createTemplate: (data: TemplateCreate) =>
    request<PromptTemplate>("/api/prompts/templates", { method: "POST", body: JSON.stringify(data) }),
  deleteTemplate: (id: string) =>
    request<{ status: string }>(`/api/prompts/templates/${id}`, { method: "DELETE" }),
  compilePrompt: (data: CompileRequest) =>
    request<CompileResult>("/api/prompts/compile", { method: "POST", body: JSON.stringify(data) }),
  balanceWeights: (data: BalanceRequest) =>
    request<BalanceReport>("/api/prompts/balance", { method: "POST", body: JSON.stringify(data) }),
  listPromptHistory: (characterId?: string) =>
    request<GeneratedPrompt[]>(`/api/prompts/history${characterId ? `?character_id=${characterId}` : ""}`),

  // Generations
  listBranches: (characterId?: string) =>
    request<Branch[]>(`/api/generations/branches${characterId ? `?character_id=${characterId}` : ""}`),
  createBranch: (data: BranchCreate) =>
    request<Branch>("/api/generations/branches", { method: "POST", body: JSON.stringify(data) }),
  listRecords: (branchId?: string, characterId?: string) => {
    const params = new URLSearchParams();
    if (branchId) params.set("branch_id", branchId);
    if (characterId) params.set("character_id", characterId);
    const qs = params.toString();
    return request<GenerationRecord[]>(`/api/generations/records${qs ? `?${qs}` : ""}`);
  },
  createRecord: (data: RecordCreate) =>
    request<GenerationRecord>("/api/generations/records", { method: "POST", body: JSON.stringify(data) }),
  diffRecords: (a: string, b: string) =>
    request<DiffResult>(`/api/generations/diff?record_id_a=${a}&record_id_b=${b}`, { method: "POST" }),
  mergeRecords: (data: MergeRequest) =>
    request<MergeResult>("/api/generations/merge", { method: "POST", body: JSON.stringify(data) }),
  getHistoryGraph: (characterId: string) =>
    request<HistoryGraph>(`/api/generations/graph/${characterId}`),

  // Seed
  anchorSeed: (seed: number, characterId: string) =>
    request<SeedAnchor>("/api/generations/seed/anchor", { method: "POST", body: JSON.stringify({ seed, character_id: characterId }) }),
  seedVariations: (data: SeedVariationRequest) =>
    request<SeedVariation[]>("/api/generations/seed/variations", { method: "POST", body: JSON.stringify(data) }),
  blendSeeds: (data: SeedBlendRequest) =>
    request<SeedBlendResult>("/api/generations/seed/blend", { method: "POST", body: JSON.stringify(data) }),

  // Orchestrator
  testConnection: (a1111Url?: string, comfyuiUrl?: string) =>
    request<ConnectionStatus>("/api/orchestrator/test-connection", {
      method: "POST",
      body: JSON.stringify({ a1111_url: a1111Url || "http://127.0.0.1:7860", comfyui_url: comfyuiUrl || "http://127.0.0.1:8188" }),
    }),
  generate: (data: GenerateImageRequest) =>
    request<GenerateImageResult>("/api/orchestrator/generate", { method: "POST", body: JSON.stringify(data) }),
  buildWorkflow: (data: GenerateImageRequest) =>
    request<{ workflow: Record<string, unknown> }>("/api/orchestrator/build-workflow", { method: "POST", body: JSON.stringify(data) }),

  // Sessions
  listSessions: () => request<Session[]>("/api/sessions"),
  createSession: (data: SessionCreate) =>
    request<Session>("/api/sessions", { method: "POST", body: JSON.stringify(data) }),
  updateSession: (id: string, data: Partial<SessionCreate>) =>
    request<Session>(`/api/sessions/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteSession: (id: string) =>
    request<{ status: string }>(`/api/sessions/${id}`, { method: "DELETE" }),
};

// Types
export interface Trait {
  id: string;
  character_id: string;
  name: string;
  value: string;
  weight: number;
  trait_type: string;
  category: string;
}

export interface Character {
  id: string;
  name: string;
  description: string;
  base_prompt: string;
  negative_prompt: string;
  reference_image_path: string;
  model_hash: string;
  tags: string[];
  traits: Trait[];
  created_at: string;
  updated_at: string;
}

export interface TraitCreate {
  name: string;
  value: string;
  weight: number;
  trait_type: string;
  category: string;
}

export interface CharacterCreate {
  name: string;
  description?: string;
  base_prompt: string;
  negative_prompt?: string;
  reference_image_path?: string;
  model_hash?: string;
  tags?: string[];
  traits?: TraitCreate[];
}

export interface PromptTemplate {
  id: string;
  name: string;
  template: string;
  variables: Record<string, string>;
  category: string;
  max_tokens: number;
  created_at: string;
}

export interface TemplateCreate {
  name: string;
  template: string;
  variables?: Record<string, string>;
  category?: string;
  max_tokens?: number;
}

export interface CompileRequest {
  character_id: string;
  template_id?: string;
  variables?: Record<string, string>;
  max_tokens?: number;
  apply_weight_balancing?: boolean;
  scene_additions?: Array<{ value: string; weight: number }>;
}

export interface CompileResult {
  id: string;
  compiled_prompt: string;
  compiled_negative: string;
  token_count: number;
  needs_splitting: boolean;
  chunk_count: number;
  weight_map: Record<string, number>;
  weight_balance?: BalanceReport;
}

export interface BalanceRequest {
  character_id: string;
  new_additions: Array<{ value: string; weight: number }>;
}

export interface BalanceReport {
  attention_load: number;
  adjustments: Array<{
    trait_name: string;
    original_weight: number;
    adjusted_weight: number;
    reason: string;
  }>;
  balanced_traits: Array<Record<string, unknown>>;
  summary: string;
}

export interface GeneratedPrompt {
  id: string;
  character_id: string;
  template_id: string;
  compiled_prompt: string;
  compiled_negative: string;
  token_count: number;
  weight_map: Record<string, number>;
  variables_used: Record<string, string>;
  quality_score: number | null;
  created_at: string;
}

export interface Branch {
  id: string;
  character_id: string;
  name: string;
  parent_branch_id: string | null;
  fork_point_record_id: string | null;
  record_count: number;
  created_at: string;
}

export interface BranchCreate {
  character_id: string;
  name?: string;
  parent_branch_id?: string;
  fork_point_record_id?: string;
}

export interface GenerationRecord {
  id: string;
  branch_id: string;
  character_id: string;
  parent_record_id: string | null;
  prompt_used: string;
  negative_prompt_used: string;
  seed: number;
  model_hash: string;
  sampler: string;
  steps: number;
  cfg_scale: number;
  width: number;
  height: number;
  image_path: string;
  metadata_json: Record<string, unknown>;
  weight_snapshot: Record<string, number>;
  commit_message: string;
  quality_score: number | null;
  created_at: string;
}

export interface RecordCreate {
  branch_id: string;
  character_id: string;
  parent_record_id?: string;
  prompt_used: string;
  negative_prompt_used?: string;
  seed: number;
  model_hash?: string;
  sampler?: string;
  steps?: number;
  cfg_scale?: number;
  width?: number;
  height?: number;
  image_path?: string;
  weight_snapshot?: Record<string, number>;
  metadata_json?: Record<string, unknown>;
  commit_message?: string;
}

export interface DiffResult {
  added_tokens: string[];
  removed_tokens: string[];
  weight_changes: Array<{ token: string; from_weight: number; to_weight: number; delta: number }>;
  seed_changed: boolean;
  model_changed: boolean;
  summary: string;
}

export interface MergeRequest {
  record_id_a: string;
  record_id_b: string;
  merge_ratio?: number;
}

export interface MergeResult {
  merged_prompt: string;
  merged_weights: Record<string, number>;
  merge_ratio: number;
  common_tokens: string[];
  unique_a: string[];
  unique_b: string[];
  stats: { total_tokens: number; from_a: number; from_b: number; shared: number };
}

export interface HistoryGraph {
  nodes: Array<{
    id: string;
    label: string;
    branch_id: string;
    x: number;
    seed: number;
    image_path: string;
    timestamp: string;
  }>;
  edges: Array<{ source: string; target: string; type: string }>;
  branch_count: number;
  total_commits: number;
}

export interface SeedAnchor {
  anchor_seed: number;
  character_id: string;
  seed_hash: string;
  subseed_strength: number;
  status: string;
}

export interface SeedVariationRequest {
  anchor_seed: number;
  count?: number;
  min_strength?: number;
  max_strength?: number;
}

export interface SeedVariation {
  seed: number;
  variation_strength: number;
  deviation_estimate: number;
  method: string;
  parent_seed: number;
}

export interface SeedBlendRequest {
  seed_a: number;
  seed_b: number;
  blend_ratio?: number;
}

export interface SeedBlendResult {
  blended_seed: number;
  seed_a: number;
  seed_b: number;
  blend_ratio: number;
  distance_from_a: number;
  distance_from_b: number;
}

export interface ConnectionStatus {
  a1111: { connected: boolean; error?: string; backend: string; model?: string };
  comfyui: { connected: boolean; error?: string; backend: string };
}

export interface GenerateImageRequest {
  prompt: string;
  negative_prompt?: string;
  seed?: number;
  subseed?: number;
  subseed_strength?: number;
  steps?: number;
  cfg_scale?: number;
  width?: number;
  height?: number;
  sampler_name?: string;
  model_hash?: string;
  backend?: string;
  controlnet_args?: Array<Record<string, unknown>>;
  controlnet_model?: string;
  controlnet_image?: string;
  ip_adapter_model?: string;
  ip_adapter_image?: string;
}

export interface GenerateImageResult {
  backend: string;
  success?: boolean;
  images?: string[];
  seed?: number;
  subseed?: number;
  error?: string;
  result?: Record<string, unknown>;
}

export interface Session {
  id: string;
  name: string;
  description: string;
  active_character_id: string | null;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface SessionCreate {
  name: string;
  description?: string;
  active_character_id?: string;
  settings?: Record<string, unknown>;
}
