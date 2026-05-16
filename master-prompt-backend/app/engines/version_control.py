"""
Version Control Engine for AI Art

Applies Git concepts to AI image generation:
- Each generation is a "commit" with full metadata
- Characters have "branches" for different variations
- Supports rollback, diff, and merge operations
"""

import uuid
from datetime import datetime, timezone
from dataclasses import dataclass, field


@dataclass
class GenerationCommit:
    """Represents a single generation as a version control commit."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    parent_id: str | None = None
    branch_id: str = ""
    character_id: str = ""
    prompt: str = ""
    negative_prompt: str = ""
    seed: int = 0
    model_hash: str = ""
    sampler: str = ""
    steps: int = 20
    cfg_scale: float = 7.0
    width: int = 512
    height: int = 512
    image_path: str = ""
    weight_snapshot: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    message: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class PromptDiff:
    """Difference between two prompt versions."""
    added_tokens: list[str]
    removed_tokens: list[str]
    weight_changes: list[dict]
    seed_changed: bool
    model_changed: bool
    summary: str


class VersionControlEngine:
    """
    Manages version history for AI art generations.
    Provides Git-like operations: commit, branch, diff, merge, rollback.
    """

    def create_commit(
        self,
        character_id: str,
        branch_id: str,
        parent_id: str | None,
        prompt: str,
        negative_prompt: str,
        seed: int,
        model_hash: str = "",
        sampler: str = "Euler a",
        steps: int = 20,
        cfg_scale: float = 7.0,
        width: int = 512,
        height: int = 512,
        image_path: str = "",
        weight_snapshot: dict | None = None,
        metadata: dict | None = None,
        message: str = "",
    ) -> GenerationCommit:
        """Create a new generation commit."""
        return GenerationCommit(
            parent_id=parent_id,
            branch_id=branch_id,
            character_id=character_id,
            prompt=prompt,
            negative_prompt=negative_prompt,
            seed=seed,
            model_hash=model_hash,
            sampler=sampler,
            steps=steps,
            cfg_scale=cfg_scale,
            width=width,
            height=height,
            image_path=image_path,
            weight_snapshot=weight_snapshot or {},
            metadata=metadata or {},
            message=message,
        )

    def diff_commits(
        self,
        commit_a: GenerationCommit,
        commit_b: GenerationCommit,
    ) -> PromptDiff:
        """Calculate the diff between two generation commits."""
        tokens_a = set(t.strip() for t in commit_a.prompt.split(",") if t.strip())
        tokens_b = set(t.strip() for t in commit_b.prompt.split(",") if t.strip())

        added = list(tokens_b - tokens_a)
        removed = list(tokens_a - tokens_b)

        weight_changes: list[dict] = []
        for key in set(commit_a.weight_snapshot.keys()) | set(commit_b.weight_snapshot.keys()):
            w_a = commit_a.weight_snapshot.get(key, 1.0)
            w_b = commit_b.weight_snapshot.get(key, 1.0)
            if abs(w_a - w_b) > 0.01:
                weight_changes.append({
                    "token": key,
                    "from_weight": w_a,
                    "to_weight": w_b,
                    "delta": round(w_b - w_a, 2),
                })

        seed_changed = commit_a.seed != commit_b.seed
        model_changed = commit_a.model_hash != commit_b.model_hash

        parts: list[str] = []
        if added:
            parts.append(f"+{len(added)} tokens")
        if removed:
            parts.append(f"-{len(removed)} tokens")
        if weight_changes:
            parts.append(f"~{len(weight_changes)} weight changes")
        if seed_changed:
            parts.append("seed changed")
        if model_changed:
            parts.append("model changed")

        summary = ", ".join(parts) if parts else "no changes"

        return PromptDiff(
            added_tokens=added,
            removed_tokens=removed,
            weight_changes=weight_changes,
            seed_changed=seed_changed,
            model_changed=model_changed,
            summary=summary,
        )

    def merge_prompts(
        self,
        prompt_a: str,
        prompt_b: str,
        weights_a: dict,
        weights_b: dict,
        merge_ratio: float = 0.5,
    ) -> dict:
        """
        Merge two prompt versions together.
        merge_ratio: 0.0 = fully A, 1.0 = fully B
        """
        tokens_a = [t.strip() for t in prompt_a.split(",") if t.strip()]
        tokens_b = [t.strip() for t in prompt_b.split(",") if t.strip()]

        set_a = set(tokens_a)
        set_b = set(tokens_b)

        common = list(set_a & set_b)
        only_a = list(set_a - set_b)
        only_b = list(set_b - set_a)

        merged_tokens = list(common)
        merged_tokens.extend(only_a)
        merged_tokens.extend(only_b)

        merged_weights: dict = {}
        all_weight_keys = set(weights_a.keys()) | set(weights_b.keys())
        for key in all_weight_keys:
            w_a = weights_a.get(key, 1.0)
            w_b = weights_b.get(key, 1.0)
            merged_weights[key] = round(w_a * (1 - merge_ratio) + w_b * merge_ratio, 2)

        return {
            "merged_prompt": ", ".join(merged_tokens),
            "merged_weights": merged_weights,
            "merge_ratio": merge_ratio,
            "common_tokens": common,
            "unique_a": only_a,
            "unique_b": only_b,
            "stats": {
                "total_tokens": len(merged_tokens),
                "from_a": len(only_a),
                "from_b": len(only_b),
                "shared": len(common),
            },
        }

    def build_history_graph(self, records: list[dict]) -> dict:
        """
        Build a visual graph structure from generation records.
        Returns nodes and edges suitable for frontend visualization.
        """
        nodes: list[dict] = []
        edges: list[dict] = []
        branch_positions: dict[str, int] = {}

        for record in records:
            branch_id = record.get("branch_id", "")
            if branch_id not in branch_positions:
                branch_positions[branch_id] = len(branch_positions)

            nodes.append({
                "id": record.get("id", ""),
                "label": record.get("commit_message", "")[:50] or f"Gen #{len(nodes) + 1}",
                "branch_id": branch_id,
                "x": branch_positions[branch_id],
                "seed": record.get("seed", 0),
                "image_path": record.get("image_path", ""),
                "timestamp": record.get("created_at", ""),
            })

            parent_id = record.get("parent_record_id")
            if parent_id:
                edges.append({
                    "source": parent_id,
                    "target": record.get("id", ""),
                    "type": "parent",
                })

        return {
            "nodes": nodes,
            "edges": edges,
            "branch_count": len(branch_positions),
            "total_commits": len(nodes),
        }
