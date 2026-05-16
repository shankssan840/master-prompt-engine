import { Character } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { User, Pencil, Trash2, Copy, Sparkles } from "lucide-react";

interface CharacterCardProps {
  character: Character;
  onSelect: (character: Character) => void;
  onEdit: (character: Character) => void;
  onDelete: (id: string) => void;
  onCompile: (character: Character) => void;
  selected?: boolean;
}

export function CharacterCard({ character, onSelect, onEdit, onDelete, onCompile, selected }: CharacterCardProps) {
  const staticTraits = character.traits?.filter((t) => t.trait_type === "static") || [];
  const dynamicTraits = character.traits?.filter((t) => t.trait_type === "dynamic") || [];

  return (
    <Card
      className={`cursor-pointer transition-all hover:shadow-lg ${selected ? "ring-2 ring-zinc-900" : ""}`}
      onClick={() => onSelect(character)}
    >
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-zinc-100">
              <User className="h-5 w-5 text-zinc-600" />
            </div>
            <div>
              <CardTitle className="text-lg">{character.name}</CardTitle>
              <CardDescription className="line-clamp-1">{character.description || "No description"}</CardDescription>
            </div>
          </div>
          <div className="flex gap-1">
            <Button variant="ghost" size="icon" onClick={(e) => { e.stopPropagation(); onCompile(character); }} title="Compile Prompt">
              <Sparkles className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" onClick={(e) => { e.stopPropagation(); onEdit(character); }} title="Edit">
              <Pencil className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" onClick={(e) => { e.stopPropagation(); onDelete(character.id); }} title="Delete">
              <Trash2 className="h-4 w-4 text-red-500" />
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div>
            <p className="mb-1 text-xs font-medium text-zinc-500">Base Prompt</p>
            <div className="flex items-start gap-1">
              <p className="line-clamp-2 text-sm text-zinc-700 font-mono bg-zinc-50 rounded p-2 flex-1">
                {character.base_prompt}
              </p>
              <Button
                variant="ghost"
                size="icon"
                className="shrink-0 h-8 w-8"
                onClick={(e) => {
                  e.stopPropagation();
                  navigator.clipboard.writeText(character.base_prompt);
                }}
                title="Copy prompt"
              >
                <Copy className="h-3 w-3" />
              </Button>
            </div>
          </div>

          {staticTraits.length > 0 && (
            <div>
              <p className="mb-1 text-xs font-medium text-zinc-500">Static Traits</p>
              <div className="flex flex-wrap gap-1">
                {staticTraits.map((t) => (
                  <Badge key={t.id} variant="secondary" className="text-xs">
                    {t.value}
                    {t.weight !== 1.0 && <span className="ml-1 text-zinc-400">:{t.weight}</span>}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {dynamicTraits.length > 0 && (
            <div>
              <p className="mb-1 text-xs font-medium text-zinc-500">Dynamic Variables</p>
              <div className="flex flex-wrap gap-1">
                {dynamicTraits.map((t) => (
                  <Badge key={t.id} variant="outline" className="text-xs">
                    {`{{${t.name}}}`}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {character.tags && character.tags.length > 0 && (
            <div className="flex flex-wrap gap-1 pt-1 border-t">
              {character.tags.map((tag, i) => (
                <span key={i} className="text-xs text-zinc-400">#{tag}</span>
              ))}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
