'use client'

import { useState, useEffect } from 'react'
import { Plus, Bot, MessageSquare, FileText, Zap } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import Link from 'next/link'
import { 
  StatCard, 
  QuickAction, 
  ActivityItem 
} from '@/components/dashboard/DashboardComponents'

interface DashboardStats {
  agents: { total: number, active: number, trend: string, history: number[] }
  conversations: { total: number, thisMonth: number, trend: string, history: number[] }
  documents: { total: number, uploaded: number, trend: string, history: number[] }
  apiCalls: { total: number, thisWeek: number, trend: string, history: number[] }
}

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const fetchStats = async () => {
      setIsLoading(true)
      await new Promise(resolve => setTimeout(resolve, 1000))
      
      setStats({
        agents: { total: 12, active: 8, trend: '+12%', history: [8, 9, 10, 11, 11, 12] },
        conversations: { total: 156, thisMonth: 42, trend: '+8%', history: [35, 38, 39, 40, 41, 42] },
        documents: { total: 48, uploaded: 12, trend: '-3%', history: [18, 17, 16, 15, 14, 12] },
        apiCalls: { total: 2847, thisWeek: 342, trend: '+25%', history: [280, 295, 310, 320, 330, 342] }
      })
      
      setIsLoading(false)
    }
    
    fetchStats()
  }, [])

  const quickActions = [
    {
      title: 'Create Agent',
      description: 'Build a new AI agent',
      href: '/dashboard/agents/new',
      icon: <Bot className="h-5 w-5" />,
      lastUsed: new Date(Date.now() - 3600000 * 2).toISOString()
    },
    {
      title: 'Upload Documents',
      description: 'Add knowledge to your agents',
      href: '/dashboard/documents',
      icon: <FileText className="h-5 w-5" />,
      lastUsed: new Date(Date.now() - 3600000 * 24).toISOString()
    },
    {
      title: 'Create Workflow',
      description: 'Build multi-agent workflows',
      href: '/dashboard/workflows/new',
      icon: <Zap className="h-5 w-5" />,
      lastUsed: new Date(Date.now() - 3600000 * 48).toISOString()
    },
    {
      title: 'Manage Variables',
      description: 'Configure agent variables',
      href: '/dashboard/variables',
      icon: <MessageSquare className="h-5 w-5" />,
      lastUsed: new Date(Date.now() - 3600000 * 72).toISOString()
    }
  ]

  const activities = [
    {
      type: 'agent_created' as const,
      title: 'New agent created',
      description: 'Customer Service Bot was created',
      timestamp: new Date(Date.now() - 60000 * 5),
      user: { name: 'You' }
    },
    {
      type: 'document_uploaded' as const,
      title: 'Documents uploaded',
      description: '3 PDF files added to knowledge base',
      timestamp: new Date(Date.now() - 60000 * 30),
      user: { name: 'You' }
    },
    {
      type: 'workflow_run' as const,
      title: 'Workflow executed',
      description: 'Social Media Automation completed successfully',
      timestamp: new Date(Date.now() - 60000 * 120),
      user: { name: 'John D.' }
    },
    {
      type: 'agent_created' as const,
      title: 'Agent configured',
      description: 'Data Analyst settings updated',
      timestamp: new Date(Date.now() - 60000 * 180),
      user: { name: 'Sarah M.' }
    },
    {
      type: 'document_uploaded' as const,
      title: 'Document deleted',
      description: 'Outdated product catalog removed',
      timestamp: new Date(Date.now() - 60000 * 300),
      user: { name: 'You' }
    }
  ]

  return (
    <div className="space-y-6 animate-in fade-in slide-in-from-top-4 duration-500">
      {/* Header */}
      <div className="animate-in fade-in slide-in-from-top-2 duration-500">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground mt-2">
          Welcome to your AI Agent Platform
        </p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 animate-in fade-in slide-in-from-top-2 duration-500 delay-100">
        <StatCard
          title="Total Agents"
          value={stats?.agents.total || 0}
          description={`${stats?.agents.active || 0} active agents`}
          icon={<Bot className="h-4 w-4" />}
          trend={{ value: stats?.agents.trend || '+0%', direction: stats?.agents.trend?.includes('+') ? 'up' : 'down' }}
          sparklineData={stats?.agents.history || []}
          isLoading={isLoading}
          color={stats?.agents.trend?.includes('+') ? 'green' : 'yellow'}
        />
        <StatCard
          title="Conversations"
          value={stats?.conversations.total || 0}
          description={`${stats?.conversations.thisMonth || 0} this month`}
          icon={<MessageSquare className="h-4 w-4" />}
          trend={{ value: stats?.conversations.trend || '+0%', direction: stats?.conversations.trend?.includes('+') ? 'up' : 'down' }}
          sparklineData={stats?.conversations.history || []}
          isLoading={isLoading}
          color={stats?.conversations.trend?.includes('+') ? 'green' : 'yellow'}
        />
        <StatCard
          title="Documents"
          value={stats?.documents.total || 0}
          description={`${stats?.documents.uploaded || 0} uploaded`}
          icon={<FileText className="h-4 w-4" />}
          trend={{ value: stats?.documents.trend || '+0%', direction: stats?.documents.trend?.includes('+') ? 'up' : 'down' }}
          sparklineData={stats?.documents.history || []}
          isLoading={isLoading}
          color={stats?.documents.trend?.includes('-') ? 'red' : 'yellow'}
        />
        <StatCard
          title="API Calls"
          value={stats?.apiCalls.total || 0}
          description={`${stats?.apiCalls.thisWeek || 0} this week`}
          icon={<Zap className="h-4 w-4" />}
          trend={{ value: stats?.apiCalls.trend || '+0%', direction: stats?.apiCalls.trend?.includes('+') ? 'up' : 'down' }}
          sparklineData={stats?.apiCalls.history || []}
          isLoading={isLoading}
          color={stats?.apiCalls.trend?.includes('+') ? 'green' : 'yellow'}
        />
      </div>

      {/* Quick Actions */}
      <div className="animate-in fade-in slide-in-from-top-2 duration-500 delay-200">
        <Card>
          <CardHeader className="flex items-center justify-between">
            <CardTitle>Quick Actions</CardTitle>
            <Link href="/dashboard">
              <Button variant="ghost" size="sm">
                View all
              </Button>
            </Link>
          </CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-2">
            {quickActions.map((action, index) => (
              <div
                key={action.href}
                className="animate-in fade-in slide-in-from-bottom-2 duration-500"
                style={{ animationDelay: `${index * 50}ms` }}
              >
                <QuickAction {...action} />
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Recent Activity */}
      <div className="animate-in fade-in slide-in-from-top-2 duration-500 delay-300">
        <Card>
          <CardHeader className="flex items-center justify-between">
            <CardTitle>Recent Activity</CardTitle>
            <Button variant="ghost" size="sm" disabled={isLoading}>
              Load More
            </Button>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="h-20 bg-muted rounded animate-pulse" />
                ))}
              </div>
            ) : activities.length > 0 ? (
              <div className="space-y-3">
                {activities.map((activity, index) => (
                  <div
                    key={activity.title + index}
                    className="animate-in fade-in slide-in-from-left-2 duration-500"
                    style={{ animationDelay: `${index * 75}ms` }}
                  >
                    <ActivityItem {...activity} />
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 space-y-4">
                <FileText className="h-12 w-12 mx-auto text-muted-foreground/50" />
                <p className="text-sm text-muted-foreground">
                  No recent activity
                </p>
                <Link href="/dashboard/agents/new">
                  <Button variant="outline" size="sm">
                    <Plus className="h-4 w-4 mr-2" />
                    Get Started
                  </Button>
                </Link>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
