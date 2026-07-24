# AI Agent Platform TypeScript SDK

A comprehensive TypeScript SDK for interacting with the AI Agent Platform. Build, deploy, and interact with AI agents using a type-safe, intuitive API.

## Installation

```bash
npm install @ai-agent-platform/sdk
# or
yarn add @ai-agent-platform/sdk
# or
pnpm add @ai-agent-platform/sdk
```

## Quick Start

```typescript
import { AgentPlatformSDK } from '@ai-agent-platform/sdk';

// Initialize the SDK
const sdk = new AgentPlatformSDK({
  apiUrl: 'https://api.your-platform.com',
  wsUrl: 'wss://api.your-platform.com',
});

// Set authentication token (from LogTo or your auth provider)
sdk.setToken(accessToken);

// List available agents
const { agents } = await sdk.agents.list();

// Chat with an agent (streaming)
for await (const event of sdk.agents.chat('agent-id', 'Hello!')) {
  if (event.type === 'chunk') {
    process.stdout.write(event.content);
  }
}
```

## Features

- **Type-safe API** - Full TypeScript support with comprehensive type definitions
- **Streaming support** - Real-time responses via WebSocket with async iterators
- **Auto-reconnection** - Automatic WebSocket reconnection with configurable retries
- **Token management** - Built-in token refresh callbacks
- **Modular design** - Use individual clients or the unified SDK

## API Overview

### Agents

```typescript
// List agents
const { agents, total } = await sdk.agents.list();

// Get agent details
const agent = await sdk.agents.get('agent-id');

// Create agent (admin only)
const newAgent = await sdk.agents.create({
  name: 'My Agent',
  systemPromptTemplate: 'You are a helpful assistant for {{user.name}}',
  modelConfig: {
    provider: 'openai',
    model: 'gpt-4-turbo',
    temperature: 0.7,
  },
});

// Chat with streaming (including tool visibility)
for await (const event of sdk.agents.chat('agent-id', 'Hello!')) {
  switch (event.type) {
    case 'conversation_started':
      console.log('Started:', event.conversationId);
      break;
    case 'chunk':
      process.stdout.write(event.content);
      break;
    case 'tool_call_start':
      console.log(`\n[Calling tool: ${event.toolName}]`);
      break;
    case 'tool_call_end':
      console.log(`[Tool ${event.toolName} returned]`);
      break;
    case 'thinking':
      console.log('[Agent is thinking...]');
      break;
    case 'complete':
      console.log('\nDone!');
      break;
    case 'error':
      console.error('Error:', event.error);
      break;
  }
}

// Send message to existing conversation
const response = await sdk.agents.sendMessage(
  'agent-id',
  'Follow up question',
  'conversation-id'
);
```

### Conversations

```typescript
// List conversations
const { conversations } = await sdk.conversations.list({
  agentId: 'agent-id',
  limit: 20,
});

// Get conversation with messages
const conversation = await sdk.conversations.get('conversation-id');

// Archive/delete conversation
await sdk.conversations.archive('conversation-id');
await sdk.conversations.delete('conversation-id');
```

### Variables

```typescript
// Get my variables
const myVars = await sdk.variables.getMyVariables();

// Set a user variable
await sdk.variables.setMyVariable('preferred_name', 'John');

// Get agent variables
const agentVars = await sdk.variables.getAgentVariables('agent-id');

// Build full context for an agent
const context = await sdk.variables.buildContext('agent-id');
// Returns: { system, organization, agent, user }

// Client-side variable interpolation
const result = sdk.variables.interpolate(
  'Hello {{user.name}}, welcome to {{organization.company_name}}!',
  context
);
```

### Documents (RAG)

```typescript
// Upload a document
const doc = await sdk.documents.upload(file, 'agent-id', 'document.pdf');

// Query documents
const { results } = await sdk.documents.query('agent-id', 'search query', {
  topK: 5,
  scoreThreshold: 0.7,
});

// List agent documents
const { documents } = await sdk.documents.list({ agentId: 'agent-id' });
```

### Workflows

```typescript
// List workflows
const { workflows } = await sdk.workflows.list();

// Trigger workflow execution
const execution = await sdk.workflows.trigger('workflow-id', {
  input: { query: 'Analyze this data' },
});

// Wait for completion
const result = await sdk.workflows.waitForCompletion(execution.id, {
  pollInterval: 2000,
  timeout: 300000,
});
```

### Usage & Costs

```typescript
// Get usage summary
const summary = await sdk.usage.getSummary({ days: 30 });

// Get cost breakdown by agent
const byAgent = await sdk.usage.getByAgent({ days: 7 });

// Check budget status
const budget = await sdk.usage.getBudgetStatus();

// Client-side cost estimation
const estimatedCost = sdk.usage.estimateCost('gpt-4-turbo', 1000, 500);
console.log(sdk.usage.formatCost(estimatedCost)); // $0.025
```

### Direct LLM Access

```typescript
// List providers
const { providers, configured } = await sdk.llm.listProviders();

// Direct completion (without agents)
const response = await sdk.llm.complete({
  provider: 'openai',
  model: 'gpt-4-turbo',
  messages: [{ role: 'user', content: 'Hello!' }],
  temperature: 0.7,
});
```

## Configuration

```typescript
const sdk = new AgentPlatformSDK({
  // Required
  apiUrl: 'https://api.your-platform.com',
  wsUrl: 'wss://api.your-platform.com',

  // Optional
  timeout: 30000, // Request timeout in ms
  maxReconnectAttempts: 5, // WebSocket reconnect attempts
  reconnectDelay: 1000, // Delay between reconnects

  // Token refresh callback
  onTokenExpired: async () => {
    const newToken = await refreshToken();
    return newToken;
  },
});
```

## Development Helper

For local development:

```typescript
import { SDK } from '@ai-agent-platform/sdk';

// Quick setup for localhost
const sdk = SDK.development(accessToken);
```

## Error Handling

```typescript
import { SDKError } from '@ai-agent-platform/sdk';

try {
  await sdk.agents.get('invalid-id');
} catch (error) {
  if (error instanceof SDKError) {
    console.error(`Error ${error.status}: ${error.message}`);
    console.error('Details:', error.details);
  }
}
```

## Browser Support

The SDK works in both Node.js and browser environments. For browsers, ensure your bundler handles the WebSocket polyfill if needed.

## License

MIT
