"""MCP server: exposes the catalog tools to an AI client (Claude Desktop in the demo). Read-only.

Run:  uv run catalog-mcp      (stdio; the client starts it)
"""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from agent import tools
from agent.prompt import INSTRUCTIONS



server = MCPServer("nvidia-marketplace-catalog", instructions=INSTRUCTIONS)
for fn in (tools.list_fields, tools.find_products, tools.get_product, tools.compare_products, tools.get_source,
           tools.search_text, tools.review_findings):
    server.tool()(fn)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
