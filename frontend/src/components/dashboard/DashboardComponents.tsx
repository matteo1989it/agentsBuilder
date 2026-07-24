'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Bot, MessageSquare, FileText, Zap, TrendingUp, TrendingDown } from 'lucide-react'
import { cn } from '@/lib/utils'

interface StatCardProps {
  title: string
  value: string | number
  description: string
  icon: React.ReactNode
  trend?: {
    value: string
    direction: 'up' | 'down'
  }
  sparklineData?: number[]
  isLoading?: boolean
  color?: 'default' | 'green' | 'red' | 'yellow'
}

export function StatCard({
  title,
  value,
  description,
  icon,
  trend,
  sparklineData,
  isLoading = false,
  color = 'default'
}: StatCardProps) {
  const colorClasses = {
    default: 'border-border',
    green: 'border-green-200 bg-green-50/50',
    red: 'border-red-200 bg-red-50/50',
    yellow: 'border-yellow-200 bg-yellow-50/50'
  }

  const trendColor = trend?.direction === 'up' ? 'text-green-600' : 'text-red-600'
  const trendIcon = trend?.direction === 'up' ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />

  return (
    <Card className={cn('transition-all duration-300 hover:shadow-lg hover:scale-[1.02]', colorClasses[color])}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <div className={cn('p-2 rounded-lg transition-all duration-200', {
          'bg-blue-100 text-blue-600': color === 'default',
          'bg-green-100 text-green-600': color === 'green',
          'bg-red-100 text-red-600': color === 'red',
          'bg-yellow-100 text-yellow-600': color === 'yellow'
        })}>
          {icon}
        </div>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="space-y-2">
            <div className="h-8 w-24 bg-muted rounded animate-pulse" />
            <div className="h-4 w-16 bg-muted rounded animate-pulse" />
          </div>
        ) : (
          <div>
            <div className="flex items-center gap-2">
              <div className="text-2xl font-bold">{value}</div>
              {trend && (
                <div className={cn('flex items-center gap-1 text-xs font-semibold', trendColor)}>
                  {trendIcon}
                  <span>{trend.value}</span>
                </div>
              )}
            </div>
            <p className="text-xs text-muted-foreground mt-1">{description}</p>
            {sparklineData && sparklineData.length > 0 && (
              <svg className="w-full h-12 mt-3" viewBox={`0 0 ${sparklineData.length * 10} 40`} preserveAspectRatio="none">
                <path
                  d={`M ${sparklineData.map((v, i) => `${i * 10},${40 - (v / Math.max(...sparklineData)) * 35}`).join(' L ')}`}
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  className="text-primary/60"
                />
                <path
                  d={`M ${sparklineData.map((v, i) => `${i * 10},${40 - (v / Math.max(...sparklineData)) * 35}`).join(' L ')} L ${(sparklineData.length - 1) * 10},40`}
                  fill="url(#gradient)"
                  className="text-primary/10"
                />
                <defs>
                  <linearGradient id="gradient" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stopColor="currentColor" stopOpacity="0.3" />
                    <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
                  </linearGradient>
                </defs>
              </svg>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

interface QuickActionProps {
  title: string
  description: string
  href: string
  icon?: React.ReactNode
  lastUsed?: string
}

export function QuickAction({ title, description, href, icon, lastUsed }: QuickActionProps) {
  return (
    <a
      href={href}
      className="group block p-4 border rounded-lg transition-all duration-200 hover:shadow-xl hover:scale-105 hover:border-primary/50"
    >
      <div className="flex items-start gap-3">
        {icon && (
          <div className="flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center bg-gradient-to-br from-primary/20 to-primary/10 text-primary transition-all duration-200 group-hover:scale-110 group-hover:from-primary/30 group-hover:to-primary/20">
            {icon}
          </div>
        )}
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold mb-1 group-hover:text-primary transition-colors">{title}</h3>
          <p className="text-sm text-muted-foreground">{description}</p>
          {lastUsed && (
            <p className="text-xs text-muted-foreground mt-2">
              Last used: <time dateTime={lastUsed}>{new Date(lastUsed).toLocaleDateString()}</time>
            </p>
          )}
        </div>
      </div>
    </a>
  )
}

interface ActivityItemProps {
  type: 'agent_created' | 'document_uploaded' | 'workflow_run' | 'agent_deleted' | 'settings_changed'
  title: string
  description: string
  timestamp: Date
  user?: {
    name: string
    avatar?: string
  }
}

export function ActivityItem({ type, title, description, timestamp, user }: ActivityItemProps) {
  const typeIcons = {
    agent_created: <Bot className="h-4 w-4 text-green-600" />,
    document_uploaded: <FileText className="h-4 w-4 text-blue-600" />,
    workflow_run: <Zap className="h-4 w-4 text-yellow-600" />,
    agent_deleted: <Bot className="h-4 w-4 text-red-600" />,
    settings_changed: <MessageSquare className="h-4 w-4 text-purple-600" />
  }

  const typeColors = {
    agent_created: 'bg-green-50 border-green-200',
    document_uploaded: 'bg-blue-50 border-blue-200',
    workflow_run: 'bg-yellow-50 border-yellow-200',
    agent_deleted: 'bg-red-50 border-red-200',
    settings_changed: 'bg-purple-50 border-purple-200'
  }

  return (
    <div className={cn('flex items-start gap-3 p-3 rounded-lg border transition-all duration-200 hover:shadow-md', typeColors[type])}>
      <div className="flex-shrink-0 mt-0.5">
        {typeIcons[type]}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <h4 className="font-medium text-sm">{title}</h4>
          <span className="text-xs text-muted-foreground">
            {getRelativeTime(timestamp)}
          </span>
        </div>
        <p className="text-sm text-muted-foreground">{description}</p>
        {user && (
          <div className="flex items-center gap-2 mt-2">
            {user.avatar ? (
              <img src={user.avatar} alt={user.name} className="w-5 h-5 rounded-full" />
            ) : (
              <div className="w-5 h-5 rounded-full bg-primary/10 flex items-center justify-center text-primary text-xs font-medium">
                {user.name.charAt(0).toUpperCase()}
              </div>
            )}
            <span className="text-xs text-muted-foreground">{user.name}</span>
          </div>
        )}
      </div>
    </div>
  )
}

function getRelativeTime(date: Date): string {
  const now = new Date()
  const diffInSeconds = Math.floor((now.getTime() - date.getTime()) / 1000)

  if (diffInSeconds < 60) return 'Just now'
  if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)}m ago`
  if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)}h ago`
  if (diffInSeconds < 604800) return `${Math.floor(diffInSeconds / 86400)}d ago`
  return date.toLocaleDateString()
}
