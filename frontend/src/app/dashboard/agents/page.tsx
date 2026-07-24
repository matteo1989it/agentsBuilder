'use client'

import { useState, useMemo, useEffect, useCallback } from 'react'
import Link from 'next/link'
import { Plus, Search, MoreVertical, Pencil, Trash2, Bot, Loader2, CheckSquare, Square, Grid3X3, List, LayoutGrid, ArrowUp, ArrowDown, FileText, MessageSquare, TrendingUp, Copy, Download, Zap, CalendarDays, Save, BookmarkPlus, X, Filter } from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { format } from 'date-fns'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
  DropdownMenuCheckboxItem,
} from '@/components/ui/dropdown-menu'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { apiClient } from '@/lib/api'
import type { Agent } from '@/types'

type ViewMode = 'grid' | 'list' | 'compact' | 'table'
type SortField = 'name' | 'created' | 'modified' | 'usage' | 'status'
type SortDirection = 'asc' | 'desc'

interface DateRange {
  from: string // ISO date string YYYY-MM-DD
  to: string
}

interface FilterState {
  types: string[]
  status: string[]
  models: string[]
  tags: string[]
  dateRange?: DateRange
}

interface FilterPreset {
  id: string
  name: string
  filters: FilterState
  sortField: SortField
  sortDirection: SortDirection
}

const STORAGE_KEYS = {
  SORT_FIELD: 'agents-sort-field',
  SORT_DIRECTION: 'agents-sort-direction',
  VIEW_MODE: 'agents-view-mode',
  FILTER_PRESETS: 'agents-filter-presets',
}

const DEFAULT_FILTERS: FilterState = {
  types: [],
  status: [],
  models: [],
  tags: [],
}

