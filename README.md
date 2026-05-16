# Master Prompt Engine

**Character Consistency Engine for AI Art Generation**

A comprehensive orchestration system that bridges character management, prompt compilation with token weight optimization, and AI image generation APIs — designed to maintain character consistency across generations.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/React-18-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6)
![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688)
![License](https://img.shields.io/badge/License-MIT-green)

## Features

### Prompt Compiler & AST Engine
- Converts character definitions into optimized prompts with token weight syntax `(keyword:weight)`
- Template variable support with Jinja2-style rendering
- Automatic token counting with chunk splitting for model limits (default: 75 tokens)
- Weight map generation for visualization

### Dynamic Weight Balancing
- Automatically boosts facial/identity feature weights when high-attention scene elements are added
- Prevents character identity loss when adding complex scene descriptions
- Configurable attention load thresholds and boost factors

### Seed Anchoring System
- Anchors "golden seeds" that produce the best character results
- Generates controlled variational series with configurable strength ranges
- Seed blending with adjustable ratios for interpolation between two seeds
- Maintains temporal consistency across generation sessions

### Version Control for AI Art (Git-like)
- **Branches**: Create parallel exploration paths for character variations
- **Commits**: Every generation is a tracked record with full metadata
- **Diff**: Compare two generations — added/removed tokens, weight changes, seed/model differences
- **Merge**: Mathematically blend prompts from two generation records
- **Rollback**: Return to any previous state in the generation history

### API Orchestration Layer
- Unified interface for **Automatic1111** (REST API) and **ComfyUI** (WebSocket API)
- ControlNet integration for pose/edge extraction
- IP-Adapter support for reference image guidance
- Connection testing and status monitoring

## Architecture

```
master-prompt-engine/
├── master-prompt-backend/     # Python FastAPI Backend
│   ├── app/
│   │   ├── main.py            # FastAPI app with SPA serving
│   │   ├── database.py        # Async SQLite with SQLAlchemy
│   │   ├── models/            # SQLAlchemy ORM models
│   │   │   ├── character.py   # Character & CharacterTrait
│   │   │   ├── prompt.py      # PromptTemplate & GeneratedPrompt
│   │   │   └── generation.py  # Branch & GenerationRecord
│   │   ├── engines/           # Core algorithms
│   │   │   ├── prompt_compiler.py    # Token weight compilation
│   │   │   ├── weight_balancer.py    # Dynamic weight balancing
│   │   │   ├── seed_engine.py        # Seed anchoring & variations
│   │   │   ├── version_control.py    # Git-like diff/merge
│   │   │   └── api_orchestrator.py   # A1111/ComfyUI integration
│   │   └── routes/            # API endpoints
│   │       ├── characters.py  # Character CRUD + traits
│   │       ├── prompts.py     # Templates, compilation, balancing
│   │       ├── generations.py # Branches, records, diff, merge, seeds
│   │       ├── orchestrator.py # AI backend connection & generation
│   │       └── sessions.py    # Session management
│   └── pyproject.toml
│
└── master-prompt-frontend/    # React + TypeScript Frontend
    ├── src/
    │   ├── App.tsx             # Main app with tab navigation
    │   ├── lib/api.ts          # Type-safe API client
    │   └── components/
    │       ├── ui/             # Reusable UI components
    │       ├── CharacterCard.tsx
    │       ├── CharacterForm.tsx
    │       ├── PromptCompiler.tsx
    │       ├── VersionGraph.tsx
    │       └── SeedManager.tsx
    └── package.json
```

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+
- Poetry (Python package manager)

### Backend Setup
```bash
cd master-prompt-backend
poetry install
DATA_DIR=./data poetry run fastapi dev app/main.py --port 8000
```

### Frontend Setup
```bash
cd master-prompt-frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` and connects to the backend at `http://localhost:8000`.

### Unified Mode (Single Server)
Build the frontend and serve it from the backend:
```bash
cd master-prompt-frontend
npm run build
cp -r dist ../master-prompt-backend/static
cd ../master-prompt-backend
DATA_DIR=./data poetry run fastapi dev app/main.py --port 8000
```

Access everything at `http://localhost:8000`.

## API Endpoints

### Characters
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/characters` | List all characters |
| POST | `/api/characters` | Create character with traits |
| GET | `/api/characters/{id}` | Get character details |
| PUT | `/api/characters/{id}` | Update character |
| DELETE | `/api/characters/{id}` | Delete character |
| POST | `/api/characters/{id}/traits` | Add trait |
| PUT | `/api/characters/{id}/traits/{tid}` | Update trait |
| DELETE | `/api/characters/{id}/traits/{tid}` | Delete trait |

### Prompts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/prompts/templates` | List templates |
| POST | `/api/prompts/templates` | Create template |
| POST | `/api/prompts/compile` | Compile prompt with weights |
| POST | `/api/prompts/balance` | Get weight balance report |
| GET | `/api/prompts/history` | Generated prompt history |

### Generations (Version Control)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/generations/branches` | List branches |
| POST | `/api/generations/branches` | Create branch |
| GET | `/api/generations/records` | List generation records |
| POST | `/api/generations/records` | Create record (commit) |
| POST | `/api/generations/diff` | Diff two records |
| POST | `/api/generations/merge` | Merge two records |
| GET | `/api/generations/graph/{id}` | Get history graph |

### Seeds
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generations/seed/anchor` | Anchor golden seed |
| POST | `/api/generations/seed/variations` | Generate seed variations |
| POST | `/api/generations/seed/blend` | Blend two seeds |

### Orchestrator
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/orchestrator/test-connection` | Test A1111/ComfyUI connection |
| POST | `/api/orchestrator/generate` | Generate image |
| POST | `/api/orchestrator/build-workflow` | Build ComfyUI workflow |

## Tech Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy (async), SQLite, Jinja2
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS
- **Database**: SQLite with async support (aiosqlite)
- **AI Backends**: Automatic1111 REST API, ComfyUI WebSocket API

## Roadmap

- [ ] ChromaDB integration for semantic search across prompts
- [ ] Tauri desktop app wrapper
- [ ] Visual node graph for generation history
- [ ] LoRA/model management
- [ ] Batch generation with parameter sweeps
- [ ] Export/import character profiles

## License

MIT
