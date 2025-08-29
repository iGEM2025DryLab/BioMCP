#!/usr/bin/env python3
"""
Bio MCP HTTP Client - HTTP transport for MCP protocol communication
"""

import asyncio
import json
import base64
import uuid
from typing import Dict, List, Any, Optional
from pathlib import Path
import aiohttp
from aiohttp import ClientSession, ClientTimeout


class BioMCPHTTPClient:
    """Bio MCP Client using HTTP transport instead of stdio"""
    
    def __init__(self, server_url: str = "http://127.0.0.1:3001"):
        self.server_url = server_url.rstrip('/')
        self.mcp_endpoint = f"{self.server_url}/mcp"
        self.tools_endpoint = f"{self.server_url}/tools"
        self.health_endpoint = f"{self.server_url}/health"
        
        self.session_id: Optional[str] = None
        self.available_tools: List[Dict[str, Any]] = []
        self.connected = False
        self.http_session: Optional[ClientSession] = None
        self.request_id = 1
    
    def _get_next_id(self) -> str:
        """Get next request ID"""
        self.request_id += 1
        return str(self.request_id)
    
    async def connect(self) -> bool:
        """Connect to the Bio MCP HTTP Server"""
        try:
            # Create HTTP session
            timeout = ClientTimeout(total=30.0, connect=10.0)
            self.http_session = ClientSession(timeout=timeout)
            
            # Check if server is healthy
            print("   🔍 Checking server health...")
            async with self.http_session.get(self.health_endpoint) as response:
                if response.status != 200:
                    raise Exception(f"Health check failed: {response.status}")
                health_data = await response.json()
                print(f"   ✅ Server is healthy: {health_data.get('status')}")
            
            # Initialize MCP session
            print("   📋 Initializing MCP session...")
            init_result = await self._initialize()
            if not init_result:
                raise Exception("MCP initialization failed")
            
            # Get available tools
            print("   🔍 Loading available tools...")
            tools_result = await self._load_tools()
            if tools_result:
                print(f"   📋 Found {len(self.available_tools)} tools")
            
            self.connected = True
            return True
            
        except Exception as e:
            print(f"   ❌ Connection failed: {e}")
            await self.disconnect()
            return False
    
    async def _initialize(self) -> bool:
        """Initialize MCP session with HTTP server"""
        try:
            request_data = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "bio-mcp-http-client",
                        "version": "1.0.0"
                    }
                }
            }
            
            async with self.http_session.post(
                self.mcp_endpoint,
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status != 200:
                    raise Exception(f"Initialize request failed: {response.status}")
                
                result = await response.json()
                
                if "error" in result:
                    raise Exception(f"Initialize error: {result['error']}")
                
                if "result" in result:
                    self.session_id = result["result"].get("sessionId")
                    print(f"   ✅ MCP session initialized (ID: {self.session_id})")
                    return True
                
                return False
                
        except Exception as e:
            print(f"   ❌ Initialize failed: {e}")
            return False
    
    async def _load_tools(self) -> bool:
        """Load available tools from server"""
        try:
            # Use MCP protocol
            request_data = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "tools/list",
                "params": {}
            }
            
            async with self.http_session.post(
                self.mcp_endpoint,
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status != 200:
                    raise Exception(f"Tools list request failed: {response.status}")
                
                result = await response.json()
                
                if "error" in result:
                    raise Exception(f"Tools list error: {result['error']}")
                
                if "result" in result and "tools" in result["result"]:
                    self.available_tools = result["result"]["tools"]
                    return True
                
                return False
                
        except Exception as e:
            print(f"   ❌ Load tools failed: {e}")
            # Try REST endpoint as fallback
            try:
                async with self.http_session.get(self.tools_endpoint) as response:
                    if response.status == 200:
                        result = await response.json()
                        self.available_tools = result.get("tools", [])
                        return True
            except:
                pass
            return False
    
    async def disconnect(self):
        """Disconnect from the HTTP server"""
        self.connected = False
        self.session_id = None
        
        if self.http_session:
            await self.http_session.close()
            self.http_session = None
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of available tools"""
        return [
            {
                "name": tool.get("name"),
                "description": tool.get("description"),
                "parameters": tool.get("inputSchema", {})
            }
            for tool in self.available_tools
        ]
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the Bio MCP HTTP Server"""
        if not self.connected or not self.http_session:
            raise RuntimeError("Not connected to Bio MCP HTTP Server")
        
        try:
            # Use MCP protocol
            request_data = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            async with self.http_session.post(
                self.mcp_endpoint,
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status != 200:
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {await response.text()}",
                        "tool": tool_name,
                        "arguments": arguments
                    }
                
                result = await response.json()
                
                if "error" in result:
                    return {
                        "success": False,
                        "error": result["error"].get("message", str(result["error"])),
                        "tool": tool_name,
                        "arguments": arguments
                    }
                
                if "result" in result:
                    mcp_result = result["result"]
                    
                    # Extract text content from MCP response format
                    content_text = ""
                    if "content" in mcp_result:
                        for content_item in mcp_result["content"]:
                            if content_item.get("type") == "text":
                                content_text += content_item.get("text", "")
                    
                    return {
                        "success": True,
                        "result": content_text or str(mcp_result),
                        "tool": tool_name,
                        "arguments": arguments,
                        "raw_result": mcp_result
                    }
                
                return {
                    "success": False,
                    "error": "Unexpected response format",
                    "tool": tool_name,
                    "arguments": arguments,
                    "raw_response": result
                }
        
        except Exception as e:
            # Try REST endpoint as fallback
            try:
                async with self.http_session.post(
                    f"{self.tools_endpoint}/{tool_name}",
                    json=arguments,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            "success": True,
                            "result": result.get("result", ""),
                            "tool": tool_name,
                            "arguments": arguments,
                            "raw_result": result
                        }
            except:
                pass
            
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name,
                "arguments": arguments
            }
    
    async def ping(self) -> Dict[str, Any]:
        """Ping the server to check connectivity"""
        if not self.connected or not self.http_session:
            return {"success": False, "error": "Not connected"}
        
        try:
            request_data = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "ping",
                "params": {}
            }
            
            async with self.http_session.post(
                self.mcp_endpoint,
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    if "result" in result:
                        return {"success": True, "result": result["result"]}
                
                return {"success": False, "error": f"HTTP {response.status}"}
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # Convenience methods for common operations
    
    async def upload_file(self, file_path: str, filename: Optional[str] = None) -> Dict[str, Any]:
        """Upload a file to the bio file system"""
        file_path = Path(file_path)
        if not file_path.exists():
            return {"success": False, "error": f"File not found: {file_path}"}
        
        # Read and encode file
        with open(file_path, 'rb') as f:
            content = base64.b64encode(f.read()).decode()
        
        filename = filename or file_path.name
        
        return await self.call_tool("upload_file", {
            "filename": filename,
            "content": content
        })
    
    async def list_files(self, bio_type: Optional[str] = None) -> Dict[str, Any]:
        """List files in the bio file system"""
        args = {}
        if bio_type:
            args["bio_type"] = bio_type
        
        return await self.call_tool("list_files", args)
    
    async def get_file_info(self, file_id: str) -> Dict[str, Any]:
        """Get information about a specific file"""
        return await self.call_tool("get_file_info", {"file_id": file_id})
    
    async def read_file_content(self, file_id: str, start_line: int = 0, max_lines: int = 1000) -> Dict[str, Any]:
        """Read file content with line range"""
        return await self.call_tool("read_file_content", {
            "file_id": file_id,
            "start_line": start_line,
            "max_lines": max_lines
        })
    
    async def calculate_pka(self, file_id: str, ph: float = 7.0, chains: Optional[List[str]] = None, residue_range: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
        """Calculate pKa values using PROPKA"""
        args = {
            "file_id": file_id,
            "ph": ph
        }
        if chains:
            args["chains"] = chains
        if residue_range:
            args["residue_range"] = residue_range
        
        return await self.call_tool("calculate_pka", args)
    
    async def visualize_structure(self, file_id: str, style: str = "cartoon", chains: Optional[List[str]] = None, residues: Optional[List[str]] = None, width: int = 800, height: int = 600) -> Dict[str, Any]:
        """Create structure visualization using PyMOL"""
        args = {
            "file_id": file_id,
            "style": style,
            "width": width,
            "height": height
        }
        if chains:
            args["chains"] = chains
        if residues:
            args["residues"] = residues
        
        return await self.call_tool("visualize_structure", args)
    
    async def health_check(self) -> bool:
        """Check if connection to server is healthy"""
        try:
            if not self.connected or not self.http_session:
                return False
            
            # Check health endpoint
            async with self.http_session.get(self.health_endpoint) as response:
                return response.status == 200
        except Exception:
            return False