export default function AgentsPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [viewMode, setViewMode] = useState<ViewMode>('grid')
  const [sortField, setSortField] = useState<SortField>('name')
  const [sortDirection, setSortDirection] = useState<SortDirection>('asc')
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS)
  const [selectedAgents, setSelectedAgents] = useState<Set<string>>(new Set())
  const [filterPresets, setFilterPresets] = useState<FilterPreset[]>([])
  const [showDateRange, setShowDateRange] = useState(false)
  const [presetName, setPresetName] = useState('')
  const [showSavePreset, setShowSavePreset] = useState(false)
  const queryClient = useQueryClient()

  // Load preferences from localStorage on mount
  useEffect(() => {
    if (typeof window === 'undefined') return

    const savedSortField = localStorage.getItem(STORAGE_KEYS.SORT_FIELD) as SortField
    const savedSortDirection = localStorage.getItem(STORAGE_KEYS.SORT_DIRECTION) as SortDirection
    const savedViewMode = localStorage.getItem(STORAGE_KEYS.VIEW_MODE) as ViewMode
    const savedPresets = localStorage.getItem(STORAGE_KEYS.FILTER_PRESETS)

    if (savedSortField) setSortField(savedSortField)
    if (savedSortDirection) setSortDirection(savedSortDirection)
    if (savedViewMode) setViewMode(savedViewMode)
    if (savedPresets) {
      try {
        setFilterPresets(JSON.parse(savedPresets))
      } catch (e) {
        console.error('Failed to parse filter presets', e)
      }
    }
  }, [])

  // Save sort preferences to localStorage
  useEffect(() => {
    if (typeof window === 'undefined') return
    localStorage.setItem(STORAGE_KEYS.SORT_FIELD, sortField)
    localStorage.setItem(STORAGE_KEYS.SORT_DIRECTION, sortDirection)
  }, [sortField, sortDirection])

  // Save view mode to localStorage
  useEffect(() => {
    if (typeof window === 'undefined') return
    localStorage.setItem(STORAGE_KEYS.VIEW_MODE, viewMode)
  }, [viewMode])

  // Save filter presets to localStorage
  const savePresetsToStorage = useCallback((presets: FilterPreset[]) => {
    if (typeof window === 'undefined') return
    localStorage.setItem(STORAGE_KEYS.FILTER_PRESETS, JSON.stringify(presets))
  }, [])

  const handleSavePreset = () => {
    if (!presetName.trim()) return

    const newPreset: FilterPreset = {
      id: Date.now().toString(),
      name: presetName.trim(),
      filters: { ...filters },
      sortField,
      sortDirection,
    }

    const updatedPresets = [...filterPresets, newPreset]
    setFilterPresets(updatedPresets)
    savePresetsToStorage(updatedPresets)
    setPresetName('')
    setShowSavePreset(false)
  }

  const handleLoadPreset = (preset: FilterPreset) => {
    setFilters(preset.filters)
    setSortField(preset.sortField)
    setSortDirection(preset.sortDirection)
    if (preset.filters.dateRange) {
      setShowDateRange(true)
    }
  }

  const handleDeletePreset = (presetId: string) => {
    const updatedPresets = filterPresets.filter(p => p.id !== presetId)
    setFilterPresets(updatedPresets)
    savePresetsToStorage(updatedPresets)
  }

  const clearFilters = () => {
    setFilters(DEFAULT_FILTERS)
    setShowDateRange(false)
  }

  const hasActiveFilters = filters.types.length > 0 ||
    filters.status.length > 0 ||
    filters.models.length > 0 ||
    filters.tags.length > 0 ||
    filters.dateRange !== undefined

  const { data: agents = [], isLoading, error } = useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.getAgents(),
  })

  const deleteAgentMutation = useMutation({
    mutationFn: (agentId: string) => apiClient.deleteAgent(agentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
  })

  const bulkDeleteMutation = useMutation({
    mutationFn: (ids: string[]) => Promise.all(ids.map(id => apiClient.deleteAgent(id))),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
      setSelectedAgents(new Set())
    },
  })

  const filteredAgents = useMemo(() => {
    let result = [...agents]

    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      result = result.filter(agent =>
        agent.name.toLowerCase().includes(query) ||
        agent.system_prompt_template?.toLowerCase().includes(query) ||
        agent.tags?.some((tag: string) => tag.toLowerCase().includes(query))
      )
    }

    if (filters.types.length > 0) {
      result = result.filter(agent => filters.types.includes(agent.type))
    }

    if (filters.status.length > 0) {
      result = result.filter(agent => {
        const isActive = agent.rag_enabled
        const status = isActive ? 'active' : 'inactive'
        return filters.status.includes(status)
      })
    }

    if (filters.models.length > 0) {
      result = result.filter(agent => filters.models.includes(agent.model_config.model))
    }

    if (filters.tags.length > 0) {
      result = result.filter(agent =>
        agent.tags?.some((tag: string) => filters.tags.includes(tag))
      )
    }

    if (filters.dateRange) {
      result = result.filter(agent => {
        const created = new Date(agent.created_at)
        const fromDate = new Date(filters.dateRange!.from)
        const toDate = new Date(filters.dateRange!.to)
        toDate.setHours(23, 59, 59, 999) // Include the entire end day
        return created >= fromDate && created <= toDate
      })
    }

    result.sort((a, b) => {
      let comparison = 0
      switch (sortField) {
        case 'name':
          comparison = a.name.localeCompare(b.name)
          break
        case 'created':
          comparison = new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
          break
        case 'modified':
          comparison = new Date(a.updated_at || a.created_at).getTime() - new Date(b.updated_at || b.created_at).getTime()
          break
        case 'usage':
          comparison = 0 // Would need actual usage data
          break
        case 'status':
          const aActive = a.rag_enabled
          const bActive = b.rag_enabled
          comparison = aActive === bActive ? 0 : aActive ? -1 : 1
          break
      }
      return sortDirection === 'asc' ? comparison : -comparison
    })

    return result
  }, [agents, searchQuery, filters, sortField, sortDirection])

  const allSelected = selectedAgents.size === filteredAgents.length
  const toggleSelectAll = () => {
    if (allSelected) {
      setSelectedAgents(new Set())
    } else {
      setSelectedAgents(new Set(filteredAgents.map(a => a._id)))
    }
  }

  const toggleAgentSelection = (agentId: string) => {
    const newSet = new Set(selectedAgents)
    if (newSet.has(agentId)) {
      newSet.delete(agentId)
    } else {
      newSet.add(agentId)
    }
    setSelectedAgents(newSet)
  }

  const handleBulkDelete = async () => {
    if (confirm(`Are you sure you want to delete ${selectedAgents.size} agents?`)) {
      await bulkDeleteMutation.mutateAsync(Array.from(selectedAgents))
    }
  }

  const handleBulkExport = () => {
    const selectedAgentData = filteredAgents.filter(a => selectedAgents.has(a._id))
    const blob = new Blob([JSON.stringify(selectedAgentData, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `agents-export-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading agents...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-3xl font-bold">Agents</h1>
          <p className="text-muted-foreground mt-2">
            Manage your AI agents ({filteredAgents.length} total)
          </p>
        </div>
        <Link href="/dashboard/agents/new">
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Create Agent
          </Button>
        </Link>
      </div>

      {/* Search, Filters, and Sort */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-4">
          {/* Search */}
          <div className="relative flex-1 min-w-[250px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search agents by name, description, or tags..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>

          {/* Type Filter */}
          <Select value={filters.types[0] || 'all'} onValueChange={(value) => setFilters(f => ({ ...f, types: value === 'all' ? [] : [value] }))}>
            <SelectTrigger className="w-[130px]">
              <SelectValue placeholder="Type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              <SelectItem value="simple">Simple</SelectItem>
              <SelectItem value="workflow">Workflow</SelectItem>
            </SelectContent>
          </Select>

          {/* Status Filter */}
          <Select value={filters.status[0] || 'all'} onValueChange={(value) => setFilters(f => ({ ...f, status: value === 'all' ? [] : [value] }))}>
            <SelectTrigger className="w-[130px]">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="active">Active</SelectItem>
              <SelectItem value="inactive">Inactive</SelectItem>
            </SelectContent>
          </Select>

          {/* Date Range Toggle */}
          <Button
            variant={showDateRange ? 'secondary' : 'outline'}
            size="sm"
            onClick={() => setShowDateRange(!showDateRange)}
            className="gap-2"
          >
            <CalendarDays className="h-4 w-4" />
            Date Range
          </Button>

          {/* Filter Presets */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" size="sm" className="gap-2">
                <Filter className="h-4 w-4" />
                Presets
                {filterPresets.length > 0 && (
                  <Badge variant="secondary" className="ml-1 px-1.5 py-0 text-xs">
                    {filterPresets.length}
                  </Badge>
                )}
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-[200px]">
              {filterPresets.length > 0 ? (
                <>
                  {filterPresets.map((preset) => (
                    <div key={preset.id} className="flex items-center justify-between px-2 py-1.5 hover:bg-muted rounded-sm">
                      <button
                        className="flex-1 text-left text-sm"
                        onClick={() => handleLoadPreset(preset)}
                      >
                        {preset.name}
                      </button>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-6 w-6 p-0 hover:text-destructive"
                        onClick={() => handleDeletePreset(preset.id)}
                      >
                        <X className="h-3 w-3" />
                      </Button>
                    </div>
                  ))}
                  <DropdownMenuSeparator />
                </>
              ) : (
                <div className="px-2 py-2 text-sm text-muted-foreground">
                  No saved presets
                </div>
              )}
              <div className="p-2">
                {showSavePreset ? (
                  <div className="flex gap-2">
                    <Input
                      placeholder="Preset name..."
                      value={presetName}
                      onChange={(e) => setPresetName(e.target.value)}
                      className="h-8 text-sm"
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') handleSavePreset()
                        if (e.key === 'Escape') setShowSavePreset(false)
                      }}
                      autoFocus
                    />
                    <Button size="sm" className="h-8" onClick={handleSavePreset}>
                      <Save className="h-3 w-3" />
                    </Button>
                  </div>
                ) : (
                  <Button
                    variant="outline"
                    size="sm"
                    className="w-full gap-2"
                    onClick={() => setShowSavePreset(true)}
                  >
                    <BookmarkPlus className="h-4 w-4" />
                    Save Current
                  </Button>
                )}
              </div>
            </DropdownMenuContent>
          </DropdownMenu>

          {/* Clear Filters */}
          {hasActiveFilters && (
            <Button
              variant="ghost"
              size="sm"
              onClick={clearFilters}
              className="text-muted-foreground hover:text-foreground"
            >
              <X className="h-4 w-4 mr-1" />
              Clear
            </Button>
          )}

          {/* Sort */}
          <div className="flex items-center gap-2 border-l pl-4">
            <Select value={sortField} onValueChange={(v) => setSortField(v as SortField)}>
              <SelectTrigger className="w-[130px]">
                <SelectValue placeholder="Sort by" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="name">Name</SelectItem>
                <SelectItem value="created">Created</SelectItem>
                <SelectItem value="modified">Modified</SelectItem>
                <SelectItem value="status">Status</SelectItem>
              </SelectContent>
            </Select>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSortDirection(d => d === 'asc' ? 'desc' : 'asc')}
            >
              {sortDirection === 'asc' ? <ArrowUp className="h-4 w-4" /> : <ArrowDown className="h-4 w-4" />}
            </Button>
          </div>

          {/* View Mode */}
          <div className="flex items-center gap-1 border-l pl-4">
            <Button
              variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => setViewMode('grid')}
            >
              <Grid3X3 className="h-4 w-4" />
            </Button>
            <Button
              variant={viewMode === 'list' ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => setViewMode('list')}
            >
              <List className="h-4 w-4" />
            </Button>
            <Button
              variant={viewMode === 'compact' ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => setViewMode('compact')}
            >
              <LayoutGrid className="h-4 w-4" />
            </Button>
            <Button
              variant={viewMode === 'table' ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => setViewMode('table')}
            >
              <LayoutGrid className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Date Range Picker */}
        {showDateRange && (
          <div className="mt-4 pt-4 border-t flex flex-wrap items-center gap-4">
            <span className="text-sm text-muted-foreground">Filter by creation date:</span>
            <div className="flex items-center gap-2">
              <Input
                type="date"
                value={filters.dateRange?.from || ''}
                onChange={(e) => setFilters(f => ({
                  ...f,
                  dateRange: e.target.value ? {
                    from: e.target.value,
                    to: f.dateRange?.to || e.target.value
                  } : undefined
                }))}
                className="w-[160px]"
              />
              <span className="text-muted-foreground">to</span>
              <Input
                type="date"
                value={filters.dateRange?.to || ''}
                onChange={(e) => setFilters(f => ({
                  ...f,
                  dateRange: e.target.value ? {
                    from: f.dateRange?.from || e.target.value,
                    to: e.target.value
                  } : undefined
                }))}
                className="w-[160px]"
              />
            </div>
            {filters.dateRange && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setFilters(f => ({ ...f, dateRange: undefined }))}
              >
                <X className="h-4 w-4" />
              </Button>
            )}
          </div>
        )}
      </Card>

      {/* Bulk Actions */}
      {selectedAgents.size > 0 && (
        <Card className="p-4 bg-primary/10 border-primary/30">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Checkbox
                checked={allSelected}
                onCheckedChange={toggleSelectAll}
                className="h-5 w-5"
              />
              <span className="font-medium">{selectedAgents.size} selected</span>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={handleBulkExport}>
                <Download className="h-4 w-4 mr-2" />
                Export
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={handleBulkDelete}
                disabled={bulkDeleteMutation.isPending}
              >
                {bulkDeleteMutation.isPending ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Trash2 className="h-4 w-4 mr-2" />
                )}
                Delete {selectedAgents.size}
              </Button>
            </div>
          </div>
        </Card>
      )}

      {/* Empty State */}
      {filteredAgents.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Bot className="h-16 w-16 text-muted-foreground/50 mb-4" />
            <h3 className="text-lg font-semibold mb-2">No agents found</h3>
            <p className="text-sm text-muted-foreground text-center max-w-md mb-6">
              {searchQuery ? 'Try adjusting your search or filters' : 'Create your first AI agent to get started'}
            </p>
            {!searchQuery && (
              <Link href="/dashboard/agents/new">
                <Button>
                  <Plus className="h-4 w-4 mr-2" />
                  Create Your First Agent
                </Button>
              </Link>
            )}
          </CardContent>
        </Card>
      ) : (
        <>
          {/* Grid View */}
          {viewMode === 'grid' && (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filteredAgents.map((agent) => (
                <AgentCard
                  key={agent._id}
                  agent={agent}
                  selected={selectedAgents.has(agent._id)}
                  onSelect={() => toggleAgentSelection(agent._id)}
                  onDelete={(id) => deleteAgentMutation.mutate(id)}
                />
              ))}
            </div>
          )}

          {/* List View */}
          {viewMode === 'list' && (
            <div className="space-y-3">
              {filteredAgents.map((agent) => (
                <AgentListItem
                  key={agent._id}
                  agent={agent}
                  selected={selectedAgents.has(agent._id)}
                  onSelect={() => toggleAgentSelection(agent._id)}
                  onDelete={(id) => deleteAgentMutation.mutate(id)}
                />
              ))}
            </div>
          )}

          {/* Compact View */}
          {viewMode === 'compact' && (
            <div className="grid gap-2 md:grid-cols-4 lg:grid-cols-6">
              {filteredAgents.map((agent) => (
                <AgentCompactItem
                  key={agent._id}
                  agent={agent}
                  selected={selectedAgents.has(agent._id)}
                  onSelect={() => toggleAgentSelection(agent._id)}
                  onDelete={(id) => deleteAgentMutation.mutate(id)}
                />
              ))}
            </div>
          )}

          {/* Table View */}
          {viewMode === 'table' && (
            <Card>
              <CardContent className="p-0">
                <table className="w-full">
                  <thead className="border-b">
                    <tr className="bg-muted/50">
                      <th className="p-3 text-left font-medium">
                        <Checkbox
                          checked={allSelected}
                          onCheckedChange={toggleSelectAll}
                          className="h-4 w-4"
                        />
                      </th>
                      <th className="p-3 text-left font-medium">Name</th>
                      <th className="p-3 text-left font-medium">Type</th>
                      <th className="p-3 text-left font-medium">Status</th>
                      <th className="p-3 text-left font-medium">Modified</th>
                      <th className="p-3 text-left font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredAgents.map((agent) => (
                      <AgentTableRow
                        key={agent._id}
                        agent={agent}
                        selected={selectedAgents.has(agent._id)}
                        onSelect={() => toggleAgentSelection(agent._id)}
                        onDelete={(id) => deleteAgentMutation.mutate(id)}
                      />
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>
          )}
        </>
      )}
    </div>
  )
}

interface AgentCardProps {
  agent: Agent
  selected: boolean
  onSelect: () => void
  onDelete: (id: string) => void
}

function AgentCard({ agent, selected, onSelect, onDelete }: AgentCardProps) {
  const [isDeleting, setIsDeleting] = useState(false)

  const handleDelete = async () => {
    if (!confirm(`Delete "${agent.name}"?`)) return
    setIsDeleting(true)
    try {
      await onDelete(agent._id)
    } finally {
      setIsDeleting(false)
    }
  }

  const statusColor = agent.rag_enabled ? 'bg-green-100 text-green-700 border-green-200' : 'bg-gray-100 text-gray-700 border-gray-200'
  const statusBadge = agent.rag_enabled ? 'active' : 'inactive'

  return (
    <Card className={`group hover:shadow-lg transition-all duration-200 hover:scale-[1.02] cursor-pointer ${selected ? 'ring-2 ring-primary' : ''}`}>
      <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-3">
        <div className="flex items-start gap-3 flex-1">
          <Checkbox
            checked={selected}
            onCheckedChange={onSelect}
            className="mt-1 h-4 w-4"
            onClick={(e) => e.stopPropagation()}
          />
          <div className="flex-1 min-w-0">
            <CardTitle className="text-lg font-semibold group-hover:text-primary transition-colors">
              {agent.name}
            </CardTitle>
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              <Badge variant="secondary" className="text-xs">
                {agent.type}
              </Badge>
              <Badge className={`text-xs ${statusColor}`}>
                {statusBadge}
              </Badge>
              {agent.model_config && (
                <Badge variant="outline" className="text-xs">
                  {agent.model_config.model}
                </Badge>
              )}
              {agent.tools && agent.tools.length > 0 && (
                <Badge variant="outline" className="text-xs">
                  {agent.tools.length} tools
                </Badge>
              )}
            </div>
          </div>
        </div>
        <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          <Link href={`/dashboard/agents/${agent._id}`}>
            <Button variant="ghost" size="sm">
              <Pencil className="h-4 w-4" />
            </Button>
          </Link>
          <Button
            variant="ghost"
            size="sm"
            onClick={(e) => { e.stopPropagation(); handleDelete() }}
            disabled={isDeleting}
          >
            {isDeleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm">
                <MoreVertical className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={(e) => e.stopPropagation()}>
                <Copy className="h-4 w-4 mr-2" />
                Duplicate
              </DropdownMenuItem>
              <DropdownMenuItem>
                <Zap className="h-4 w-4 mr-2" />
                Test Agent
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={(e) => { e.stopPropagation(); handleDelete() }} className="text-destructive">
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground line-clamp-2 mb-4">
          {agent.system_prompt_template}
        </p>
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>Last modified: {new Date(agent.updated_at || agent.created_at).toLocaleDateString()}</span>
          <div className="flex items-center gap-2">
            <span className="flex items-center gap-1">
              <MessageSquare className="h-3 w-3" />
              156 convos
            </span>
            <span className="flex items-center gap-1">
              <TrendingUp className="h-3 w-3 text-green-600" />
              +12%
            </span>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function AgentListItem({ agent, selected, onSelect, onDelete }: AgentCardProps) {
  const statusColor = agent.rag_enabled ? 'bg-green-100 text-green-700 border-green-200' : 'bg-gray-100 text-gray-700 border-gray-200'

  return (
    <Card className={`group hover:shadow-md transition-all ${selected ? 'ring-2 ring-primary' : ''}`}>
      <CardContent className="p-4">
        <div className="flex items-center gap-4">
          <Checkbox
            checked={selected}
            onCheckedChange={onSelect}
            onClick={(e) => e.stopPropagation()}
            className="h-4 w-4"
          />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3">
              <h3 className="font-semibold group-hover:text-primary transition-colors">{agent.name}</h3>
              <Badge variant="secondary" className="text-xs">{agent.type}</Badge>
              <Badge className={`text-xs ${statusColor}`}>
                {agent.rag_enabled ? 'Active' : 'Inactive'}
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground line-clamp-1">
              {agent.system_prompt_template}
            </p>
          </div>
          <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <Link href={`/dashboard/agents/${agent._id}`}>
              <Button variant="ghost" size="sm">
                <Pencil className="h-4 w-4" />
              </Button>
            </Link>
            <Button variant="ghost" size="sm" onClick={() => onDelete(agent._id)}>
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function AgentCompactItem({ agent, selected, onSelect, onDelete }: AgentCardProps) {
  return (
    <div className={`p-3 border rounded-lg hover:shadow-md transition-all cursor-pointer group ${selected ? 'ring-2 ring-primary' : ''}`}>
      <div className="flex items-center gap-2">
        <Checkbox
          checked={selected}
          onCheckedChange={onSelect}
          className="h-4 w-4"
          onClick={(e) => e.stopPropagation()}
        />
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between">
            <h4 className="font-medium text-sm truncate group-hover:text-primary transition-colors">{agent.name}</h4>
            <Badge variant="outline" className="text-xs">
              {agent.type}
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground truncate">{agent.model_config?.model || 'Default'}</p>
        </div>
      </div>
    </div>
  )
}

function AgentTableRow({ agent, selected, onSelect, onDelete }: AgentCardProps) {
  const statusColor = agent.rag_enabled ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'
  const modifiedDate = new Date(agent.updated_at || agent.created_at).toLocaleDateString()

  return (
    <tr className={`border-b hover:bg-muted/50 transition-colors ${selected ? 'bg-primary/5' : ''}`}>
      <td className="p-3">
        <Checkbox
          checked={selected}
          onCheckedChange={onSelect}
          className="h-4 w-4"
        />
      </td>
      <td className="p-3 font-medium">{agent.name}</td>
      <td className="p-3">
        <Badge variant="secondary">{agent.type}</Badge>
      </td>
      <td className="p-3">
        <Badge className={statusColor}>{agent.rag_enabled ? 'Active' : 'Inactive'}</Badge>
      </td>
      <td className="p-3 text-sm text-muted-foreground">{modifiedDate}</td>
      <td className="p-3">
        <div className="flex gap-1">
          <Link href={`/dashboard/agents/${agent._id}`}>
            <Button variant="ghost" size="sm">
              <Pencil className="h-4 w-4" />
            </Button>
          </Link>
          <Button variant="ghost" size="sm" onClick={() => onDelete(agent._id)}>
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </td>
    </tr>
  )
}
