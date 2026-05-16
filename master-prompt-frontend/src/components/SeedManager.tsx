import { useState } from "react";
import { api, Character, SeedVariation, SeedBlendResult } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Slider } from "@/components/ui/slider";
import { Anchor, Shuffle, GitMerge, Zap } from "lucide-react";

interface SeedManagerProps {
  character: Character;
}

export function SeedManagerView({ character }: SeedManagerProps) {
  const [anchorSeed, setAnchorSeed] = useState("");
  const [anchorResult, setAnchorResult] = useState<Record<string, unknown> | null>(null);
  const [variationCount, setVariationCount] = useState(5);
  const [minStrength, setMinStrength] = useState(0.05);
  const [maxStrength, setMaxStrength] = useState(0.35);
  const [variations, setVariations] = useState<SeedVariation[]>([]);

  const [seedA, setSeedA] = useState("");
  const [seedB, setSeedB] = useState("");
  const [blendRatio, setBlendRatio] = useState(0.5);
  const [blendResult, setBlendResult] = useState<SeedBlendResult | null>(null);

  const handleAnchor = async () => {
    const seed = parseInt(anchorSeed);
    if (isNaN(seed)) return;
    const result = await api.anchorSeed(seed, character.id);
    setAnchorResult(result as unknown as Record<string, unknown>);
  };

  const generateVariations = async () => {
    const seed = parseInt(anchorSeed);
    if (isNaN(seed)) return;
    const result = await api.seedVariations({
      anchor_seed: seed,
      count: variationCount,
      min_strength: minStrength,
      max_strength: maxStrength,
    });
    setVariations(result);
  };

  const handleBlend = async () => {
    const a = parseInt(seedA);
    const b = parseInt(seedB);
    if (isNaN(a) || isNaN(b)) return;
    const result = await api.blendSeeds({ seed_a: a, seed_b: b, blend_ratio: blendRatio });
    setBlendResult(result);
  };

  return (
    <div className="space-y-4">
      {/* Seed Anchoring */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Anchor className="h-4 w-4" /> Seed Anchoring
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-xs text-zinc-500">
            Anchor a &quot;golden seed&quot; that produced the best result for this character.
            Future generations can use controlled variations of this seed.
          </p>
          <div className="flex gap-2">
            <Input
              value={anchorSeed}
              onChange={(e) => setAnchorSeed(e.target.value)}
              placeholder="Enter seed number (e.g., 42)"
              className="font-mono"
              type="number"
            />
            <Button onClick={handleAnchor}>
              <Anchor className="mr-1 h-4 w-4" /> Anchor
            </Button>
          </div>
          {anchorResult && (
            <div className="p-3 bg-green-50 rounded-lg">
              <p className="text-sm text-green-800">
                Seed {String(anchorResult.anchor_seed)} anchored for {character.name}
              </p>
              <p className="text-xs text-green-600 font-mono mt-1">
                Hash: {String(anchorResult.seed_hash)}
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Variational Series */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Shuffle className="h-4 w-4" /> Variational Series
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-xs text-zinc-500">
            Generate controlled seed variations that gradually increase deviation from the anchor.
          </p>
          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1">
              <Label className="text-xs">Count: {variationCount}</Label>
              <Slider value={[variationCount]} onValueChange={([v]) => setVariationCount(v)} min={2} max={20} step={1} />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">Min Strength: {minStrength}</Label>
              <Slider value={[minStrength]} onValueChange={([v]) => setMinStrength(v)} min={0} max={0.5} step={0.01} />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">Max Strength: {maxStrength}</Label>
              <Slider value={[maxStrength]} onValueChange={([v]) => setMaxStrength(v)} min={0.1} max={1.0} step={0.01} />
            </div>
          </div>
          <Button onClick={generateVariations} disabled={!anchorSeed} className="w-full">
            <Zap className="mr-1 h-4 w-4" /> Generate Variations
          </Button>

          {variations.length > 0 && (
            <div className="space-y-2">
              <Label className="text-xs text-zinc-500">Generated Variations</Label>
              <div className="grid grid-cols-1 gap-1">
                {variations.map((v, i) => (
                  <div key={i} className="flex items-center justify-between p-2 bg-zinc-50 rounded text-sm font-mono">
                    <span>Seed: {v.seed}</span>
                    <div className="flex gap-2">
                      <Badge variant="outline" className="text-xs">
                        strength: {v.variation_strength.toFixed(3)}
                      </Badge>
                      <Badge variant="secondary" className="text-xs">
                        deviation: {(v.deviation_estimate * 100).toFixed(1)}%
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Seed Blending */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <GitMerge className="h-4 w-4" /> Seed Blending
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-xs text-zinc-500">
            Blend two seeds together for character merging.
          </p>
          <div className="grid grid-cols-2 gap-2">
            <div className="space-y-1">
              <Label className="text-xs">Seed A</Label>
              <Input value={seedA} onChange={(e) => setSeedA(e.target.value)} placeholder="First seed" type="number" className="font-mono h-8" />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">Seed B</Label>
              <Input value={seedB} onChange={(e) => setSeedB(e.target.value)} placeholder="Second seed" type="number" className="font-mono h-8" />
            </div>
          </div>
          <div className="space-y-1">
            <Label className="text-xs">Blend Ratio: {blendRatio} (0 = Seed A, 1 = Seed B)</Label>
            <Slider value={[blendRatio]} onValueChange={([v]) => setBlendRatio(v)} min={0} max={1} step={0.05} />
          </div>
          <Button onClick={handleBlend} disabled={!seedA || !seedB} variant="outline" className="w-full">
            <GitMerge className="mr-1 h-4 w-4" /> Blend Seeds
          </Button>

          {blendResult && (
            <div className="p-3 bg-purple-50 rounded-lg space-y-1">
              <p className="text-sm font-medium text-purple-900">
                Blended Seed: <span className="font-mono">{blendResult.blended_seed}</span>
              </p>
              <div className="flex gap-3 text-xs text-purple-700">
                <span>Distance from A: {(blendResult.distance_from_a * 100).toFixed(1)}%</span>
                <span>Distance from B: {(blendResult.distance_from_b * 100).toFixed(1)}%</span>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
