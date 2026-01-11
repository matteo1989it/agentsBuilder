import Link from 'next/link'
import { ArrowRight, Bot, Zap, Shield, Code } from 'lucide-react'

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center">
      {/* Hero Section */}
      <div className="w-full px-4 py-16 md:py-24 bg-gradient-to-b from-primary/5 to-background">
        <div className="container mx-auto max-w-6xl">
          <div className="text-center space-y-6">
            <h1 className="text-4xl md:text-6xl font-bold tracking-tight">
              AI Agent Platform
            </h1>
            <p className="text-xl md:text-2xl text-muted-foreground max-w-3xl mx-auto">
              Build and deploy custom AI agents with document access, external APIs, and multi-model provider support
            </p>
            <div className="flex gap-4 justify-center pt-4">
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors font-medium"
              >
                Get Started
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/docs"
                className="inline-flex items-center gap-2 px-6 py-3 border border-border rounded-lg hover:bg-accent transition-colors font-medium"
              >
                Documentation
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="w-full px-4 py-16">
        <div className="container mx-auto max-w-6xl">
          <h2 className="text-3xl font-bold text-center mb-12">Key Features</h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            <FeatureCard
              icon={<Bot className="w-8 h-8" />}
              title="Multi-Agent Workflows"
              description="Orchestrate multiple agents with conditional branching and state management"
            />
            <FeatureCard
              icon={<Zap className="w-8 h-8" />}
              title="Real-time Streaming"
              description="Token-by-token streaming responses via WebSocket for better UX"
            />
            <FeatureCard
              icon={<Shield className="w-8 h-8" />}
              title="Enterprise Ready"
              description="Multi-tenant architecture with role-based access control"
            />
            <FeatureCard
              icon={<Code className="w-8 h-8" />}
              title="MCP Servers"
              description="Extend agents with custom tools via Model Context Protocol"
            />
          </div>
        </div>
      </div>

      {/* Status Section */}
      <div className="w-full px-4 py-16 bg-muted/30">
        <div className="container mx-auto max-w-4xl">
          <h2 className="text-2xl font-bold mb-8">Development Progress</h2>
          <div className="space-y-4">
            <ProgressItem title="Core Infrastructure" status="complete" />
            <ProgressItem title="Agent Runtime & Variables" status="complete" />
            <ProgressItem title="MCP Server Integration" status="complete" />
            <ProgressItem title="Management UI" status="in-progress" />
            <ProgressItem title="RAG & Workflows" status="upcoming" />
            <ProgressItem title="Production Deployment" status="upcoming" />
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="w-full px-4 py-8 border-t">
        <div className="container mx-auto max-w-6xl text-center text-sm text-muted-foreground">
          <p>AI Agent Platform v1.2.0 - Built with Next.js, FastAPI, and LangChain</p>
        </div>
      </footer>
    </main>
  )
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode
  title: string
  description: string
}) {
  return (
    <div className="p-6 border rounded-lg bg-card hover:shadow-md transition-shadow">
      <div className="text-primary mb-4">{icon}</div>
      <h3 className="font-semibold mb-2">{title}</h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </div>
  )
}

function ProgressItem({
  title,
  status,
}: {
  title: string
  status: 'complete' | 'in-progress' | 'upcoming'
}) {
  const statusConfig = {
    complete: { color: 'bg-green-500', text: 'Complete' },
    'in-progress': { color: 'bg-blue-500', text: 'In Progress' },
    upcoming: { color: 'bg-gray-300', text: 'Upcoming' },
  }

  const config = statusConfig[status]

  return (
    <div className="flex items-center justify-between p-4 border rounded-lg">
      <span className="font-medium">{title}</span>
      <div className="flex items-center gap-2">
        <div className={`w-2 h-2 rounded-full ${config.color}`} />
        <span className="text-sm text-muted-foreground">{config.text}</span>
      </div>
    </div>
  )
}
