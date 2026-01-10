# AI Agent Platform - Test Chat UI

A simple, standalone web interface for testing the WebSocket chat functionality of the AI Agent Platform.

## 🚀 Quick Start

### 1. Start the Backend

```bash
# Terminal 1: Start databases
docker-compose -f docker-compose.dev.yml up -d

# Terminal 2: Start backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

### 2. Open the Test UI

Simply open `chat.html` in your browser:

```bash
# macOS
open test-ui/chat.html

# Linux
xdg-open test-ui/chat.html

# Windows
start test-ui/chat.html
```

Or navigate to `file:///path/to/agentsBuilder/test-ui/chat.html` in your browser.

### 3. Configure Connection

You'll need:

1. **JWT Token** - Get this from LogTo after login
2. **Agent ID** - MongoDB ObjectId of an agent you've created

## 📋 Step-by-Step Setup

### Getting a JWT Token

**Option A: Use LogTo UI**
1. Go to your LogTo instance
2. Sign in with a test user
3. Open browser DevTools (F12)
4. Go to Application → Local Storage
5. Find the token (usually under key like `oidc.user:{client_id}`)
6. Copy the `access_token` value

**Option B: Use the API**
```bash
# After creating a user in LogTo, use the Management API
# or sign in via the frontend to get a token
```

### Creating a Test Agent

```bash
# 1. Get your JWT token (from LogTo)
export JWT="your_jwt_token_here"

# 2. Create an organization (or get existing org_id)
ORG_ID="507f1f77bcf86cd799439011"

# 3. Create a test agent
curl -X POST http://localhost:8000/api/agents \
  -H "Authorization: Bearer $JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "org_id": "'$ORG_ID'",
    "name": "Test Chat Agent",
    "type": "single",
    "system_prompt_template": "You are a helpful AI assistant.\n\nUser: {{user.name}}\nToday: {{system.current_date}}\n\nBe friendly and concise.",
    "model_config": {
      "provider": "openai",
      "model": "gpt-4-turbo-preview",
      "temperature": 0.7
    },
    "tools": [],
    "required_user_variables": [],
    "optional_user_variables": ["name"],
    "agent_variables": {}
  }'

# 4. Note the returned agent ID
```

### Setting User Variables (Optional)

```bash
curl -X PUT http://localhost:8000/api/variables/user/me \
  -H "Authorization: Bearer $JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "variables": {
      "name": "Test User",
      "timezone": "America/New_York"
    }
  }'
```

## 🎯 Using the Test UI

### 1. Configuration Panel

- **API URL**: WebSocket base URL (default: `ws://localhost:8000`)
- **JWT Token**: Paste your JWT token from LogTo
- **Agent ID**: MongoDB ObjectId of the agent
- **Runtime Context**: Optional JSON object for context variables

Example runtime context:
```json
{
  "selected_metric": "engagement",
  "time_period": "last_30_days"
}
```

### 2. Connect to Agent

Click "Connect to Agent" button. You should see:
- Status change to "Connected"
- Green pulsing dot
- Message input becomes enabled

### 3. Send Messages

- Type your message in the input box
- Press Enter or click "Send"
- Watch the response stream in real-time!

### 4. Features

- ✅ **Real-time streaming**: See tokens as they're generated
- ✅ **Conversation persistence**: Continues previous conversation
- ✅ **Status indicators**: Connection state, conversation ID
- ✅ **Error handling**: Clear error messages
- ✅ **Runtime context**: Add dynamic variables per message
- ✅ **Clear history**: Start fresh conversation
- ✅ **Auto-scroll**: Always see latest messages

## 🔧 Configuration Examples

### Example 1: Simple Chat Agent

```json
{
  "name": "Simple Assistant",
  "system_prompt_template": "You are a helpful assistant. Be concise and friendly.",
  "model_config": {
    "provider": "openai",
    "model": "gpt-3.5-turbo",
    "temperature": 0.7
  }
}
```

### Example 2: Social Analytics Expert

```json
{
  "name": "Social Analytics Expert",
  "system_prompt_template": "You are {{agent.specialty}} for {{organization.company_name}}.\nUser: {{user.name}}\nAnalyze Instagram profile: {{user.instagram_profile_id}}",
  "model_config": {
    "provider": "openai",
    "model": "gpt-4-turbo-preview",
    "temperature": 0.7
  },
  "required_user_variables": ["instagram_profile_id"],
  "agent_variables": {
    "specialty": "social media analytics expert"
  }
}
```

### Example 3: Using Claude

```json
{
  "name": "Claude Assistant",
  "system_prompt_template": "You are a thoughtful AI assistant powered by Claude.",
  "model_config": {
    "provider": "anthropic",
    "model": "claude-3-5-sonnet-20241022",
    "temperature": 0.7,
    "max_tokens": 4096
  }
}
```

## 🐛 Troubleshooting

### "Token verification failed"

- Check that your JWT token is valid and not expired
- Ensure the token is from the correct LogTo instance
- Verify `LOGTO_ENDPOINT` in backend `.env` matches your LogTo URL

### "Agent not found"

- Verify the Agent ID exists in MongoDB
- Check that you have access to the agent (check `agent_access` in user document)
- Ensure agent belongs to your organization

### "Missing required variable"

- Check the agent's `required_user_variables`
- Set missing variables via `/api/variables/user/me`
- Or make the variables optional in agent configuration

### "WebSocket connection failed"

- Ensure backend is running on the correct port
- Check that WebSocket URL is correct (ws:// not http://)
- Verify firewall/proxy settings allow WebSocket connections

### Connection closes immediately

- Check backend logs for error messages
- Verify JWT token format and validity
- Ensure agent exists and you have access

## 📊 Monitoring

Watch the backend logs to see:
```bash
# In the terminal running uvicorn
INFO:     WebSocket connected for user 507f...
INFO:     Executing agent 'Test Chat Agent' for user test@example.com
DEBUG:    Interpolated system prompt (123 chars)
INFO:     Completed response for conversation 507f...
```

## 🎨 UI Features

### Message Types

- **User Messages**: Blue, right-aligned
- **Assistant Messages**: Gray, left-aligned, streaming
- **System Messages**: Yellow, centered
- **Error Messages**: Red, centered

### Visual Indicators

- **Status Dot**:
  - Red = Disconnected
  - Green (pulsing) = Connected
- **Typing Indicator**: Animated dots while agent is responding
- **Conversation ID**: Shows current conversation (first 8 chars)

## 💡 Tips

1. **Reconnecting**: If connection drops, click "Reconnect" button
2. **Testing Variables**: Use runtime context to test dynamic variables
3. **Clearing Chat**: Starts new conversation (new conversation_id)
4. **Config Panel**: Click status text to show/hide configuration
5. **Enter Key**: Send message with Enter, Shift+Enter for new line

## 📝 Example Test Flow

1. Start backend services
2. Create test user in LogTo
3. Get JWT token from LogTo
4. Create test agent via API
5. Open chat.html
6. Paste JWT and Agent ID
7. Click "Connect to Agent"
8. Send: "Hello! Who are you?"
9. Watch response stream in real-time
10. Continue conversation with context

## 🔗 API Endpoints Used

- `WS /ws/chat/{agent_id}?token={jwt}` - WebSocket chat
- Backend validates token, agent access, and org membership

## 📚 Related Documentation

- [Main README](../README.md) - Project overview
- [Backend README](../backend/README.md) - API documentation
- [CLAUDE.md](../CLAUDE.md) - Complete specification

---

**Note**: This is a test UI for development. For production, use the Next.js frontend (Week 7-8).
