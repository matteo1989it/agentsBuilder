# AI Agent Platform - Frontend

Management UI for the AI Agent Platform built with Next.js 14, TypeScript, and Tailwind CSS.

## Features

- **Agent Management**: Create, edit, and manage AI agents
- **Variable Configuration**: Manage variables across multiple scopes
- **Document Management**: Upload and organize agent knowledge
- **Workflow Builder**: Build multi-agent workflows (coming soon)
- **Real-time Chat Testing**: Test agents directly in the UI
- **Role-based Access**: Admin and user roles with appropriate permissions

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS + shadcn/ui components
- **State Management**: TanStack Query (React Query)
- **Authentication**: LogTo
- **Code Editor**: Monaco Editor
- **Workflow Builder**: React Flow
- **Icons**: Lucide React

## Project Structure

```
frontend/
├── src/
│   ├── app/                    # Next.js app directory
│   │   ├── dashboard/          # Dashboard pages
│   │   │   ├── agents/         # Agent management
│   │   │   ├── workflows/      # Workflow builder
│   │   │   ├── documents/      # Document management
│   │   │   ├── variables/      # Variable management
│   │   │   └── settings/       # Settings
│   │   ├── layout.tsx          # Root layout
│   │   ├── page.tsx            # Landing page
│   │   └── globals.css         # Global styles
│   │
│   ├── components/             # React components
│   │   ├── ui/                 # shadcn/ui components
│   │   └── dashboard/          # Dashboard-specific components
│   │
│   ├── lib/                    # Utilities
│   │   ├── api.ts              # API client
│   │   └── utils.ts            # Helper functions
│   │
│   └── types/                  # TypeScript types
│       └── index.ts            # Type definitions
│
├── public/                     # Static assets
├── package.json
├── tsconfig.json
├── tailwind.config.ts
└── next.config.js
```

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Backend API running on http://localhost:8000
- LogTo instance (optional for authentication)

### Installation

1. **Install dependencies**:
```bash
cd frontend
npm install
```

2. **Configure environment**:
```bash
cp .env.local.example .env.local
```

Edit `.env.local` with your configuration:
```env
# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# LogTo Configuration (optional)
NEXT_PUBLIC_LOGTO_ENDPOINT=https://your-logto-instance.com
NEXT_PUBLIC_LOGTO_APP_ID=your-app-id
LOGTO_APP_SECRET=your-app-secret
LOGTO_COOKIE_SECRET=complex-random-string

# Environment
NEXT_PUBLIC_ENVIRONMENT=development
```

3. **Run development server**:
```bash
npm run dev
```

The app will be available at http://localhost:3000

### Build for Production

```bash
npm run build
npm start
```

## Development

### Adding New Pages

Create a new file in `src/app/dashboard/[page-name]/page.tsx`:

```typescript
export default function MyPage() {
  return (
    <div>
      <h1>My Page</h1>
    </div>
  )
}
```

### Using the API Client

The API client is pre-configured and typed:

```typescript
import { apiClient } from '@/lib/api'

// Set authentication token (from LogTo)
apiClient.setToken(token)

// Make API calls
const agents = await apiClient.getAgents()
const agent = await apiClient.createAgent(data)
```

### Adding shadcn/ui Components

We use shadcn/ui components. To add a new component:

```bash
npx shadcn-ui@latest add [component-name]
```

Example:
```bash
npx shadcn-ui@latest add dialog
```

### Using React Query

All API calls should use React Query for caching and state management:

```typescript
'use client'

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

export function MyComponent() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.getAgents(),
  })

  if (isLoading) return <div>Loading...</div>
  if (error) return <div>Error: {error.message}</div>

  return <div>{/* Render data */}</div>
}
```

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm start` - Start production server
- `npm run lint` - Run ESLint
- `npm run type-check` - Run TypeScript type checking

## Component Library

### UI Components

Located in `src/components/ui/`:

- `Button` - Button component with variants
- `Card` - Card container with header, content, footer
- `Input` - Text input field
- `Label` - Form label
- `Badge` - Badge/pill component

Example usage:

```typescript
import { Button } from '@/components/ui/button'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'

export function MyComponent() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>My Card</CardTitle>
      </CardHeader>
      <CardContent>
        <Button>Click me</Button>
      </CardContent>
    </Card>
  )
}
```

### Dashboard Components

Located in `src/components/dashboard/`:

- `Sidebar` - Navigation sidebar

## Styling

We use Tailwind CSS with a custom design system. Theme colors are defined in `tailwind.config.ts` and `globals.css`.

### Using Tailwind

```typescript
<div className="flex items-center gap-4 p-6 border rounded-lg bg-card">
  <h2 className="text-xl font-bold">Title</h2>
</div>
```

### Using the cn() utility

Combine class names conditionally:

```typescript
import { cn } from '@/lib/utils'

<div className={cn(
  "base-classes",
  isActive && "active-classes",
  variant === 'primary' && "primary-classes"
)}>
  Content
</div>
```

## Authentication (LogTo)

LogTo integration is prepared but not yet fully implemented. To add authentication:

1. Configure LogTo in `.env.local`
2. Add LogTo provider to `src/app/layout.tsx`
3. Protect routes with middleware
4. Use LogTo hooks in components

See [LogTo Next.js documentation](https://docs.logto.io/quick-starts/next-js/) for details.

## API Integration

### Type-Safe API Calls

All API responses are fully typed:

```typescript
import type { Agent, CreateAgentRequest } from '@/types'

const newAgent: CreateAgentRequest = {
  org_id: "...",
  name: "My Agent",
  type: "single",
  system_prompt_template: "You are...",
  model_config: {
    provider: "openai",
    model: "gpt-4-turbo-preview",
    temperature: 0.7
  },
  tools: [],
  required_user_variables: ["name"]
}

const agent: Agent = await apiClient.createAgent(newAgent)
```

### WebSocket Chat

For real-time chat, use the WebSocket connection:

```typescript
const ws = new WebSocket(`${wsUrl}/ws/chat/${agentId}?token=${token}`)

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)

  if (data.type === 'chunk') {
    // Handle streaming token
    console.log(data.content)
  }
}

ws.send(JSON.stringify({
  message: "Hello!",
  conversation_id: null
}))
```

## Troubleshooting

### Module not found errors

Make sure all dependencies are installed:
```bash
npm install
```

### TypeScript errors

Run type checking to identify issues:
```bash
npm run type-check
```

### API connection refused

Ensure the backend is running on http://localhost:8000:
```bash
cd ../backend
uvicorn app.main:app --reload
```

### Styles not applying

Restart the development server:
```bash
npm run dev
```

## Next Steps

- [ ] Implement LogTo authentication
- [ ] Build agent create/edit form
- [ ] Integrate Monaco Editor for prompts
- [ ] Build workflow builder with React Flow
- [ ] Add document upload functionality
- [ ] Implement variable editor
- [ ] Add real-time chat testing UI

## Contributing

1. Create feature branch from main
2. Follow TypeScript and ESLint rules
3. Use shadcn/ui components
4. Write type-safe code
5. Test thoroughly

## Resources

- [Next.js Documentation](https://nextjs.org/docs)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [shadcn/ui Documentation](https://ui.shadcn.com/)
- [TanStack Query Documentation](https://tanstack.com/query/latest)
- [LogTo Documentation](https://docs.logto.io/)

## License

Part of the AI Agent Platform project.
