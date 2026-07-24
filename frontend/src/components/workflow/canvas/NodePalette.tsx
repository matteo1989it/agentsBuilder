/**
 * Node Palette for Custom Canvas
 * 
 * Provides draggable node types that can be added to the workflow canvas.
 * Integrates with the new node factory system.
 */

import React, { useState, useEffect } from 'react'
import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { 
  Search,
  Play,
  Bot,
  Terminal,
  FileText,
  Share2,
  BarChart,
  Webhook,
  Settings,
  Filter,
  Zap
} from 'lucide-react'
import { apiClient } from '@/lib/api'
import { useAuth } from '@/lib/auth/auth-context'

// Node type interface from backend
interface NodeInfo {
  type: string
  name: string
  description: string
  category: string
  icon?: string
  color?: string
  tags: string[]
  config_schema: Record<string, any>
  input_ports: Array<Record<string, any>>
  output_ports: Array<Record<string, any>>
}

interface NodePaletteProps {
  onAddNode: (nodeType: string, x: number, y: number) => void
  className?: string
}

export const NodePalette: React.FC<NodePaletteProps> = ({
  onAddNode,
  className = ""
}) => {
  const { isAuthenticated, isLoading: isAuthLoading, accessToken } = useAuth()
  const [nodes, setNodes] = useState<NodeInfo[]>([])
  const [filteredNodes, setFilteredNodes] = useState<NodeInfo[]>([])
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedCategory, setSelectedCategory] = useState<string>("all")
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fallbackNodes: NodeInfo[] = [
    {
      type: 'start_trigger',
      name: 'Start',
      description: 'Manually starts workflow execution',
      category: 'trigger',
      icon: 'play',
      color: '#10b981',
      tags: ['manual', 'start', 'trigger'],
      config_schema: {},
      input_ports: [],
      output_ports: [{ name: 'output', type: 'any' }]
    },
    {
      type: 'webhook_trigger',
      name: 'Webhook',
      description: 'Triggers workflow via webhook',
      category: 'trigger',
      icon: 'webhook',
      color: '#3b82f6',
      tags: ['webhook', 'api', 'trigger'],
      config_schema: {},
      input_ports: [{ name: 'webhook_data', type: 'object' }],
      output_ports: [{ name: 'trigger_data', type: 'object' }]
    },
    {
      type: 'agent_action',
      name: 'AI Agent',
      description: 'Executes an AI agent',
      category: 'ai',
      icon: 'bot',
      color: '#8b5cf6',
      tags: ['agent', 'ai', 'llm'],
      config_schema: {},
      input_ports: [{ name: 'message', type: 'string' }],
      output_ports: [{ name: 'response', type: 'string' }]
    },
    {
      type: 'script_execution',
      name: 'Script',
      description: 'Executes local scripts',
      category: 'action',
      icon: 'terminal',
      color: '#ef4444',
      tags: ['script', 'bash', 'node', 'python'],
      config_schema: {},
      input_ports: [{ name: 'input_data', type: 'any' }],
      output_ports: [{ name: 'stdout', type: 'string' }]
    },
    {
      type: 'content_generator',
      name: 'Content Generator',
      description: 'Generates media content using AI',
      category: 'ai',
      icon: 'file-text',
      color: '#f59e0b',
      tags: ['content', 'media', 'generation'],
      config_schema: {},
      input_ports: [{ name: 'prompt', type: 'string' }],
      output_ports: [{ name: 'content', type: 'string' }]
    },
    {
      type: 'social_publisher',
      name: 'Social Publisher',
      description: 'Publishes content to social media',
      category: 'integration',
      icon: 'share-2',
      color: '#06b6d4',
      tags: ['social', 'publish', 'media'],
      config_schema: {},
      input_ports: [{ name: 'content', type: 'string' }],
      output_ports: [{ name: 'result', type: 'object' }]
    },
    {
      type: 'media_analyzer',
      name: 'Media Analyzer',
      description: 'Analyzes media performance',
      category: 'transform',
      icon: 'bar-chart',
      color: '#84cc16',
      tags: ['analytics', 'media'],
      config_schema: {},
      input_ports: [{ name: 'data', type: 'object' }],
      output_ports: [{ name: 'analysis', type: 'object' }]
    }
  ]

  // Category configuration
  const categories = [
    { id: "all", name: "All Nodes", color: "gray" },
    { id: "trigger", name: "Triggers", color: "green" },
    { id: "action", name: "Actions", color: "blue" },
    { id: "control", name: "Control", color: "purple" },
    { id: "transform", name: "Transform", color: "teal" },
    { id: "integration", name: "Integrations", color: "orange" },
    { id: "ai", name: "AI", color: "pink" }
  ]

  // Icon mapping
  const iconMap: Record<string, React.ComponentType<any>> = {
    play: Play,
    bolt: Zap,
    bot: Bot,
    terminal: Terminal,
    "file-text": FileText,
    "share-2": Share2,
    "bar-chart": BarChart,
    webhook: Webhook,
    settings: Settings
  }

  // Load nodes from API
  useEffect(() => {
    if (isAuthLoading) return

    const loadNodes = async () => {
      try {
        setIsLoading(true)
        const response = await apiClient.get('/api/nodes/')
        setNodes((response as any).nodes)
        setFilteredNodes((response as any).nodes)
        setError(null)
      } catch (err) {
        console.error('Failed to load nodes:', err)
        setError('Failed to load node types. Showing local defaults.')
        setNodes(fallbackNodes)
        setFilteredNodes(fallbackNodes)
      } finally {
        setIsLoading(false)
      }
    }

    if (isAuthenticated && accessToken) {
      loadNodes()
    } else {
      setError('Authentication required. Showing local defaults.')
      setNodes(fallbackNodes)
      setFilteredNodes(fallbackNodes)
      setIsLoading(false)
    }
  }, [isAuthenticated, isAuthLoading, accessToken])

  // Filter nodes based on search and category
  useEffect(() => {
    let filtered = nodes

    // Filter by category
    if (selectedCategory !== "all") {
      filtered = filtered.filter(node => node.category === selectedCategory)
    }

    // Filter by search query
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase()
      filtered = filtered.filter(node => 
        node.name.toLowerCase().includes(query) ||
        node.description.toLowerCase().includes(query) ||
        node.tags.some(tag => tag.toLowerCase().includes(query))
      )
    }

    setFilteredNodes(filtered)
  }, [nodes, searchQuery, selectedCategory])

  // Handle node addition
  const handleAddNode = (nodeType: string) => {
    // Add node at center of canvas (position will be determined by canvas)
    onAddNode(nodeType, 400, 300)
  }

  // Get icon for node
  const getNodeIcon = (iconName: string, category?: string) => {
    if (category === 'trigger') {
      return <Zap className="h-4 w-4" />
    }
    const IconComponent = iconMap[iconName] || Settings
    return <IconComponent className="h-4 w-4" />
  }

  // Get color for category
  const getCategoryColor = (category: string) => {
    const cat = categories.find(c => c.id === category)
    return cat?.color || "gray"
  }

  if (isLoading) {
    return (
      <div className={`w-64 border-r bg-muted/30 p-4 ${className}`}>
        <div className="space-y-4">
          <div className="animate-pulse">
            <div className="h-6 bg-muted rounded mb-4"></div>
            <div className="space-y-2">
              {[...Array(8)].map((_, i) => (
                <div key={i} className="h-16 bg-muted rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    )
  }

  if (error && nodes.length === 0) {
    return (
      <div className={`w-64 border-r bg-muted/30 p-4 ${className}`}>
        <div className="text-center space-y-2">
          <p className="text-sm text-destructive">{error}</p>
          <Button size="sm" onClick={() => window.location.reload()}>
            Retry
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className={`w-64 border-r bg-muted/30 p-4 space-y-4 ${className}`}>
      {/* Header */}
      <div>
        <h3 className="font-semibold text-sm mb-3">Node Palette</h3>
        {error && (
          <p className="text-xs text-amber-600 mb-2">{error}</p>
        )}
        
        {/* Search */}
        <div className="relative mb-3">
          <Search className="absolute left-2 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search nodes..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8 h-8 text-xs"
          />
        </div>

        {/* Category Filter */}
        <div className="space-y-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setSelectedCategory("all")}
            className={`w-full justify-start h-6 text-xs ${
              selectedCategory === "all" ? "bg-muted" : ""
            }`}
          >
            <Filter className="h-3 w-3 mr-1" />
            All Categories
          </Button>
          {categories.slice(1).map(category => (
            <Button
              key={category.id}
              variant="ghost"
              size="sm"
              onClick={() => setSelectedCategory(category.id)}
              className={`w-full justify-start h-6 text-xs ${
                selectedCategory === category.id ? "bg-muted" : ""
              }`}
            >
              <div
                className={`w-2 h-2 rounded-full mr-1 bg-${category.color}-500`}
              />
              {category.name}
            </Button>
          ))}
        </div>
      </div>

      {/* Node List */}
      <div className="space-y-2 max-h-[calc(100vh-200px)] overflow-y-auto">
        {filteredNodes.length === 0 ? (
          <p className="text-xs text-muted-foreground text-center py-4">
            No nodes found
          </p>
        ) : (
          filteredNodes.map(node => (
            <Card
              key={node.type}
              className="p-3 cursor-pointer hover:bg-muted/50 transition-colors"
              onClick={() => handleAddNode(node.type)}
            >
                <div className="flex items-start gap-2">
                  <div
                    className={`p-1 rounded bg-${getCategoryColor(node.category)}-100 text-${getCategoryColor(node.category)}-600`}
                  >
                    {getNodeIcon(node.icon || 'settings', node.category)}
                  </div>
                  <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-1 mb-1">
                    <h4 className="text-xs font-medium truncate">
                      {node.name}
                    </h4>
                    {(node.category === 'trigger' || node.category === 'action') && (
                      <Badge variant="secondary" className="text-[10px] px-1 py-0">
                        {node.category === 'trigger' ? 'Trigger' : 'Action'}
                      </Badge>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground line-clamp-2">
                    {node.description}
                  </p>
                  {node.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-1">
                      {node.tags.slice(0, 2).map(tag => (
                        <Badge
                          key={tag}
                          variant="secondary"
                          className="text-xs px-1 py-0"
                        >
                          {tag}
                        </Badge>
                      ))}
                      {node.tags.length > 2 && (
                        <Badge variant="secondary" className="text-xs px-1 py-0">
                          +{node.tags.length - 2}
                        </Badge>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </Card>
          ))
        )}
      </div>

      {/* Footer */}
      <div className="text-xs text-muted-foreground border-t pt-2">
        <p>Click to add nodes</p>
        <p>Double-click canvas to add</p>
      </div>
    </div>
  )
}
