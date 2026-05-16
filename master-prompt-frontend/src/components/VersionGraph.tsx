import { useState, useEffect } from "react";
import { api, Character, Branch, GenerationRecord, HistoryGraph } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { GitBranch, GitCommit, Plus, ArrowLeftRight, GitMerge } from "lucide-react";

interface VersionGraphProps {
  character: Character;
}

const BRANCH_COLORS = [
  "bg-blue-500", "bg-green-500", "bg-purple-500", "bg-orange-500",
  "bg-pink-500", "bg-cyan-500", "bg-yellow-500", "bg-red-500",
];

export function VersionGraphView({ character }: VersionGraphProps) {
  const [branches, setBranches] = useState<Branch[]>([]);
  const [records, setRecords] = useState<GenerationRecord[]>([]);
  const [graph, setGraph] = useState<HistoryGraph | null>(null);
  const [selectedBranch, setSelectedBranch] = useState<string>("");
  const [showNewBranch, setShowNewBranch] = useState(false);
  const [newBranchName, setNewBranchName] = useState("");
  const [showNewRecord, setShowNewRecord] = useState(false);
  const [newRecordForm, setNewRecordForm] = useState({
    prompt: "", negative_prompt: "", seed: "42", commit_message: "",
    sampler: "Euler a", steps: "20", cfg_scale: "7.0",
  });
  const [selectedRecords, setSelectedRecords] = useState<string[]>([]);
  const [diffResult, setDiffResult] = useState<Record<string, unknown> | null>(null);

  const loadData = async () => {
    try {
      const [b, r, g] = await Promise.all([
        api.listBranches(character.id),
        api.listRecords(undefined, character.id),
        api.getHistoryGraph(character.id),
      ]);
      setBranches(b);
      setRecords(r);
      setGraph(g);
    } catch {
      // silently fail if no data
    }
  };

  useEffect(() => { loadData(); }, [character.id]);

  const createBranch = async () => {
    if (!newBranchName) return;
    await api.createBranch({
      character_id: character.id,
      name: newBranchName,
      parent_branch_id: selectedBranch || undefined,
    });
    setNewBranchName("");
    setShowNewBranch(false);
    loadData();
  };

  const createRecord = async () => {
    if (!selectedBranch || !newRecordForm.prompt) return;
    const lastRecord = records.find((r) => r.branch_id === selectedBranch);
    await api.createRecord({
      branch_id: selectedBranch,
      character_id: character.id,
      parent_record_id: lastRecord?.id,
      prompt_used: newRecordForm.prompt,
      negative_prompt_used: newRecordForm.negative_prompt,
      seed: parseInt(newRecordForm.seed) || 42,
      sampler: newRecordForm.sampler,
      steps: parseInt(newRecordForm.steps) || 20,
      cfg_scale: parseFloat(newRecordForm.cfg_scale) || 7.0,
      commit_message: newRecordForm.commit_message,
    });
    setShowNewRecord(false);
    setNewRecordForm({ prompt: "", negative_prompt: "", seed: "42", commit_message: "", sampler: "Euler a", steps: "20", cfg_scale: "7.0" });
    loadData();
  };

  const handleDiff = async () => {
    if (selectedRecords.length !== 2) return;
    const result = await api.diffRecords(selectedRecords[0], selectedRecords[1]);
    setDiffResult(result as unknown as Record<string, unknown>);
  };

  const toggleRecordSelection = (id: string) => {
    setSelectedRecords((prev) => {
      if (prev.includes(id)) return prev.filter((r) => r !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  return (
    <div className="space-y-4">
      {/* Branches */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-base">
              <GitBranch className="h-4 w-4" /> Branches
            </CardTitle>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={() => setShowNewBranch(!showNewBranch)}>
                <Plus className="mr-1 h-3 w-3" /> New Branch
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {showNewBranch && (
            <div className="flex gap-2 mb-3">
              <Input
                value={newBranchName}
                onChange={(e) => setNewBranchName(e.target.value)}
                placeholder="Branch name"
                className="h-8"
              />
              <Button size="sm" onClick={createBranch}>Create</Button>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            {branches.map((b, idx) => (
              <button
                key={b.id}
                onClick={() => setSelectedBranch(b.id)}
                className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                  selectedBranch === b.id
                    ? "bg-zinc-900 text-white"
                    : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${BRANCH_COLORS[idx % BRANCH_COLORS.length]}`} />
                {b.name}
                <span className="text-zinc-400 ml-1">({b.record_count})</span>
              </button>
            ))}
            {branches.length === 0 && (
              <p className="text-sm text-zinc-400">No branches yet. Create one to start tracking generations.</p>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Graph visualization */}
      {graph && graph.nodes.length > 0 && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Generation Timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="relative">
              {graph.nodes.map((node, idx) => {
                const branchIdx = branches.findIndex((b) => b.id === node.branch_id);
                const color = BRANCH_COLORS[branchIdx % BRANCH_COLORS.length] || "bg-zinc-500";
                const isSelected = selectedRecords.includes(node.id);

                return (
                  <div
                    key={node.id}
                    className={`flex items-center gap-3 p-2 rounded-lg mb-1 cursor-pointer transition-colors ${
                      isSelected ? "bg-blue-50 ring-1 ring-blue-300" : "hover:bg-zinc-50"
                    }`}
                    onClick={() => toggleRecordSelection(node.id)}
                  >
                    <div className="flex items-center gap-2 shrink-0">
                      <div className={`h-3 w-3 rounded-full ${color}`} />
                      {idx < graph.nodes.length - 1 && (
                        <div className="absolute ml-1.5 mt-6 w-0.5 h-4 bg-zinc-200" />
                      )}
                    </div>
                    <GitCommit className="h-4 w-4 text-zinc-400 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{node.label}</p>
                      <p className="text-xs text-zinc-400">
                        Seed: {node.seed} | {new Date(node.timestamp).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="flex items-center gap-2 text-xs text-zinc-500 mt-3 pt-3 border-t">
              <Badge variant="secondary">{graph.total_commits} commits</Badge>
              <Badge variant="secondary">{graph.branch_count} branches</Badge>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Actions */}
      <div className="flex gap-2">
        {selectedBranch && (
          <Button variant="outline" size="sm" onClick={() => setShowNewRecord(!showNewRecord)}>
            <GitCommit className="mr-1 h-3 w-3" /> New Generation Record
          </Button>
        )}
        {selectedRecords.length === 2 && (
          <Button variant="outline" size="sm" onClick={handleDiff}>
            <ArrowLeftRight className="mr-1 h-3 w-3" /> Diff Selected
          </Button>
        )}
      </div>

      {/* New Record Form */}
      {showNewRecord && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">New Generation Record</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1">
              <Label className="text-xs">Prompt Used</Label>
              <Textarea
                value={newRecordForm.prompt}
                onChange={(e) => setNewRecordForm({ ...newRecordForm, prompt: e.target.value })}
                placeholder="The prompt used for this generation"
                className="min-h-16 text-sm font-mono"
              />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div className="space-y-1">
                <Label className="text-xs">Seed</Label>
                <Input value={newRecordForm.seed} onChange={(e) => setNewRecordForm({ ...newRecordForm, seed: e.target.value })} className="h-8 text-xs" />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">Steps</Label>
                <Input value={newRecordForm.steps} onChange={(e) => setNewRecordForm({ ...newRecordForm, steps: e.target.value })} className="h-8 text-xs" />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">CFG Scale</Label>
                <Input value={newRecordForm.cfg_scale} onChange={(e) => setNewRecordForm({ ...newRecordForm, cfg_scale: e.target.value })} className="h-8 text-xs" />
              </div>
            </div>
            <div className="space-y-1">
              <Label className="text-xs">Commit Message</Label>
              <Input
                value={newRecordForm.commit_message}
                onChange={(e) => setNewRecordForm({ ...newRecordForm, commit_message: e.target.value })}
                placeholder="What changed in this generation?"
                className="h-8 text-sm"
              />
            </div>
            <Button size="sm" onClick={createRecord}>
              <GitCommit className="mr-1 h-3 w-3" /> Create Record
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Diff Result */}
      {diffResult && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <GitMerge className="h-4 w-4" /> Diff Result
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <p className="text-sm font-medium">{String(diffResult.summary)}</p>
            {Array.isArray(diffResult.added_tokens) && diffResult.added_tokens.length > 0 && (
              <div>
                <Label className="text-xs text-green-600">Added</Label>
                <div className="flex flex-wrap gap-1">
                  {diffResult.added_tokens.map((t: string, i: number) => (
                    <Badge key={i} className="bg-green-100 text-green-800 text-xs">+ {t}</Badge>
                  ))}
                </div>
              </div>
            )}
            {Array.isArray(diffResult.removed_tokens) && diffResult.removed_tokens.length > 0 && (
              <div>
                <Label className="text-xs text-red-600">Removed</Label>
                <div className="flex flex-wrap gap-1">
                  {diffResult.removed_tokens.map((t: string, i: number) => (
                    <Badge key={i} className="bg-red-100 text-red-800 text-xs">- {t}</Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
