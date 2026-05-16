import { useState } from "react";
import { Character, CharacterCreate, TraitCreate } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Slider } from "@/components/ui/slider";
import { Plus, X } from "lucide-react";

interface CharacterFormProps {
  character?: Character | null;
  onSubmit: (data: CharacterCreate) => void;
  onCancel: () => void;
}

const CATEGORIES = ["facial", "identity", "body", "hair", "clothing", "accessory", "pose", "environment"];

export function CharacterForm({ character, onSubmit, onCancel }: CharacterFormProps) {
  const [name, setName] = useState(character?.name || "");
  const [description, setDescription] = useState(character?.description || "");
  const [basePrompt, setBasePrompt] = useState(character?.base_prompt || "");
  const [negativePrompt, setNegativePrompt] = useState(character?.negative_prompt || "");
  const [tags, setTags] = useState(character?.tags?.join(", ") || "");
  const [traits, setTraits] = useState<TraitCreate[]>(
    character?.traits?.map((t) => ({
      name: t.name,
      value: t.value,
      weight: t.weight,
      trait_type: t.trait_type,
      category: t.category,
    })) || []
  );

  const addTrait = () => {
    setTraits([...traits, { name: "", value: "", weight: 1.0, trait_type: "static", category: "facial" }]);
  };

  const removeTrait = (idx: number) => {
    setTraits(traits.filter((_, i) => i !== idx));
  };

  const updateTrait = (idx: number, field: keyof TraitCreate, value: string | number) => {
    const updated = [...traits];
    updated[idx] = { ...updated[idx], [field]: value };
    setTraits(updated);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      name,
      description,
      base_prompt: basePrompt,
      negative_prompt: negativePrompt,
      tags: tags.split(",").map((t) => t.trim()).filter(Boolean),
      traits,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label htmlFor="name">Character Name</Label>
          <Input id="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g., Aria" required />
        </div>
        <div className="space-y-2">
          <Label htmlFor="tags">Tags (comma-separated)</Label>
          <Input id="tags" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="e.g., fantasy, elf, warrior" />
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="description">Description</Label>
        <Input id="description" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Brief character description" />
      </div>

      <div className="space-y-2">
        <Label htmlFor="basePrompt">Base Prompt</Label>
        <Textarea
          id="basePrompt"
          value={basePrompt}
          onChange={(e) => setBasePrompt(e.target.value)}
          placeholder="e.g., 1girl, silver hair, (red eyes:1.2), detailed face, fantasy armor"
          className="min-h-24 font-mono text-sm"
          required
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="negPrompt">Negative Prompt</Label>
        <Textarea
          id="negPrompt"
          value={negativePrompt}
          onChange={(e) => setNegativePrompt(e.target.value)}
          placeholder="e.g., low quality, blurry, deformed"
          className="min-h-16 font-mono text-sm"
        />
      </div>

      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">Character Traits</CardTitle>
            <Button type="button" variant="outline" size="sm" onClick={addTrait}>
              <Plus className="mr-1 h-3 w-3" /> Add Trait
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          {traits.length === 0 && (
            <p className="text-sm text-zinc-400 text-center py-4">No traits added. Traits define weighted character features.</p>
          )}
          {traits.map((trait, idx) => (
            <div key={idx} className="grid grid-cols-12 gap-2 items-end p-3 bg-zinc-50 rounded-lg">
              <div className="col-span-2 space-y-1">
                <Label className="text-xs">Name</Label>
                <Input value={trait.name} onChange={(e) => updateTrait(idx, "name", e.target.value)} placeholder="eyes" className="h-8 text-xs" />
              </div>
              <div className="col-span-3 space-y-1">
                <Label className="text-xs">Value</Label>
                <Input value={trait.value} onChange={(e) => updateTrait(idx, "value", e.target.value)} placeholder="red eyes" className="h-8 text-xs font-mono" />
              </div>
              <div className="col-span-2 space-y-1">
                <Label className="text-xs">Weight: {trait.weight}</Label>
                <Slider value={[trait.weight]} onValueChange={([v]) => updateTrait(idx, "weight", v)} min={0.1} max={2.0} step={0.05} />
              </div>
              <div className="col-span-2 space-y-1">
                <Label className="text-xs">Type</Label>
                <select
                  value={trait.trait_type}
                  onChange={(e) => updateTrait(idx, "trait_type", e.target.value)}
                  className="flex h-8 w-full rounded-md border border-zinc-200 bg-transparent px-2 py-1 text-xs"
                >
                  <option value="static">Static</option>
                  <option value="dynamic">Dynamic</option>
                </select>
              </div>
              <div className="col-span-2 space-y-1">
                <Label className="text-xs">Category</Label>
                <select
                  value={trait.category}
                  onChange={(e) => updateTrait(idx, "category", e.target.value)}
                  className="flex h-8 w-full rounded-md border border-zinc-200 bg-transparent px-2 py-1 text-xs"
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div className="col-span-1 flex justify-end">
                <Button type="button" variant="ghost" size="icon" className="h-8 w-8" onClick={() => removeTrait(idx)}>
                  <X className="h-3 w-3" />
                </Button>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <div className="flex justify-end gap-2">
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
        <Button type="submit">{character ? "Update Character" : "Create Character"}</Button>
      </div>
    </form>
  );
}
