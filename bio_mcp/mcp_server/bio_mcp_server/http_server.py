#!/usr/bin/env python3
"""
Bio MCP HTTP Server - HTTP transport for MCP protocol
"""

import asyncio
import json
import uuid
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

from bio_mcp_server.server import BioMCPServer


# Request/Response models for MCP over HTTP
class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    method: str
    params: Optional[Dict[str, Any]] = None


class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None


class MCPError(BaseModel):
    code: int
    message: str
    data: Optional[Any] = None


class BioMCPHTTPServer:
    """HTTP-based MCP server for biological research tools"""
    
    def __init__(self, host: str = "127.0.0.1", port: int = 3001):
        self.host = host
        self.port = port
        self.app = FastAPI(
            title="Bio MCP HTTP Server",
            description="HTTP transport for Bio MCP - AI-powered biological research platform",
            version="1.0.0"
        )
        self.bio_server = BioMCPServer()
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self._setup_routes()
        self._setup_cors()
    
    def _setup_cors(self):
        """Configure CORS middleware"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # In production, specify allowed origins
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def _setup_routes(self):
        """Setup HTTP routes for MCP protocol"""
        
        @self.app.get("/")
        async def root():
            """Root endpoint with server info"""
            return {
                "name": "Bio MCP HTTP Server",
                "version": "1.0.0",
                "protocol": "MCP over HTTP",
                "capabilities": [
                    "tools/list",
                    "tools/call",
                    "initialize",
                    "ping"
                ],
                "transport": "http"
            }
        
        @self.app.get("/health")
        async def health():
            """Health check endpoint"""
            return {"status": "healthy", "transport": "http"}
        
        @self.app.post("/mcp")
        async def handle_mcp_request(request: MCPRequest):
            """Main MCP protocol handler"""
            try:
                if request.method == "initialize":
                    return await self._handle_initialize(request)
                elif request.method == "tools/list":
                    return await self._handle_list_tools(request)
                elif request.method == "tools/call":
                    return await self._handle_call_tool(request)
                elif request.method == "ping":
                    return await self._handle_ping(request)
                else:
                    return MCPResponse(
                        id=request.id,
                        error=MCPError(
                            code=-32601,
                            message=f"Method not found: {request.method}"
                        ).model_dump()
                    )
            
            except Exception as e:
                return MCPResponse(
                    id=request.id,
                    error=MCPError(
                        code=-32603,
                        message="Internal error",
                        data=str(e)
                    ).model_dump()
                )
        
        @self.app.get("/tools")
        async def get_tools():
            """REST endpoint to list available tools"""
            try:
                # Get tools from bio server
                tools = []
                for tool in await self._get_available_tools():
                    tools.append({
                        "name": tool.name,
                        "description": tool.description,
                        "inputSchema": tool.inputSchema
                    })
                return {"tools": tools}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/tools/{tool_name}")
        async def call_tool_rest(tool_name: str, arguments: Dict[str, Any]):
            """REST endpoint to call a specific tool"""
            try:
                # Call tool using bio server
                result = await self._call_bio_tool(tool_name, arguments)
                return {"result": result}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
    
    async def _handle_initialize(self, request: MCPRequest) -> MCPResponse:
        """Handle MCP initialize request"""
        session_id = str(uuid.uuid4())
        
        # Store session info
        params = request.params or {}
        self.sessions[session_id] = {
            "protocol_version": params.get("protocolVersion", "2024-11-05"),
            "capabilities": params.get("capabilities", {}),
            "client_info": params.get("clientInfo", {}),
            "initialized": True
        }
        
        return MCPResponse(
            id=request.id,
            result={
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {
                        "listChanged": False
                    }
                },
                "serverInfo": {
                    "name": "bio-mcp-http-server",
                    "version": "1.0.0"
                },
                "sessionId": session_id
            }
        )
    
    async def _handle_ping(self, request: MCPRequest) -> MCPResponse:
        """Handle ping request"""
        return MCPResponse(
            id=request.id,
            result={"pong": True, "timestamp": asyncio.get_event_loop().time()}
        )
    
    async def _handle_list_tools(self, request: MCPRequest) -> MCPResponse:
        """Handle tools/list request"""
        try:
            tools = await self._get_available_tools()
            return MCPResponse(
                id=request.id,
                result={
                    "tools": [
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "inputSchema": tool.inputSchema
                        }
                        for tool in tools
                    ]
                }
            )
        except Exception as e:
            return MCPResponse(
                id=request.id,
                error=MCPError(
                    code=-32603,
                    message="Failed to list tools",
                    data=str(e)
                ).model_dump()
            )
    
    async def _handle_call_tool(self, request: MCPRequest) -> MCPResponse:
        """Handle tools/call request"""
        try:
            params = request.params or {}
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if not tool_name:
                return MCPResponse(
                    id=request.id,
                    error=MCPError(
                        code=-32602,
                        message="Missing required parameter: name"
                    ).model_dump()
                )
            
            # Call the tool
            result = await self._call_bio_tool(tool_name, arguments)
            
            return MCPResponse(
                id=request.id,
                result=result
            )
        
        except Exception as e:
            return MCPResponse(
                id=request.id,
                error=MCPError(
                    code=-32603,
                    message=f"Tool execution failed: {str(e)}",
                    data={"tool": tool_name, "arguments": arguments}
                ).model_dump()
            )
    
    async def _get_available_tools(self):
        """Get available tools from bio server"""
        # Get tools by calling the MCP server's request handler for tools/list
        if "tools/list" in self.bio_server.server.request_handlers:
            handler = self.bio_server.server.request_handlers["tools/list"]
            result = await handler()
            return result.tools if hasattr(result, 'tools') else []
        return []
    
    async def _call_bio_tool(self, tool_name: str, arguments: Dict[str, Any]):
        """Call a tool on the bio server"""
        # Get the call_tool handler from MCP server
        if "tools/call" in self.bio_server.server.request_handlers:
            handler = self.bio_server.server.request_handlers["tools/call"]
            result = await handler(tool_name, arguments)
        else:
            raise Exception(f"No handler found for tool: {tool_name}")
        
        # Convert TextContent objects to dict format for JSON serialization
        if hasattr(result, '__iter__') and not isinstance(result, (str, dict)):
            content = []
            for item in result:
                if hasattr(item, 'type') and hasattr(item, 'text'):
                    content.append({
                        "type": item.type,
                        "text": item.text
                    })
                else:
                    content.append(str(item))
            return {"content": content}
        
        return result
    
    async def start_server(self):
        """Start the HTTP server"""
        config = uvicorn.Config(
            app=self.app,
            host=self.host,
            port=self.port,
            log_level="info"
        )
        server = uvicorn.Server(config)
        
        print(f"🌐 Bio MCP HTTP Server starting on http://{self.host}:{self.port}")
        print(f"📋 MCP Endpoint: http://{self.host}:{self.port}/mcp")
        print(f"🔧 Tools Endpoint: http://{self.host}:{self.port}/tools")
        print(f"❤️ Health Check: http://{self.host}:{self.port}/health")
        
        await server.serve()


async def main():
    """Main entry point for HTTP server"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Bio MCP HTTP Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=3001, help="Port to bind to")
    
    args = parser.parse_args()
    
    server = BioMCPHTTPServer(host=args.host, port=args.port)
    await server.start_server()


if __name__ == "__main__":
    asyncio.run(main())