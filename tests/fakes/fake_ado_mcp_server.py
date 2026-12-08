"""A tiny stdio MCP server that mimics `wit_get_work_item`.

Used by the integration tests in place of `npx @azure-devops/mcp`, so the real
MCP client code path (subprocess, stdio transport, session) runs without Azure.
"""

import json
import time

from mcp.server.mcpserver import MCPServer

server = MCPServer("fake-azure-devops")

STEPS_XML = (
    "<steps><step><parameterizedString>&lt;P&gt;Open the page&lt;/P&gt;</parameterizedString>"
    "<parameterizedString>&lt;P&gt;Page is shown&lt;/P&gt;</parameterizedString></step></steps>"
)


@server.tool()
def wit_get_work_item(id: int, project: str, fields: list[str]) -> str:
    """Return a canned work item; id 404 fails, id 777 is slow."""
    if id == 404:
        raise ValueError(f"TF401232: Work item {id} does not exist")
    if id == 777:
        time.sleep(5)
    return json.dumps(
        {
            "id": id,
            "fields": {
                "System.Title": f"Fake test case {id} ({project})",
                "System.Description": "<p>Description</p>",
                "Microsoft.VSTS.TCM.Steps": STEPS_XML,
            },
        }
    )


if __name__ == "__main__":
    server.run("stdio")
