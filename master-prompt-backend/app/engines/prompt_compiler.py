"""
Prompt Compiler & AST Engine

Converts character definitions and templates into optimized prompts
with proper token weight management. Supports:
- Token weight syntax: (keyword:weight)
- Template variables: {{variable}}
- Automatic token counting and splitting
- Weight-aware prompt compilation
"""

import re
from dataclasses import dataclass, field
from jinja2 import Environment, BaseLoader


@dataclass
class TokenNode:
    """AST node representing a weighted token or token group."""
    text: str
    weight: float = 1.0
    children: list["TokenNode"] = field(default_factory=list)
    is_group: bool = False

    def to_prompt(self) -> str:
        if self.is_group and self.children:
            inner = ", ".join(child.to_prompt() for child in self.children)
            if abs(self.weight - 1.0) > 0.01:
                return f"({inner}:{self.weight:.2f})"
            return inner
        if abs(self.weight - 1.0) > 0.01:
            return f"({self.text}:{self.weight:.2f})"
        return self.text

    @property
    def estimated_tokens(self) -> int:
        if self.is_group and self.children:
            return sum(c.estimated_tokens for c in self.children)
        return max(1, len(self.text.split()))


@dataclass
class PromptAST:
    """Abstract Syntax Tree for a compiled prompt."""
    positive_nodes: list[TokenNode] = field(default_factory=list)
    negative_nodes: list[TokenNode] = field(default_factory=list)
    variables: dict = field(default_factory=dict)
    max_tokens: int = 75

    @property
    def total_positive_tokens(self) -> int:
        return sum(n.estimated_tokens for n in self.positive_nodes)

    @property
    def total_negative_tokens(self) -> int:
        return sum(n.estimated_tokens for n in self.negative_nodes)

    def compile_positive(self) -> str:
        return ", ".join(n.to_prompt() for n in self.positive_nodes)

    def compile_negative(self) -> str:
        return ", ".join(n.to_prompt() for n in self.negative_nodes)

    def needs_splitting(self) -> bool:
        return self.total_positive_tokens > self.max_tokens

    def split_into_chunks(self) -> list[str]:
        """Split prompt into chunks respecting max token limit using BREAK syntax."""
        if not self.needs_splitting():
            return [self.compile_positive()]

        chunks: list[str] = []
        current_chunk: list[str] = []
        current_tokens = 0

        for node in self.positive_nodes:
            node_tokens = node.estimated_tokens
            if current_tokens + node_tokens > self.max_tokens and current_chunk:
                chunks.append(", ".join(current_chunk))
                current_chunk = []
                current_tokens = 0
            current_chunk.append(node.to_prompt())
            current_tokens += node_tokens

        if current_chunk:
            chunks.append(", ".join(current_chunk))

        return chunks


