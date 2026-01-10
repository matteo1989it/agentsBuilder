import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Bot, MessageSquare, FileText, Zap } from 'lucide-react'

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground mt-2">
          Welcome to your AI Agent Platform
        </p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Agents"
          value="0"
          description="Active agents"
          icon={<Bot className="h-4 w-4" />}
        />
        <StatCard
          title="Conversations"
          value="0"
          description="This month"
          icon={<MessageSquare className="h-4 w-4" />}
        />
        <StatCard
          title="Documents"
          value="0"
          description="Uploaded"
          icon={<FileText className="h-4 w-4" />}
        />
        <StatCard
          title="API Calls"
          value="0"
          description="This week"
          icon={<Zap className="h-4 w-4" />}
        />
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-2">
          <QuickAction
            title="Create Agent"
            description="Build a new AI agent"
            href="/dashboard/agents/new"
          />
          <QuickAction
            title="Upload Documents"
            description="Add knowledge to your agents"
            href="/dashboard/documents"
          />
          <QuickAction
            title="Create Workflow"
            description="Build multi-agent workflows"
            href="/dashboard/workflows/new"
          />
          <QuickAction
            title="Manage Variables"
            description="Configure agent variables"
            href="/dashboard/variables"
          />
        </CardContent>
      </Card>

      {/* Recent Activity */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground text-center py-8">
            No recent activity
          </p>
        </CardContent>
      </Card>
    </div>
  )
}

function StatCard({
  title,
  value,
  description,
  icon,
}: {
  title: string
  value: string
  description: string
  icon: React.ReactNode
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <div className="text-muted-foreground">{icon}</div>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        <p className="text-xs text-muted-foreground">{description}</p>
      </CardContent>
    </Card>
  )
}

function QuickAction({
  title,
  description,
  href,
}: {
  title: string
  description: string
  href: string
}) {
  return (
    <a
      href={href}
      className="block p-4 border rounded-lg hover:bg-accent transition-colors"
    >
      <h3 className="font-semibold mb-1">{title}</h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </a>
  )
}
