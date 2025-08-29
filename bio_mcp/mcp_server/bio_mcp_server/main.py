#!/usr/bin/env python3
"""
Bio MCP Server - Entry point for the biological research MCP server
"""

import asyncio
import argparse
import sys
import os

# Add the mcp_server directory to the Python path  
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bio_mcp_server.server import BioMCPServer

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Bio MCP Server")
    parser.add_argument(
        "--transport", 
        choices=["stdio", "http"], 
        default="stdio",
        help="Transport type (default: stdio)"
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host to bind HTTP server to (default: 127.0.0.1)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=3001,
        help="Port to bind HTTP server to (default: 3001)"
    )
    
    args = parser.parse_args()
    
    # Create and run server
    if args.transport == "stdio":
        server = BioMCPServer()
        try:
            asyncio.run(server.run(args.transport))
        except KeyboardInterrupt:
            print("\nServer stopped.", file=sys.stderr)
        except Exception as e:
            print(f"Error running server: {e}", file=sys.stderr)
            sys.exit(1)
    elif args.transport == "http":
        from bio_mcp_server.http_server import BioMCPHTTPServer
        server = BioMCPHTTPServer(host=args.host, port=args.port)
        try:
            asyncio.run(server.start_server())
        except KeyboardInterrupt:
            print("\nHTTP Server stopped.", file=sys.stderr)
        except Exception as e:
            print(f"Error running HTTP server: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()