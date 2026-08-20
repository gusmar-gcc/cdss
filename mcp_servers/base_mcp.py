"""Base Model Context Protocol (MCP) Server Infrastructure.
Implements tool registration, JSON-RPC 2.0 message handling, and direct execution wrappers.
"""

from __future__ import annotations
import json
import logging
from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger("mcp_servers.base")


class MCPToolDefinition(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any]


class BaseMCPServer:
    """Base implementation of a standard MCP Microservice Server."""

    def __init__(self, server_name: str, port: int):
        self.server_name = server_name
        self.port = port
        self.tools: Dict[str, Callable[..., Any]] = {}
        self.tool_definitions: Dict[str, MCPToolDefinition] = {}

    def register_tool(self, name: str, description: str, parameters: Dict[str, Any], handler: Callable[..., Any]):
        self.tools[name] = handler
        self.tool_definitions[name] = MCPToolDefinition(
            name=name,
            description=description,
            parameters=parameters,
        )
        logger.info(f"[{self.server_name}] Registered MCP Tool: '{name}'")

    def list_tools(self) -> List[Dict[str, Any]]:
        return [tool.model_dump() for tool in self.tool_definitions.values()]

    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        if tool_name not in self.tools:
            raise KeyError(f"Tool '{tool_name}' not found on MCP Server '{self.server_name}'")
        handler = self.tools[tool_name]
        logger.info(f"[{self.server_name}] Executing tool '{tool_name}' with args: {arguments}")
        return handler(**arguments)

    def handle_json_rpc(self, request_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handles standard JSON-RPC 2.0 MCP requests."""
        req_id = request_payload.get("id", 1)
        method = request_payload.get("method")
        params = request_payload.get("params", {})

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self.list_tools()}}
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            try:
                result = self.execute_tool(tool_name, arguments)
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}}
            except Exception as e:
                logger.error(f"Error handling MCP tool call '{tool_name}': {e}", exc_info=True)
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(e)}}
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method '{method}' not found"}}
