# Pull Request: WebSocket Chat Interface

## Overview

**PR Type:** Feature
**Component:** Frontend (Next.js) + WebSocket Integration
**Related:** Week 7-8 Tasks (Management UI - Chat Interface)
**Branch:** `claude/read-claude-md-ImVqI`
**Status:** Ready for Review

This PR implements a real-time WebSocket chat interface for conversing with AI agents, completing the frontend integration work.

### Key Features

✅ **Real-time messaging** via WebSocket connection
✅ **Token-by-token streaming** for agent responses
✅ **Agent selection** from available agents
✅ **Connection management** with auto-reconnect
✅ **Message history** with auto-scroll
✅ **Conversation persistence** with ID tracking
✅ **Loading states** and error handling
✅ **Connection status** indicators

---

## Table of Contents

1. [Architecture](#architecture)
2. [WebSocket Implementation](#websocket-implementation)
3. [Chat Interface](#chat-interface)
4. [Component Structure](#component-structure)
5. [User Experience](#user-experience)
6. [Testing Guide](#testing-guide)
7. [Future Enhancements](#future-enhancements)

---

## Architecture

### WebSocket Flow

```
┌─────────────────────────────────────────────────────────────┐
│                      User Interface                          │
│                                                              │
│  ┌──────────────┐      ┌──────────────┐                    │
│  │ Agent Select │─────►│ Chat Page    │                    │
│  └──────────────┘      └──────┬───────┘                    │
│                               │                             │
│                               ▼                             │
│                    ┌──────────────────┐                    │
│                    │ ChatInterface    │                    │
│                    │  Component       │                    │
│                    └────────┬─────────┘                    │
│                             │                              │
│                             │ uses                         │
│                             ▼                              │
│                    ┌──────────────────┐                    │
│                    │ useWebSocket     │                    │
│                    │  Hook            │                    │
│                    └────────┬─────────┘                    │
└─────────────────────────────┼──────────────────────────────┘
                              │
                              │ WebSocket
                              │ ws://
                              ▼
                    ┌──────────────────┐
                    │  FastAPI Backend │
                    │                  │
                    │ WebSocket        │
                    │ Endpoint:        │
                    │ /ws/chat/{id}    │
                    └────────┬─────────┘
                             │
                             │ Agent Runtime
                             ▼
                    ┌──────────────────┐
                    │  LangGraph       │
                    │  Agent Engine    │
                    └──────────────────┘
```

### Message Flow

**1. Connection Establishment:**
```
User selects agent
  → ChatInterface mounts
  → useWebSocket hook initializes
  → WebSocket connects with JWT token
  → Connection status updates to "Connected"
```

**2. Sending Message:**
```
User types message
  → Clicks Send (or presses Enter)
  → Message added to UI as "user" message
  → WebSocket sends: { message: "...", conversation_id: null }
  → UI shows "Thinking..." indicator
```

**3. Receiving Response:**
```
Backend processes message
  → Sends: { type: "conversation_started", conversation_id: "..." }
  → useWebSocket stores conversation_id

Agent generates response (streaming)
  → Sends: { type: "chunk", content: "token" } (multiple times)
  → ChatInterface accumulates chunks in streamingContent
  → UI updates in real-time with streaming indicator

Agent completes
  → Sends: { type: "complete" }
  → ChatInterface finalizes message
  → streamingContent moved to messages array
  → UI ready for next message
```

**4. Error Handling:**
```
Connection error occurs
  → Sends: { type: "error", message: "..." }
  → Error displayed in chat as assistant message
  → Auto-reconnect attempts every 3 seconds
```

---

## WebSocket Implementation

### useWebSocket Hook

**File:** `frontend/src/lib/websocket/use-websocket.ts`

**Purpose:** Manages WebSocket connections, auto-reconnect, and message handling.

**Key Features:**

1. **Auto-Connect:** Connects on mount if access token is available
2. **Auto-Reconnect:** Reconnects every 3 seconds on unexpected disconnect
3. **Token Auth:** Includes JWT token in WebSocket URL
4. **Message Parsing:** Handles JSON message parsing with error handling
5. **Cleanup:** Properly closes connection on unmount

**API:**

```typescript
interface UseWebSocketOptions {
  agentId: string
  conversationId?: string | null
  onMessage?: (message: ChatMessage) => void
  onError?: (error: Error) => void
  onConnect?: () => void
  onDisconnect?: () => void
}

function useWebSocket(options: UseWebSocketOptions): {
  isConnected: boolean
  isConnecting: boolean
  sendMessage: (message: string, conversationId?: string | null) => void
  connect: () => void
  disconnect: () => void
}
```

**Example Usage:**

```typescript
const { isConnected, sendMessage } = useWebSocket({
  agentId: 'agent-123',
  conversationId: 'conv-456',
  onMessage: (msg) => {
    if (msg.type === 'chunk') {
      console.log('Received chunk:', msg.content)
    }
  },
  onError: (err) => console.error(err),
})

// Send message
sendMessage('Hello, agent!', 'conv-456')
```

**Connection Lifecycle:**

```typescript
// Initial connection
useEffect(() => {
  if (accessToken) {
    connect() // Auto-connect when token is available
  }
  return () => disconnect() // Cleanup on unmount
}, [accessToken, connect, disconnect])

// Auto-reconnect on disconnect
ws.onclose = (event) => {
  if (shouldReconnectRef.current && event.code !== 1000) {
    setTimeout(() => connect(), 3000)
  }
}
```

### Message Types

**TypeScript Interface:**

```typescript
interface ChatMessage {
  type: 'conversation_started' | 'chunk' | 'complete' | 'error'
  content?: string
  conversation_id?: string
  message?: string
}
```

**Message Examples:**

1. **Conversation Started:**
   ```json
   {
     "type": "conversation_started",
     "conversation_id": "65f1234567890abcdef12345"
   }
   ```

2. **Streaming Chunk:**
   ```json
   {
     "type": "chunk",
     "content": "Hello, "
   }
   ```

3. **Completion:**
   ```json
   {
     "type": "complete"
   }
   ```

4. **Error:**
   ```json
   {
     "type": "error",
     "message": "Agent execution failed"
   }
   ```

---

## Chat Interface

### ChatInterface Component

**File:** `frontend/src/components/chat/chat-interface.tsx`

**Features:**

1. **Header Section:**
   - Agent avatar and name
   - Connection status (Connected/Connecting/Disconnected)
   - Conversation ID badge

2. **Message Display:**
   - User messages (blue, right-aligned)
   - Agent messages (gray, left-aligned)
   - Timestamps for all messages
   - Streaming indicator (blinking cursor)
   - Auto-scroll to latest message

3. **Input Section:**
   - Message input field
   - Send button (Enter key support)
   - Disabled state when disconnected
   - Loading indicator when sending

4. **Empty State:**
   - Friendly welcome message
   - Instructions to start chatting

**Message Bubble Component:**

```typescript
function MessageBubble({ message, isStreaming }: Props) {
  const isUser = message.role === 'user'

  return (
    <div className={cn('flex items-start gap-3', isUser && 'flex-row-reverse')}>
      {/* Avatar */}
      <div className={cn('h-8 w-8 rounded-full', isUser ? 'bg-blue-500' : 'bg-primary/10')}>
        {isUser ? <User className="h-4 w-4 text-white" /> : <Bot className="h-4 w-4 text-primary" />}
      </div>

      {/* Message */}
      <Card className={cn('max-w-[80%]', isUser ? 'bg-blue-500 text-white' : 'bg-muted')}>
        <CardContent className="p-3">
          <p className="text-sm whitespace-pre-wrap">
            {message.content}
            {isStreaming && <span className="animate-pulse">▊</span>}
          </p>
        </CardContent>
      </Card>

      {/* Timestamp */}
      <span className="text-xs text-muted-foreground">
        {message.timestamp.toLocaleTimeString()}
      </span>
    </div>
  )
}
```

**Streaming Implementation:**

```typescript
const [streamingContent, setStreamingContent] = useState('')

const handleMessage = (message: WSMessage) => {
  switch (message.type) {
    case 'chunk':
      // Accumulate streaming chunks
      setStreamingContent((prev) => prev + message.content)
      break

    case 'complete':
      // Finalize message
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: streamingContent,
          timestamp: new Date(),
        },
      ])
      setStreamingContent('')
      break
  }
}
```

---

## Component Structure

### Chat Page

**File:** `frontend/src/app/dashboard/chat/page.tsx`

**Layout:**

```
┌─────────────────────────────────────────┐
│ Chat                    [Change Agent]  │
│ Chatting with Social Analytics Expert   │
├─────────────────────────────────────────┤
│                                         │
│  ┌───────────────────────────────────┐ │
│  │                                   │ │
│  │      ChatInterface Component      │ │
│  │                                   │ │
│  │  - Header with status             │ │
│  │  - Message list (scrollable)      │ │
│  │  - Input field                    │ │
│  │                                   │ │
│  └───────────────────────────────────┘ │
│                                         │
└─────────────────────────────────────────┘
```

**Agent Selection Flow:**

```typescript
// State management
const [selectedAgentId, setSelectedAgentId] = useState('')
const [conversationId, setConversationId] = useState<string | null>(null)

// Fetch agents
const { data: agents = [] } = useQuery({
  queryKey: ['agents'],
  queryFn: () => apiClient.getAgents(),
})

// Agent selection UI
{!selectedAgentId && (
  <Select value={selectedAgentId} onValueChange={setSelectedAgentId}>
    <SelectTrigger>
      <SelectValue placeholder="Select an agent..." />
    </SelectTrigger>
    <SelectContent>
      {agents.map((agent) => (
        <SelectItem key={agent._id} value={agent._id}>
          {agent.name}
        </SelectItem>
      ))}
    </SelectContent>
  </Select>
)}

// Chat interface (shown after selection)
{selectedAgentId && (
  <ChatInterface
    agentId={selectedAgentId}
    agentName={selectedAgent.name}
    conversationId={conversationId}
    onConversationStart={setConversationId}
  />
)}
```

**Change Agent Button:**

```typescript
<Button
  variant="outline"
  onClick={() => {
    setSelectedAgentId('')
    setConversationId(null)
  }}
>
  <ArrowLeft className="h-4 w-4 mr-2" />
  Change Agent
</Button>
```

### Sidebar Navigation

**Updated:** `frontend/src/components/dashboard/sidebar.tsx`

Added Chat link to navigation:

```typescript
const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Chat', href: '/dashboard/chat', icon: MessageSquare }, // NEW
  { name: 'Agents', href: '/dashboard/agents', icon: Bot },
  { name: 'Workflows', href: '/dashboard/workflows', icon: Workflow },
  { name: 'Documents', href: '/dashboard/documents', icon: FileText },
  { name: 'Variables', href: '/dashboard/variables', icon: Database },
  { name: 'Settings', href: '/dashboard/settings', icon: Settings },
]
```

---

## User Experience

### Happy Path

1. **Navigate to Chat:**
   - User clicks "Chat" in sidebar
   - Chat page loads with agent selection

2. **Select Agent:**
   - User sees list of available agents
   - Selects "Social Analytics Expert"
   - Agent info displayed (type, model, tools)

3. **Start Conversation:**
   - Chat interface appears
   - Connection status: "Connecting..." → "Connected"
   - Empty state shows welcome message

4. **Send Message:**
   - User types: "What's my engagement rate this month?"
   - Presses Enter or clicks Send
   - Message appears immediately in chat as user message
   - "Thinking..." indicator shows

5. **Receive Response:**
   - Agent response streams in real-time
   - User sees text appearing token by token
   - Blinking cursor shows streaming is active
   - Response completes, ready for next message

6. **Continue Conversation:**
   - User asks follow-up question
   - Agent remembers conversation context
   - Conversation ID persists across messages

7. **Change Agent:**
   - User clicks "Change Agent"
   - Returns to agent selection
   - Can start new conversation with different agent

### Error Scenarios

**1. No Agents Available:**
```
┌─────────────────────────────────┐
│  Select an Agent                │
├─────────────────────────────────┤
│         🤖                      │
│   No agents available           │
│                                 │
│   Create an agent first to      │
│   start chatting.               │
└─────────────────────────────────┘
```

**2. Connection Lost:**
```
Chat interface shows:
[!] Connection lost. Attempting to reconnect...

Status indicator: 📡 Disconnected (red)
Auto-reconnect: Every 3 seconds
```

**3. Message Send Failed:**
```
Error displayed in chat:
Assistant: "Connection error: WebSocket is not connected"
```

**4. Agent Error:**
```
Error displayed in chat:
Assistant: "Error: Missing required variable: instagram_profile_id"
```

### Loading States

**1. Fetching Agents:**
```
┌─────────────────────────────────┐
│         ⏳                      │
│   Loading agents...             │
└─────────────────────────────────┘
```

**2. Connecting to WebSocket:**
```
Status: ⏳ Connecting...
Input: Disabled with placeholder "Connecting to agent..."
```

**3. Sending Message:**
```
Send button: ⏳ (spinning loader)
Chat shows: "Thinking..." with loader icon
```

**4. Streaming Response:**
```
Assistant message appears with blinking cursor: ▊
Text updates in real-time as chunks arrive
```

---

## Testing Guide

### Manual Testing

#### Setup

1. **Start Backend:**
   ```bash
   cd backend
   source venv/bin/activate
   uvicorn app.main:app --reload
   ```

2. **Start Frontend:**
   ```bash
   cd frontend
   npm run dev
   ```

3. **Create Test Agent:**
   - Navigate to http://localhost:3000/dashboard/agents
   - Click "Create Agent"
   - Fill form with test data
   - Save agent

#### Test Cases

**1. Agent Selection:**
- [ ] Navigate to /dashboard/chat
- [ ] See list of available agents
- [ ] Select an agent
- [ ] See agent info displayed
- [ ] Click agent, see chat interface

**2. WebSocket Connection:**
- [ ] Chat interface loads
- [ ] Status shows "Connecting..."
- [ ] Status changes to "Connected" (green wifi icon)
- [ ] Console shows: "WebSocket connected"

**3. Send Message:**
- [ ] Type message in input
- [ ] Press Enter (or click Send)
- [ ] Message appears in chat as user message
- [ ] Input clears
- [ ] "Thinking..." indicator appears

**4. Receive Streaming Response:**
- [ ] Agent response starts streaming
- [ ] See text appearing token by token
- [ ] Blinking cursor shows during streaming
- [ ] Response completes, cursor disappears
- [ ] Ready to send next message

**5. Conversation Persistence:**
- [ ] Send first message
- [ ] Conversation ID appears in header
- [ ] Send second message (includes conversation_id)
- [ ] Agent remembers previous context

**6. Change Agent:**
- [ ] Click "Change Agent" button
- [ ] Returns to agent selection
- [ ] Conversation ID clears
- [ ] Can select different agent

**7. Connection Error Handling:**
- [ ] Stop backend server
- [ ] Send message
- [ ] See error message in chat
- [ ] Status shows "Disconnected"
- [ ] Auto-reconnect message appears

**8. Auto-Reconnect:**
- [ ] Restart backend server
- [ ] Wait 3 seconds
- [ ] Connection automatically restores
- [ ] Status shows "Connected"
- [ ] Can send messages again

**9. Empty States:**
- [ ] No agents created → See "No agents available" message
- [ ] Fresh conversation → See welcome message
- [ ] No messages → See "Start a conversation" prompt

**10. Responsive Design:**
- [ ] Test on desktop (full width)
- [ ] Test on tablet (medium width)
- [ ] Test on mobile (narrow width)
- [ ] Messages wrap correctly
- [ ] Input remains accessible

### Integration Testing

```typescript
describe('Chat Integration', () => {
  it('should connect to WebSocket on mount', async () => {
    render(<ChatInterface agentId="agent-123" agentName="Test Agent" />)

    await waitFor(() => {
      expect(screen.getByText(/connected/i)).toBeInTheDocument()
    })
  })

  it('should send message and receive response', async () => {
    const { getByPlaceholderText, getByRole } = render(
      <ChatInterface agentId="agent-123" agentName="Test Agent" />
    )

    // Type message
    const input = getByPlaceholderText(/type a message/i)
    await userEvent.type(input, 'Hello')

    // Send message
    const sendButton = getByRole('button', { name: /send/i })
    await userEvent.click(sendButton)

    // Check message appears
    expect(screen.getByText('Hello')).toBeInTheDocument()

    // Wait for response
    await waitFor(() => {
      expect(screen.getByText(/response/i)).toBeInTheDocument()
    })
  })

  it('should handle connection errors gracefully', async () => {
    // Mock WebSocket error
    mockWebSocket.simulateError(new Error('Connection failed'))

    render(<ChatInterface agentId="agent-123" agentName="Test Agent" />)

    await waitFor(() => {
      expect(screen.getByText(/connection error/i)).toBeInTheDocument()
    })
  })
})
```

---

## Future Enhancements

### Not Included in This PR

**1. Conversation History Sidebar** 📝
- List of past conversations
- Click to load conversation history
- Delete old conversations
- Search conversations

**2. File Attachments** 📎
- Upload images/documents in chat
- Send files to agent for analysis
- Display file previews

**3. Voice Input** 🎤
- Speech-to-text for message input
- Text-to-speech for agent responses
- Voice conversation mode

**4. Typing Indicators** ⌨️
- Show when agent is typing
- Show when other users are viewing (multi-user)

**5. Message Actions** ⚙️
- Copy message text
- Regenerate response
- Edit sent message
- Delete message

**6. Rich Formatting** 📝
- Markdown support in messages
- Code syntax highlighting
- Tables and lists
- Inline images

**7. Multi-Agent Conversations** 👥
- Multiple agents in one chat
- Agent-to-agent communication
- Workflow-based conversations

**8. Persistence** 💾
- Auto-save conversations to backend
- Load conversation history on reconnect
- Sync across devices

**9. Notifications** 🔔
- Desktop notifications for new messages
- Sound alerts
- Unread message badges

**10. Performance** ⚡
- Virtual scrolling for long conversations
- Message pagination
- Lazy load old messages

---

## Files Changed

### New Files (3 files)

**WebSocket:**
- `frontend/src/lib/websocket/use-websocket.ts` - WebSocket hook (178 lines)

**Components:**
- `frontend/src/components/chat/chat-interface.tsx` - Chat UI (302 lines)

**Pages:**
- `frontend/src/app/dashboard/chat/page.tsx` - Chat page (158 lines)

**Documentation:**
- `PR_WEBSOCKET_CHAT.md` - This file

### Updated Files (1 file)

**Navigation:**
- `frontend/src/components/dashboard/sidebar.tsx` - Added Chat link (2 lines)

### Line Changes

```
 4 files changed
 642 insertions(+)
 2 modifications
```

**Summary:**
- New code: ~640 lines
- Modified code: ~2 lines
- Net addition: ~642 lines

---

## Review Checklist

### Functionality
- [ ] WebSocket connects on component mount
- [ ] Messages send and receive correctly
- [ ] Streaming works token by token
- [ ] Conversation ID persists across messages
- [ ] Auto-reconnect works after disconnect
- [ ] Error messages display correctly
- [ ] Loading states show appropriately

### Code Quality
- [ ] TypeScript types are correct
- [ ] No `any` types used
- [ ] Proper error handling
- [ ] Memory leaks prevented (cleanup on unmount)
- [ ] WebSocket closed properly
- [ ] Re-renders minimized

### UX
- [ ] Connection status clearly visible
- [ ] Messages appear immediately
- [ ] Streaming feels smooth
- [ ] Auto-scroll works correctly
- [ ] Empty states are helpful
- [ ] Errors are user-friendly
- [ ] Loading indicators are clear

### Performance
- [ ] No unnecessary re-renders
- [ ] WebSocket connection reused
- [ ] Message list handles 100+ messages
- [ ] Streaming doesn't lag
- [ ] Auto-scroll is smooth

### Security
- [ ] JWT token included in WebSocket URL
- [ ] WebSocket uses secure connection in production
- [ ] User can only access their own conversations
- [ ] XSS prevention in message display

---

## Deployment Notes

### Environment Variables

No new environment variables required. Uses existing:
- `NEXT_PUBLIC_WS_URL` - WebSocket server URL (default: `ws://localhost:8000`)

### WebSocket Configuration

**Development:**
```bash
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

**Production:**
```bash
NEXT_PUBLIC_WS_URL=wss://api.yourdomain.com
```

**Important:** Use `wss://` (secure WebSocket) in production!

### Backend Requirements

Ensure backend WebSocket endpoint is running:
- Endpoint: `/ws/chat/{agent_id}`
- Authentication: JWT token in query string (`?token=...`)
- Message format: JSON with `message` and `conversation_id`

### Post-Deployment Verification

- [ ] WebSocket connects successfully
- [ ] Messages send and receive
- [ ] Streaming works
- [ ] Auto-reconnect functions
- [ ] Errors handled gracefully
- [ ] Performance is acceptable

---

## Conclusion

This PR completes the frontend integration by implementing a real-time WebSocket chat interface for conversing with AI agents.

### What's Working

✅ **Real-time messaging** with token-by-token streaming
✅ **Agent selection** from available agents
✅ **Connection management** with status indicators and auto-reconnect
✅ **Message display** with user/assistant differentiation
✅ **Conversation persistence** with ID tracking
✅ **Error handling** with user-friendly messages
✅ **Loading states** for all async operations

### Frontend Integration Complete

With this PR, the frontend is now **fully integrated** with the backend:

1. ✅ **Authentication** - LogTo OAuth with JWT tokens
2. ✅ **Agent Management** - Create, list, delete agents
3. ✅ **Document Upload** - Upload and manage RAG documents
4. ✅ **Variables** - Edit user and organization variables
5. ✅ **Real-time Chat** - WebSocket conversations with streaming

### Next Steps

The platform is now ready for:
1. **User Testing** - Gather feedback on chat UX
2. **Workflow Builder UI** - Visual workflow designer (future work)
3. **Production Deployment** - Deploy to staging/production
4. **Performance Optimization** - Monitor and optimize as needed

**PR Author:** Claude Code Agent
**Date:** January 13, 2026
**Branch:** `claude/read-claude-md-ImVqI`