class PromptCompiler:
    """
    Compiles character definitions and templates into optimized prompts.
    Handles token weights, template variables, and token limit management.
    """

    WEIGHT_PATTERN = re.compile(r"\(([^()]+):(\d+\.?\d*)\)")
    VARIABLE_PATTERN = re.compile(r"\{\{(\w+)\}\}")

    def __init__(self, max_tokens: int = 75):
        self.max_tokens = max_tokens
        self.jinja_env = Environment(
            loader=BaseLoader(),
            variable_start_string="{{",
            variable_end_string="}}",
        )

    def parse_weighted_tokens(self, text: str) -> list[TokenNode]:
        """Parse a prompt string into weighted token nodes."""
        nodes: list[TokenNode] = []
        remaining = text.strip()

        while remaining:
            remaining = remaining.strip().lstrip(",").strip()
            if not remaining:
                break

            match = self.WEIGHT_PATTERN.match(remaining)
            if match:
                inner_text = match.group(1).strip()
                weight = float(match.group(2))
                nodes.append(TokenNode(text=inner_text, weight=weight))
                remaining = remaining[match.end():].strip()
                continue

            if remaining.startswith("("):
                depth = 0
                end_idx = 0
                for i, ch in enumerate(remaining):
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                        if depth == 0:
                            end_idx = i
                            break

                inner = remaining[1:end_idx]
                weight_match = re.search(r":(\d+\.?\d*)$", inner)
                if weight_match:
                    token_text = inner[:weight_match.start()].strip()
                    weight = float(weight_match.group(1))
                else:
                    token_text = inner.strip()
                    weight = 1.1  # default emphasis

                nodes.append(TokenNode(text=token_text, weight=weight))
                remaining = remaining[end_idx + 1:].strip()
                continue

            comma_idx = remaining.find(",")
            paren_idx = remaining.find("(")

            if comma_idx == -1 and paren_idx == -1:
                nodes.append(TokenNode(text=remaining.strip()))
                break
            elif comma_idx != -1 and (paren_idx == -1 or comma_idx < paren_idx):
                token_text = remaining[:comma_idx].strip()
                if token_text:
                    nodes.append(TokenNode(text=token_text))
                remaining = remaining[comma_idx + 1:].strip()
            elif paren_idx != -1:
                token_text = remaining[:paren_idx].strip().rstrip(",").strip()
                if token_text:
                    nodes.append(TokenNode(text=token_text))
                remaining = remaining[paren_idx:].strip()
            else:
                nodes.append(TokenNode(text=remaining.strip()))
                break

        return nodes

    def render_template(self, template: str, variables: dict) -> str:
        """Render a Jinja2 template with given variables."""
        try:
            tmpl = self.jinja_env.from_string(template)
            return tmpl.render(**variables)
        except Exception:
            result = template
            for key, value in variables.items():
                result = result.replace("{{" + key + "}}", str(value))
            return result

    def compile(
        self,
        base_prompt: str,
        traits: list[dict],
        negative_prompt: str = "",
        template: str | None = None,
        variables: dict | None = None,
        max_tokens: int | None = None,
    ) -> PromptAST:
        """
        Compile a full prompt from character definition, traits, and template.

        Args:
            base_prompt: The character's base prompt text
            traits: List of trait dicts with 'value', 'weight', 'trait_type'
            negative_prompt: Negative prompt text
            template: Optional Jinja2 template wrapping the prompt
            variables: Optional template variables
            max_tokens: Override default max tokens
        """
        effective_max = max_tokens or self.max_tokens
        variables = variables or {}

        static_traits = [t for t in traits if t.get("trait_type") == "static"]
        dynamic_traits = [t for t in traits if t.get("trait_type") == "dynamic"]

        for dt in dynamic_traits:
            var_name = dt.get("name", "")
            if var_name in variables:
                dt["value"] = variables[var_name]

        trait_nodes: list[TokenNode] = []
        for trait in static_traits + dynamic_traits:
            value = trait.get("value", "")
            weight = trait.get("weight", 1.0)
            if value:
                trait_nodes.append(TokenNode(text=value, weight=weight))

        full_prompt = base_prompt
        if template:
            trait_str = ", ".join(n.to_prompt() for n in trait_nodes)
            variables["character_traits"] = trait_str
            variables["base_prompt"] = base_prompt
            full_prompt = self.render_template(template, variables)

        base_nodes = self.parse_weighted_tokens(full_prompt)

        if not template:
            all_nodes = base_nodes + trait_nodes
        else:
            all_nodes = self.parse_weighted_tokens(full_prompt)

        negative_nodes = self.parse_weighted_tokens(negative_prompt) if negative_prompt else []

        ast = PromptAST(
            positive_nodes=all_nodes,
            negative_nodes=negative_nodes,
            variables=variables,
            max_tokens=effective_max,
        )

        return ast

    def compile_to_string(
        self,
        base_prompt: str,
        traits: list[dict],
        negative_prompt: str = "",
        template: str | None = None,
        variables: dict | None = None,
        max_tokens: int | None = None,
    ) -> dict:
        """Compile and return result as a dict with prompt strings."""
        ast = self.compile(base_prompt, traits, negative_prompt, template, variables, max_tokens)

        if ast.needs_splitting():
            chunks = ast.split_into_chunks()
            compiled_positive = " BREAK ".join(chunks)
        else:
            compiled_positive = ast.compile_positive()

        return {
            "positive": compiled_positive,
            "negative": ast.compile_negative(),
            "token_count": ast.total_positive_tokens,
            "needs_splitting": ast.needs_splitting(),
            "chunk_count": len(ast.split_into_chunks()) if ast.needs_splitting() else 1,
            "weight_map": {
                n.text: n.weight for n in ast.positive_nodes if abs(n.weight - 1.0) > 0.01
            },
        }
