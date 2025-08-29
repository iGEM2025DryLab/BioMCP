#!/usr/bin/env python3
"""
Bio MCP HTTP Host - Host application with HTTP transport support
"""

import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from bio_mcp_host.llm_manager import LLMManager
from bio_mcp_host.llm_clients.base import Message, LLMResponse
from bio_mcp_host.mcp_client.http_client import BioMCPHTTPClient


@dataclass
class ChatSession:
    """Represents a chat session"""
    session_id: str
    messages: List[Message]
    created_at: datetime
    llm_client: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class BioMCPHTTPHost:
    """Main host that coordinates LLMs and HTTP MCP server communication"""
    
    def __init__(self, server_url: str = "http://127.0.0.1:3001"):
        self.bio_mcp_client = BioMCPHTTPClient(server_url)
        self.llm_manager = LLMManager(self.bio_mcp_client)
        self.chat_sessions: Dict[str, ChatSession] = {}
        self.connected = False
        self.server_url = server_url
    
    async def start(self):
        """Start the host and connect to Bio MCP HTTP Server"""
        print("🚀 Starting Bio MCP HTTP Host...")
        print(f"🌐 Server URL: {self.server_url}")
        
        # Connect to Bio MCP HTTP Server
        print("📡 Connecting to Bio MCP HTTP Server...")
        success = await self.bio_mcp_client.connect()
        if not success:
            raise RuntimeError("Failed to connect to Bio MCP HTTP Server")
        
        self.connected = True
        print("✅ Connected to Bio MCP HTTP Server")
        
        # Test server connectivity with ping
        ping_result = await self.bio_mcp_client.ping()
        if ping_result.get("success"):
            print(f"🏓 Ping successful: {ping_result.get('result', {})}")
        
        # Test LLM connections
        print("🧠 Testing LLM connections...")
        connection_results = await self.llm_manager.test_all_connections()
        
        for client_name, status in connection_results.items():
            status_text = "✅" if status else "❌"
            print(f"  {status_text} {client_name}")
        
        if not any(connection_results.values()):
            print("⚠️  Warning: No LLM clients are available (check your API keys)")
        
        print("🎉 Bio MCP HTTP Host started successfully!")
        print(f"🔧 Available tools: {len(self.bio_mcp_client.get_available_tools())}")
        print(f"🤖 Available LLM clients: {', '.join(self.llm_manager.list_clients())}")
        print("📝 Ready for interactive commands!")
    
    async def stop(self):
        """Stop the host and disconnect from services"""
        print("Stopping Bio MCP HTTP Host...")
        await self.bio_mcp_client.disconnect()
        self.connected = False
        print("Bio MCP HTTP Host stopped.")
    
    def create_chat_session(self, session_id: str, llm_client: Optional[str] = None) -> ChatSession:
        """Create a new chat session"""
        session = ChatSession(
            session_id=session_id,
            messages=[],
            created_at=datetime.now(),
            llm_client=llm_client,
            metadata={}
        )
        self.chat_sessions[session_id] = session
        return session
    
    def get_chat_session(self, session_id: str) -> Optional[ChatSession]:
        """Get an existing chat session"""
        return self.chat_sessions.get(session_id)
    
    def delete_chat_session(self, session_id: str):
        """Delete a chat session"""
        if session_id in self.chat_sessions:
            del self.chat_sessions[session_id]
    
    async def chat(self, 
                  session_id: str, 
                  user_message: str,
                  llm_client: Optional[str] = None,
                  system_message: Optional[str] = None,
                  stream: bool = False) -> LLMResponse:
        """Chat with LLM, with access to bio tools via HTTP"""
        
        if not self.connected:
            raise RuntimeError("Host not connected to Bio MCP HTTP Server")
        
        # Get or create session
        session = self.get_chat_session(session_id)
        if not session:
            session = self.create_chat_session(session_id, llm_client)
        
        # Use the session's preferred LLM client or default
        if session.llm_client and not llm_client:
            llm_client = session.llm_client
        
        # Use LLM manager to handle the chat
        return await self.llm_manager.chat(
            session_id=session_id,
            messages=session.messages,
            user_message=user_message,
            system_message=system_message,
            llm_client=llm_client,
            stream=stream
        )
    
    async def chat_stream(self, 
                         session_id: str, 
                         user_message: str,
                         llm_client: Optional[str] = None,
                         system_message: Optional[str] = None):
        """Stream chat with LLM"""
        async for chunk in await self.chat(
            session_id=session_id,
            user_message=user_message,
            llm_client=llm_client,
            system_message=system_message,
            stream=True
        ):
            yield chunk
    
    # Direct access methods for tools
    
    async def upload_file(self, file_path: str, filename: Optional[str] = None):
        """Upload a file via HTTP"""
        return await self.bio_mcp_client.upload_file(file_path, filename)
    
    async def list_files(self, bio_type: Optional[str] = None):
        """List uploaded files via HTTP"""
        return await self.bio_mcp_client.list_files(bio_type)
    
    async def get_file_info(self, file_id: str):
        """Get file information via HTTP"""
        return await self.bio_mcp_client.get_file_info(file_id)
    
    async def calculate_pka(self, file_id: str, ph: float = 7.0, chains: Optional[List[str]] = None):
        """Calculate pKa values via HTTP"""
        return await self.bio_mcp_client.calculate_pka(file_id, ph, chains)
    
    async def visualize_structure(self, file_id: str, style: str = "cartoon"):
        """Create structure visualization via HTTP"""
        return await self.bio_mcp_client.visualize_structure(file_id, style)
    
    # Status and health methods
    
    def get_status(self) -> Dict[str, Any]:
        """Get host status"""
        return {
            "connected": self.connected,
            "server_url": self.server_url,
            "transport": "http",
            "available_tools": len(self.bio_mcp_client.get_available_tools()),
            "available_llms": self.llm_manager.list_clients(),
            "active_sessions": len(self.chat_sessions)
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        try:
            # Check MCP server health
            mcp_health = await self.bio_mcp_client.health_check()
            
            # Check LLM connections
            llm_health = await self.llm_manager.test_all_connections()
            
            return {
                "status": "healthy" if (self.connected and mcp_health) else "unhealthy",
                "connected": self.connected,
                "mcp_server": "healthy" if mcp_health else "unhealthy", 
                "llm_clients": llm_health,
                "transport": "http",
                "server_url": self.server_url
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "connected": self.connected,
                "transport": "http"
            }