import { useState, useEffect, useCallback } from "react";
import { api, Character, PromptTemplate } from "@/lib/api";
import { CharacterCard } from "@/components/CharacterCard";
import { CharacterForm } from "@/components/CharacterForm";
import { PromptCompilerView } from "@/components/PromptCompiler";
import { VersionGraphView } from "@/components/VersionGraph";
import { SeedManagerView } from "@/components/SeedManager";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Users, Plus, Sparkles, GitBranch, Anchor, LayoutGrid, Search,
  Cpu, X, Settings, BookOpen,
} from "lucide-react";

type TabType = "characters" | "compiler" | "versions" | "seeds" | "templates";

function App() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [templates, setTemplates] = useState<PromptTemplate[]>([]);
  const [selectedCharacter, setSelectedCharacter] = useState<Character | null>(null);
  const [activeTab, setActiveTab] = useState<TabType>("characters");
  const [showForm, setShowForm] = useState(false);
  const [editingCharacter, setEditingCharacter] = useState<Character | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [showTemplateForm, setShowTemplateForm] = useState(false);
  const [newTemplate, setNewTemplate] = useState({ name: "", template: "", category: "", max_tokens: 75 });

  const loadCharacters = useCallback(async () => {
    try {
      const data = await api.listCharacters();
      setCharacters(data);
    } catch {
      // API not available
    }
  }, []);

  const loadTemplates = useCallback(async () => {
    try {
      const data = await api.listTemplates();
      setTemplates(data);
    } catch {
      // API not available
    }
  }, []);

  useEffect(() => {
    loadCharacters();
    loadTemplates();
  }, [loadCharacters, loadTemplates]);

  const handleCreateCharacter = async (data: Parameters<typeof api.createCharacter>[0]) => {
    await api.createCharacter(data);
    setShowForm(false);
    loadCharacters();
  };

  const handleUpdateCharacter = async (data: Parameters<typeof api.createCharacter>[0]) => {
    if (!editingCharacter) return;
    await api.updateCharacter(editingCharacter.id, data);
    setEditingCharacter(null);
    setShowForm(false);
    loadCharacters();
    if (selectedCharacter?.id === editingCharacter.id) {
      const updated = await api.getCharacter(editingCharacter.id);
      setSelectedCharacter(updated);
    }
  };

  const handleDeleteCharacter = async (id: string) => {
    if (!confirm("Delete this character?")) return;
    await api.deleteCharacter(id);
    if (selectedCharacter?.id === id) setSelectedCharacter(null);
    loadCharacters();
  };

  const handleCreateTemplate = async () => {
    if (!newTemplate.name || !newTemplate.template) return;
    await api.createTemplate(newTemplate);
    setNewTemplate({ name: "", template: "", category: "", max_tokens: 75 });
    setShowTemplateForm(false);
    loadTemplates();
  };

  const filteredCharacters = characters.filter(
    (c) =>
      c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.base_prompt.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.tags?.some((t) => t.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  const tabs: { key: TabType; label: string; icon: React.ReactNode; needsChar?: boolean }[] = [
    { key: "characters", label: "Characters", icon: <Users className="h-4 w-4" /> },
    { key: "compiler", label: "Compiler", icon: <Sparkles className="h-4 w-4" />, needsChar: true },
    { key: "versions", label: "Versions", icon: <GitBranch className="h-4 w-4" />, needsChar: true },
    { key: "seeds", label: "Seeds", icon: <Anchor className="h-4 w-4" />, needsChar: true },
    { key: "templates", label: "Templates", icon: <BookOpen className="h-4 w-4" /> },
  ];

  return (
    <div className="min-h-screen bg-zinc-50">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-white/80 backdrop-blur-sm">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-900">
              <Cpu className="h-4 w-4 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight">Master Prompt Engine</h1>
              <p className="text-xs text-zinc-500">Character Consistency Engine</p>
            </div>
          </div>

          {selectedCharacter && (
            <div className="flex items-center gap-2">
              <Badge variant="secondary" className="font-medium">
                <Users className="mr-1 h-3 w-3" />
                {selectedCharacter.name}
              </Badge>
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => setSelectedCharacter(null)}>
                <X className="h-3 w-3" />
              </Button>
            </div>
          )}

          <div className="flex items-center gap-2">
            <Badge variant="outline" className="text-xs">
              {characters.length} characters
            </Badge>
            <Settings className="h-4 w-4 text-zinc-400" />
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav className="border-b bg-white">
        <div className="mx-auto max-w-7xl px-4">
          <div className="flex gap-1">
            {tabs.map((tab) => {
              const disabled = tab.needsChar && !selectedCharacter;
              return (
                <button
                  key={tab.key}
                  onClick={() => !disabled && setActiveTab(tab.key)}
                  disabled={disabled}
                  className={`flex items-center gap-1.5 border-b-2 px-4 py-3 text-sm font-medium transition-colors ${
                    activeTab === tab.key
                      ? "border-zinc-900 text-zinc-900"
                      : disabled
                      ? "border-transparent text-zinc-300 cursor-not-allowed"
                      : "border-transparent text-zinc-500 hover:border-zinc-300 hover:text-zinc-700"
                  }`}
                >
                  {tab.icon}
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-6">
        {/* Characters Tab */}
        {activeTab === "characters" && (
          <div className="space-y-4">
            {showForm ? (
              <div>
                <h2 className="text-lg font-semibold mb-4">
                  {editingCharacter ? "Edit Character" : "Create Character"}
                </h2>
                <CharacterForm
                  character={editingCharacter}
                  onSubmit={editingCharacter ? handleUpdateCharacter : handleCreateCharacter}
                  onCancel={() => { setShowForm(false); setEditingCharacter(null); }}
                />
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="relative">
                      <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-zinc-400" />
                      <Input
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        placeholder="Search characters..."
                        className="pl-9 w-64"
                      />
                    </div>
                    <Badge variant="secondary">{filteredCharacters.length} results</Badge>
                  </div>
                  <Button onClick={() => { setEditingCharacter(null); setShowForm(true); }}>
                    <Plus className="mr-1 h-4 w-4" /> New Character
                  </Button>
                </div>

                {filteredCharacters.length === 0 ? (
                  <Card>
                    <CardContent className="flex flex-col items-center justify-center py-16">
                      <LayoutGrid className="h-12 w-12 text-zinc-300 mb-4" />
                      <h3 className="text-lg font-medium text-zinc-600">No characters yet</h3>
                      <p className="text-sm text-zinc-400 mt-1 mb-4">
                        Create your first character to start building consistent AI art prompts.
                      </p>
                      <Button onClick={() => { setEditingCharacter(null); setShowForm(true); }}>
                        <Plus className="mr-1 h-4 w-4" /> Create Character
                      </Button>
                    </CardContent>
                  </Card>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {filteredCharacters.map((character) => (
                      <CharacterCard
                        key={character.id}
                        character={character}
                        selected={selectedCharacter?.id === character.id}
                        onSelect={(c) => { setSelectedCharacter(c); setActiveTab("compiler"); }}
                        onEdit={(c) => { setEditingCharacter(c); setShowForm(true); }}
                        onDelete={handleDeleteCharacter}
                        onCompile={(c) => { setSelectedCharacter(c); setActiveTab("compiler"); }}
                      />
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* Compiler Tab */}
        {activeTab === "compiler" && selectedCharacter && (
          <div className="max-w-2xl mx-auto">
            <PromptCompilerView character={selectedCharacter} templates={templates} />
          </div>
        )}

        {/* Versions Tab */}
        {activeTab === "versions" && selectedCharacter && (
          <div className="max-w-2xl mx-auto">
            <VersionGraphView character={selectedCharacter} />
          </div>
        )}

        {/* Seeds Tab */}
        {activeTab === "seeds" && selectedCharacter && (
          <div className="max-w-2xl mx-auto">
            <SeedManagerView character={selectedCharacter} />
          </div>
        )}

        {/* Templates Tab */}
        {activeTab === "templates" && (
          <div className="max-w-2xl mx-auto space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Prompt Templates</h2>
              <Button onClick={() => setShowTemplateForm(!showTemplateForm)} variant="outline" size="sm">
                <Plus className="mr-1 h-3 w-3" /> New Template
              </Button>
            </div>

            {showTemplateForm && (
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">Create Template</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-xs font-medium">Name</label>
                      <Input
                        value={newTemplate.name}
                        onChange={(e) => setNewTemplate({ ...newTemplate, name: e.target.value })}
                        placeholder="Portrait template"
                        className="h-8"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-medium">Category</label>
                      <Input
                        value={newTemplate.category}
                        onChange={(e) => setNewTemplate({ ...newTemplate, category: e.target.value })}
                        placeholder="portrait"
                        className="h-8"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="text-xs font-medium">Template</label>
                    <textarea
                      value={newTemplate.template}
                      onChange={(e) => setNewTemplate({ ...newTemplate, template: e.target.value })}
                      placeholder={"{{base_prompt}}, {{character_traits}}, portrait, detailed face, studio lighting"}
                      className="flex min-h-24 w-full rounded-md border border-zinc-200 bg-transparent px-3 py-2 text-sm font-mono"
                    />
                  </div>
                  <div className="flex justify-end gap-2">
                    <Button variant="outline" size="sm" onClick={() => setShowTemplateForm(false)}>Cancel</Button>
                    <Button size="sm" onClick={handleCreateTemplate}>Create</Button>
                  </div>
                </CardContent>
              </Card>
            )}

            {templates.length === 0 ? (
              <Card>
                <CardContent className="py-12 text-center">
                  <BookOpen className="mx-auto h-10 w-10 text-zinc-300 mb-3" />
                  <p className="text-sm text-zinc-500">No templates yet. Templates allow you to reuse prompt structures.</p>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-2">
                {templates.map((t) => (
                  <Card key={t.id}>
                    <CardContent className="p-4">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <h3 className="font-medium text-sm">{t.name}</h3>
                            {t.category && <Badge variant="outline" className="text-xs">{t.category}</Badge>}
                            <Badge variant="secondary" className="text-xs">{t.max_tokens} tokens</Badge>
                          </div>
                          <pre className="mt-2 p-2 bg-zinc-50 rounded text-xs font-mono text-zinc-700 whitespace-pre-wrap">
                            {t.template}
                          </pre>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7 shrink-0"
                          onClick={async () => {
                            await api.deleteTemplate(t.id);
                            loadTemplates();
                          }}
                        >
                          <X className="h-3 w-3" />
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}

        {/* No character selected message for char-dependent tabs */}
        {(activeTab === "compiler" || activeTab === "versions" || activeTab === "seeds") && !selectedCharacter && (
          <Card>
            <CardContent className="flex flex-col items-center justify-center py-16">
              <Users className="h-12 w-12 text-zinc-300 mb-4" />
              <h3 className="text-lg font-medium text-zinc-600">Select a character</h3>
              <p className="text-sm text-zinc-400 mt-1">
                Go to the Characters tab and select a character to use this feature.
              </p>
              <Button variant="outline" className="mt-4" onClick={() => setActiveTab("characters")}>
                <Users className="mr-1 h-4 w-4" /> Go to Characters
              </Button>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}

export default App;
