# Bio MCP HTTP Mode Implementation Plan

## 🎯 Goal
Convert Bio MCP from stdio-based MCP communication to HTTP-based communication for better flexibility and integration capabilities.

## 📋 Implementation Status

### ✅ Completed Tasks
1. **Branch Creation**: Created `http-mode` branch for development
2. **Architecture Analysis**: Analyzed current stdio-based MCP implementation
3. **HTTP Server**: Implemented `BioMCPHTTPServer` with FastAPI/Uvicorn
4. **HTTP Client**: Created `BioMCPHTTPClient` with aiohttp
5. **Host Integration**: Updated host to support both stdio and HTTP transports
6. **Configuration**: Modified launchers to support HTTP mode

### 🚧 Current Status
- **Environment Setup**: ✅ Virtual environment `biomcp_env` created with required packages
- **Basic Implementation**: ✅ All components implemented
- **Testing**: 🔄 In progress - need to resolve port conflicts and test functionality

## 📁 Files Created/Modified

### New Files
- `mcp_server/bio_mcp_server/http_server.py` - HTTP MCP server implementation
- `mcp_host/bio_mcp_host/mcp_client/http_client.py` - HTTP MCP client
- `mcp_host/bio_mcp_host/http_host.py` - HTTP-enabled host
- `run_server_http.py` - HTTP server launcher
- `run_host_http.py` - HTTP host launcher

### Modified Files
- `mcp_server/bio_mcp_server/main.py` - Added HTTP transport support
- `mcp_host/bio_mcp_host/main.py` - Added HTTP transport options
- `bio_mcp.py` - Updated main launcher for HTTP mode
- `requirements.txt` - Added HTTP dependencies

## 🔧 Architecture

### HTTP Mode Components
```
Bio MCP HTTP Architecture:
┌─────────────────┐    HTTP     ┌─────────────────┐
│   HTTP Host     │ ◄──────────► │   HTTP Server   │
│                 │   Requests   │                 │
│ - HTTP Client   │              │ - FastAPI App   │
│ - LLM Manager   │              │ - Bio Tools     │
│ - Chat Sessions │              │ - File System   │
└─────────────────┘              └─────────────────┘
```

### Endpoints
- **Health**: `GET /health` - Server health check
- **MCP Protocol**: `POST /mcp` - JSON-RPC MCP requests
- **Tools REST**: `GET /tools` - List available tools
- **Tool Execution**: `POST /tools/{tool_name}` - Execute specific tool

## 🚀 Detailed Usage Instructions

### Step 1: Activate Virtual Environment
```bash
cd /Applications/code/python_code/BioMCP/bio_mcp
source biomcp_env/bin/activate

# Verify activation (should show path to biomcp_env)
which python

# Verify installation
python -c "import mcp, fastapi, uvicorn, aiohttp; print('All packages installed')"
```

### Step 2: Start HTTP Server
```bash
# Method 1: Using main launcher (recommended)
python bio_mcp.py server --transport http --host 127.0.0.1 --port 3001

# Method 2: Direct server launch
python run_server.py --transport http --host 127.0.0.1 --port 3001
```

**Expected Output:**
```
🌐 Bio MCP HTTP Server starting on http://127.0.0.1:3001
📋 MCP Endpoint: http://127.0.0.1:3001/mcp
🔧 Tools Endpoint: http://127.0.0.1:3001/tools
❤️ Health Check: http://127.0.0.1:3001/health
INFO:     Uvicorn running on http://127.0.0.1:3001 (Press CTRL+C to quit)
```

### Step 3: Test Server (Open New Terminal)

#### Test 1: Health Check
```bash
curl --noproxy "*" http://127.0.0.1:3001/health
```
**Expected Response:**
```json
{"status":"healthy","transport":"http"}
```

#### Test 2: Server Info
```bash
curl --noproxy "*" http://127.0.0.1:3001/
```
**Expected Response:**
```json
{
  "name": "Bio MCP HTTP Server",
  "version": "1.0.0",
  "protocol": "MCP over HTTP",
  "capabilities": ["tools/list", "tools/call", "initialize", "ping"],
  "transport": "http"
}
```

#### Test 3: Initialize MCP Session
```bash
curl --noproxy "*" -X POST http://127.0.0.1:3001/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "1",
    "method": "initialize",
    "params": {
      "protocolVersion": "2024-11-05",
      "capabilities": {},
      "clientInfo": {"name": "test-client", "version": "1.0.0"}
    }
  }'
```

#### Test 4: List Available Tools
```bash
curl --noproxy "*" -X POST http://127.0.0.1:3001/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "2",
    "method": "tools/list",
    "params": {}
  }'
```

#### Test 5: Ping Server
```bash
curl --noproxy "*" -X POST http://127.0.0.1:3001/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "3",
    "method": "ping",
    "params": {}
  }'
```

### Step 4: Test HTTP Client (New Terminal)

#### Activate Environment
```bash
cd /Applications/code/python_code/BioMCP/bio_mcp
source biomcp_env/bin/activate
```

#### Start Interactive Host
```bash
python bio_mcp.py interactive --transport http --server-url http://127.0.0.1:3001
```

**Expected Output:**
```
🚀 Starting Bio MCP HTTP Host...
🌐 Server URL: http://127.0.0.1:3001
📡 Connecting to Bio MCP HTTP Server...
✅ Connected to Bio MCP HTTP Server
🏓 Ping successful: {...}
🎉 Bio MCP HTTP Host started successfully!
🔧 Available tools: [number]
📝 Ready for interactive commands!

=== Bio MCP Host Interactive Mode ===
Commands:
  chat <message>     - Chat with the default LLM
  status            - Show host status
  tools             - List available tools
  health            - Health check
  quit              - Exit

bio-mcp>
```

