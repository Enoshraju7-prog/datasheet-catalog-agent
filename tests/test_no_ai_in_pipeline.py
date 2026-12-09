"""The brief: no LLM or AI model inside the pipeline. Prove it: src/catalog imports no AI or agent library."""
import ast
from pathlib import Path

FORBIDDEN = {"openai", "anthropic", "mcp", "agent", "transformers", "torch", "docling", "langchain", "llama_index",
             "google", "boto3", "litellm"}


def test_pipeline_imports_no_ai_library():
    for path in Path(__file__).parents[1].joinpath("src", "catalog").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module or ""] if isinstance(node, ast.ImportFrom) and node.level == 0 else []
            for name in names:
                assert name.split(".")[0] not in FORBIDDEN, f"{path.name} imports {name}"
