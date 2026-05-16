import { useState } from "react";
import { api, Character, CompileResult, PromptTemplate } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Slider } from "@/components/ui/slider";
import { Copy, Sparkles, Scale, AlertTriangle, Zap } from "lucide-react";

interface PromptCompilerProps {
  character: Character;
  templates: PromptTemplate[];
}

export function PromptCompilerView({ character, templates }: PromptCompilerProps) {
  const [selectedTemplate, setSelectedTemplate] = useState<string>("");
  const [variables, setVariables] = useState<Record<string, string>>({});
  const [maxTokens, setMaxTokens] = useState(75);
  const [applyBalancing, setApplyBalancing] = useState(false);
  const [sceneAdditions, setSceneAdditions] = useState("");
  const [result, setResult] = useState<CompileResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const dynamicTraits = character.traits?.filter((t) => t.trait_type === "dynamic") || [];

  const compile = async () => {
    setLoading(true);
    setError("");
    try {
      const additions = sceneAdditions
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .map((s) => ({ value: s, weight: 1.2 }));

      const res = await api.compilePrompt({
        character_id: character.id,
        template_id: selectedTemplate || undefined,
        variables,
        max_tokens: maxTokens,
        apply_weight_balancing: applyBalancing && additions.length > 0,
        scene_additions: additions,
      });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Compilation failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Sparkles className="h-4 w-4" /> Prompt Compiler
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {templates.length > 0 && (
            <div className="space-y-2">
              <Label>Template (optional)</Label>
              <select
                value={selectedTemplate}
                onChange={(e) => setSelectedTemplate(e.target.value)}
                className="flex h-9 w-full rounded-md border border-zinc-200 bg-transparent px-3 py-1 text-sm"
              >
                <option value="">No template</option>
                {templates.map((t) => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))}
              </select>
            </div>
          )}

          {dynamicTraits.length > 0 && (
            <div className="space-y-2">
              <Label>Dynamic Variables</Label>
              <div className="grid grid-cols-2 gap-2">
                {dynamicTraits.map((t) => (
                  <div key={t.id}>
                    <Label className="text-xs text-zinc-500">{`{{${t.name}}}`}</Label>
                    <Input
                      value={variables[t.name] || ""}
                      onChange={(e) => setVariables({ ...variables, [t.name]: e.target.value })}
                      placeholder={t.value}
                      className="h-8 text-sm"
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="space-y-2">
            <Label>Max Tokens: {maxTokens}</Label>
            <Slider value={[maxTokens]} onValueChange={([v]) => setMaxTokens(v)} min={25} max={300} step={5} />
          </div>

          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="balancing"
                checked={applyBalancing}
                onChange={(e) => setApplyBalancing(e.target.checked)}
                className="rounded"
              />
              <Label htmlFor="balancing" className="flex items-center gap-1">
                <Scale className="h-3 w-3" /> Dynamic Weight Balancing
              </Label>
            </div>
            {applyBalancing && (
              <Textarea
                value={sceneAdditions}
                onChange={(e) => setSceneAdditions(e.target.value)}
                placeholder="Scene additions (comma-separated): e.g., holding a giant glowing sword, dark forest background"
                className="min-h-16 text-sm font-mono"
              />
            )}
          </div>

          <Button onClick={compile} disabled={loading} className="w-full">
            <Zap className="mr-2 h-4 w-4" />
            {loading ? "Compiling..." : "Compile Prompt"}
          </Button>

          {error && (
            <div className="flex items-center gap-2 p-3 bg-red-50 rounded-lg text-sm text-red-700">
              <AlertTriangle className="h-4 w-4" /> {error}
            </div>
          )}
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Compiled Result</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <Label className="text-xs text-zinc-500">Positive Prompt</Label>
                <div className="flex items-center gap-2">
                  <Badge variant={result.needs_splitting ? "destructive" : "secondary"}>
                    {result.token_count} tokens
                    {result.needs_splitting && ` (${result.chunk_count} chunks)`}
                  </Badge>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-6 w-6"
                    onClick={() => navigator.clipboard.writeText(result.compiled_prompt)}
                  >
                    <Copy className="h-3 w-3" />
                  </Button>
                </div>
              </div>
              <pre className="p-3 bg-zinc-900 text-zinc-100 rounded-lg text-sm font-mono whitespace-pre-wrap break-words">
                {result.compiled_prompt}
              </pre>
            </div>

            {result.compiled_negative && (
              <div>
                <div className="flex items-center justify-between mb-1">
                  <Label className="text-xs text-zinc-500">Negative Prompt</Label>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-6 w-6"
                    onClick={() => navigator.clipboard.writeText(result.compiled_negative)}
                  >
                    <Copy className="h-3 w-3" />
                  </Button>
                </div>
                <pre className="p-3 bg-red-950 text-red-200 rounded-lg text-sm font-mono whitespace-pre-wrap break-words">
                  {result.compiled_negative}
                </pre>
              </div>
            )}

            {Object.keys(result.weight_map).length > 0 && (
              <div>
                <Label className="text-xs text-zinc-500">Weight Map</Label>
                <div className="flex flex-wrap gap-1 mt-1">
                  {Object.entries(result.weight_map).map(([token, weight]) => (
                    <Badge key={token} variant="outline" className="font-mono text-xs">
                      {token}: {weight}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {result.weight_balance && (
              <div className="p-3 bg-amber-50 rounded-lg">
                <Label className="text-xs text-amber-700 font-medium">Weight Balance Report</Label>
                <p className="text-sm text-amber-800 mt-1">{result.weight_balance.summary}</p>
                {result.weight_balance.adjustments.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {result.weight_balance.adjustments.map((adj, i) => (
                      <div key={i} className="text-xs text-amber-700 font-mono">
                        {adj.trait_name}: {adj.original_weight} → {adj.adjusted_weight}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