#### Test Commands in Interactive Mode
```bash
# Test 1: Check status
bio-mcp> status

# Test 2: List tools
bio-mcp> tools

# Test 3: Health check
bio-mcp> health

# Test 4: List files
bio-mcp> files

# Test 5: Exit
bio-mcp> quit
```

## 🧪 Testing Plan

### 1. Server Testing
- [ ] Start HTTP server successfully
- [ ] Test health endpoint: `curl http://127.0.0.1:3001/health`
- [ ] Test tools endpoint: `curl http://127.0.0.1:3001/tools`
- [ ] Test MCP protocol endpoint with sample request

### 2. Client Testing
- [ ] HTTP client can connect to server
- [ ] List tools via HTTP client
- [ ] Execute sample tool (e.g., list_files)
- [ ] Handle errors gracefully

### 3. Integration Testing
- [ ] Full host-server communication
- [ ] File upload functionality
- [ ] LLM integration with HTTP tools
- [ ] Interactive mode works correctly

## 🐛 Known Issues
1. **Port Conflicts**: Multiple server instances may conflict on port 3001
2. **Handler Access**: Need to properly access MCP server handlers for HTTP endpoints
3. **Error Handling**: HTTP error responses need proper formatting

## 🔄 Next Steps
1. **Resolve Port Conflicts**: Implement proper server cleanup
2. **Fix Handler Access**: Correct MCP server handler integration
3. **Complete Testing**: Full end-to-end testing
4. **Documentation**: Update user documentation
5. **Examples**: Create usage examples

## 📦 Virtual Environment Management

### Current Environment
- **Location**: `./biomcp_env/`
- **Python Version**: 3.11
- **Packages**: mcp, fastapi, uvicorn, aiohttp, aiofiles + dependencies

### To Remove Virtual Environment
```bash
# Deactivate if currently active
deactivate

# Remove the entire directory
rm -rf biomcp_env

# Verify removal
ls -la | grep biomcp_env  # Should show nothing
```

### To Recreate Environment
```bash
# Create new environment
python3 -m venv biomcp_env

# Activate
source biomcp_env/bin/activate

# Install packages
pip install --upgrade pip
pip install mcp fastapi uvicorn aiohttp aiofiles

# Verify
pip list
```

## 🔧 Troubleshooting

### Issue 1: Port Already in Use
```bash
# Check what's using port 3001
lsof -i :3001

# Kill process if needed
kill [PID]

# Or use different port
python bio_mcp.py server --transport http --port 3002
```

### Issue 2: Virtual Environment Issues
```bash
# Check if activated
which python  # Should show biomcp_env path

# Reactivate if needed
source biomcp_env/bin/activate

# Check packages
pip list | grep -E "(mcp|fastapi|uvicorn|aiohttp)"
```

### Issue 3: Module Import Errors
```bash
# Ensure you're in correct directory
pwd  # Should be .../BioMCP/bio_mcp

# Check PYTHONPATH
echo $PYTHONPATH
```

### Issue 4: Connection Refused
```bash
# Verify server is running
curl --noproxy "*" http://127.0.0.1:3001/health

# Check server logs in first terminal
# Look for any error messages
```

## 📊 Success Indicators

### ✅ Server Running Successfully
- Server shows "Uvicorn running on http://127.0.0.1:3001"
- Health endpoint returns `{"status":"healthy","transport":"http"}`
- No error messages in server logs

### ✅ Client Connected Successfully  
- Client shows "Connected to Bio MCP HTTP Server"
- Ping successful message
- Interactive mode starts with command prompt

### ✅ Tools Available
- `tools` command shows list of biological analysis tools
- `status` command shows connected: true
- `health` command shows healthy status

## 🎯 Next Steps After Basic Testing

Once basic testing works:
1. **Upload Test File**: Try uploading a small PDB or FASTA file
2. **Tool Execution**: Test running PROPKA or PyMOL tools
3. **LLM Integration**: Test chat functionality with biological queries
4. **Error Handling**: Test error scenarios and recovery

### Common Issues
1. **Virtual Environment Not Active**: Always run `source biomcp_env/bin/activate` first
2. **Port Already in Use**: Use different port or kill existing processes
3. **Module Import Errors**: Ensure virtual environment is activated
4. **Permission Errors**: Check file permissions in bio_data directory

### Debug Commands
```bash
# Check if virtual environment is active
which python  # Should show path to biomcp_env

# Check installed packages
pip list

# Check running processes on port
lsof -i :3001

# Test server manually
curl --noproxy "*" http://127.0.0.1:3001/health
```

## 📝 Benefits of HTTP Mode

### Advantages over stdio
1. **Better Debugging**: HTTP requests/responses are easily inspectable
2. **Language Agnostic**: Any language can communicate via HTTP
3. **Scalability**: Can handle multiple concurrent connections
4. **Integration**: Easier to integrate with web services and APIs
5. **Monitoring**: Standard HTTP monitoring tools can be used
6. **Authentication**: Can add HTTP-based authentication later

### Use Cases
- **Web Integration**: Direct integration with web applications
- **Microservices**: Deploy as standalone service
- **Remote Access**: Access Bio MCP tools over network
- **Load Balancing**: Multiple server instances behind load balancer
- **API Gateway**: Integration with API management systems

---

**Status**: Implementation complete, testing in progress  
**Branch**: `http-mode`  
**Environment**: `biomcp_env` (virtual environment)