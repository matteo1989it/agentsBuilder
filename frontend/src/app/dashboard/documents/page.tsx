'use client'

import { useState, useRef, useMemo, useCallback } from 'react'
import {
  Upload,
  FileText,
  Trash2,
  Search,
  Loader2,
  Folder,
  FolderPlus,
  Star,
  Clock,
  ChevronRight,
  ChevronDown,
  MoreHorizontal,
  Tag,
  X,
  Check,
  FolderOpen,
  Home,
  CloudUpload,
} from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Separator } from '@/components/ui/separator'
import { Progress } from '@/components/ui/progress'
import { cn } from '@/lib/utils'
import { apiClient } from '@/lib/api'
import type { Document, Folder as FolderType, DocumentTag } from '@/types'

// Preset tag colors
const TAG_COLORS = [
  '#ef4444', // red
  '#f97316', // orange
  '#eab308', // yellow
  '#22c55e', // green
  '#14b8a6', // teal
  '#3b82f6', // blue
  '#8b5cf6', // purple
  '#ec4899', // pink
  '#6b7280', // gray
]

// Preset folder colors
const FOLDER_COLORS = [
  '#3b82f6', // blue
  '#22c55e', // green
  '#f97316', // orange
  '#8b5cf6', // purple
  '#ec4899', // pink
  '#6b7280', // gray
]

type ViewMode = 'all' | 'favorites' | 'recent' | 'folder'

interface UploadItem {
  id: string
  file: File
  progress: number
  status: 'pending' | 'uploading' | 'done' | 'error'
  error?: string
}

const ACCEPTED_TYPES = ['.pdf', '.docx', '.txt', '.xlsx', '.csv']
const ACCEPTED_MIME_TYPES = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'text/plain',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'text/csv',
]

export default function DocumentsPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [viewMode, setViewMode] = useState<ViewMode>('all')
  const [currentFolderId, setCurrentFolderId] = useState<string | null>(null)
  const [selectedDocIds, setSelectedDocIds] = useState<Set<string>>(new Set())
  const [isUploadOpen, setIsUploadOpen] = useState(false)
  const [isNewFolderOpen, setIsNewFolderOpen] = useState(false)
  const [isTagDialogOpen, setIsTagDialogOpen] = useState(false)
  const [isMoveDialogOpen, setIsMoveDialogOpen] = useState(false)
  const [selectedAgentId, setSelectedAgentId] = useState<string>('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [newFolderName, setNewFolderName] = useState('')
  const [newFolderColor, setNewFolderColor] = useState(FOLDER_COLORS[0])
  const [newTagName, setNewTagName] = useState('')
  const [newTagColor, setNewTagColor] = useState(TAG_COLORS[0])
  const [expandedFolders, setExpandedFolders] = useState<Set<string>>(new Set())
  const [isDragOver, setIsDragOver] = useState(false)
  const [uploadQueue, setUploadQueue] = useState<UploadItem[]>([])
  const [isMultiUploadOpen, setIsMultiUploadOpen] = useState(false)
  const [multiUploadAgentId, setMultiUploadAgentId] = useState<string>('')
  const fileInputRef = useRef<HTMLInputElement>(null)
  const queryClient = useQueryClient()
  const dragCounterRef = useRef(0)

  // Fetch documents
  const { data: documents = [], isLoading: docsLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: () => apiClient.getDocuments(),
  })

  // Fetch folders
  const { data: folders = [], isLoading: foldersLoading } = useQuery({
    queryKey: ['folders'],
    queryFn: () => apiClient.getAllFolders(),
  })

  // Fetch folder path (breadcrumb)
  const { data: folderPath = [] } = useQuery({
    queryKey: ['folder-path', currentFolderId],
    queryFn: () => currentFolderId ? apiClient.getFolderPath(currentFolderId) : Promise.resolve([]),
    enabled: !!currentFolderId,
  })

  // Fetch agents for upload dialog
  const { data: agents = [] } = useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.getAgents(),
  })

  // Upload mutation
  const uploadMutation = useMutation({
    mutationFn: ({ agentId, file }: { agentId: string; file: File }) =>
      apiClient.uploadDocument(agentId, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      setIsUploadOpen(false)
      setSelectedFile(null)
      setSelectedAgentId('')
    },
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteDocument(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      setSelectedDocIds(new Set())
    },
  })

  // Toggle favorite mutation
  const favoriteMutation = useMutation({
    mutationFn: (id: string) => apiClient.toggleDocumentFavorite(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })

  // Create folder mutation
  const createFolderMutation = useMutation({
    mutationFn: (data: { name: string; color: string; parent_id?: string | null }) =>
      apiClient.createFolder(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['folders'] })
      setIsNewFolderOpen(false)
      setNewFolderName('')
    },
  })

  // Delete folder mutation
  const deleteFolderMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteFolder(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['folders'] })
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      if (currentFolderId) setCurrentFolderId(null)
    },
  })

  // Move documents mutation
  const moveDocsMutation = useMutation({
    mutationFn: ({ docIds, folderId }: { docIds: string[]; folderId: string | null }) =>
      apiClient.moveDocuments(docIds, folderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      queryClient.invalidateQueries({ queryKey: ['folders'] })
      setSelectedDocIds(new Set())
      setIsMoveDialogOpen(false)
    },
  })

  // Bulk tag mutation
  const bulkTagMutation = useMutation({
    mutationFn: ({ docIds, tags, mode }: { docIds: string[]; tags: DocumentTag[]; mode: 'add' | 'replace' | 'remove' }) =>
      apiClient.bulkTagDocuments(docIds, tags, mode),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      setSelectedDocIds(new Set())
      setIsTagDialogOpen(false)
    },
  })

  // Build folder tree
  const folderTree = useMemo(() => {
    const rootFolders = folders.filter(f => !f.parent_id)
    const getChildren = (parentId: string): FolderType[] =>
      folders.filter(f => f.parent_id === parentId)
    return { rootFolders, getChildren }
  }, [folders])

  // Filter documents based on view mode and search
  const filteredDocuments = useMemo(() => {
    let docs = documents

    // Filter by view mode
    if (viewMode === 'favorites') {
      docs = docs.filter(d => d.is_favorite)
    } else if (viewMode === 'folder') {
      docs = docs.filter(d => d.folder_id === currentFolderId)
    }
    // 'all' and 'recent' show all documents

    // Filter by search
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      docs = docs.filter(d =>
        d.filename.toLowerCase().includes(query) ||
        d.tags?.some(t => t.name.toLowerCase().includes(query))
      )
    }

    // Sort by date (recent first)
    return [...docs].sort((a, b) =>
      new Date(b.uploaded_at).getTime() - new Date(a.uploaded_at).getTime()
    )
  }, [documents, viewMode, currentFolderId, searchQuery])

  // Get all unique tags
  const allTags = useMemo(() => {
    const tagMap = new Map<string, DocumentTag>()
    documents.forEach(doc => {
      doc.tags?.forEach(tag => {
        if (!tagMap.has(tag.name)) {
          tagMap.set(tag.name, tag)
        }
      })
    })
    return Array.from(tagMap.values())
  }, [documents])

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0])
      setIsUploadOpen(true)
    }
  }

  const handleUpload = async () => {
    if (!selectedFile || !selectedAgentId) return
    await uploadMutation.mutateAsync({ agentId: selectedAgentId, file: selectedFile })
  }

  const handleCreateFolder = async () => {
    if (!newFolderName.trim()) return
    await createFolderMutation.mutateAsync({
      name: newFolderName.trim(),
      color: newFolderColor,
      parent_id: currentFolderId,
    })
  }

  const handleAddTag = async () => {
    if (!newTagName.trim() || selectedDocIds.size === 0) return
    await bulkTagMutation.mutateAsync({
      docIds: Array.from(selectedDocIds),
      tags: [{ name: newTagName.trim(), color: newTagColor }],
      mode: 'add',
    })
    setNewTagName('')
  }

  const handleMoveToFolder = async (folderId: string | null) => {
    if (selectedDocIds.size === 0) return
    await moveDocsMutation.mutateAsync({
      docIds: Array.from(selectedDocIds),
      folderId,
    })
  }

  const handleBulkDelete = async () => {
    if (selectedDocIds.size === 0) return
    if (!confirm(`Delete ${selectedDocIds.size} document(s)?`)) return

    for (const id of selectedDocIds) {
      await deleteMutation.mutateAsync(id)
    }
  }

  // Drag and drop handlers
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    dragCounterRef.current++
    if (e.dataTransfer.types.includes('Files')) {
      setIsDragOver(true)
    }
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    dragCounterRef.current--
    if (dragCounterRef.current === 0) {
      setIsDragOver(false)
    }
  }, [])

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragOver(false)
    dragCounterRef.current = 0

    const files = Array.from(e.dataTransfer.files).filter(f => {
      const ext = '.' + f.name.split('.').pop()?.toLowerCase()
      return ACCEPTED_TYPES.includes(ext) || ACCEPTED_MIME_TYPES.includes(f.type)
    })

    if (files.length === 0) return

    if (files.length === 1) {
      // Single file: use existing dialog
      setSelectedFile(files[0])
      setIsUploadOpen(true)
    } else {
      // Multi-file: use multi-upload dialog
      const items: UploadItem[] = files.map(f => ({
        id: Math.random().toString(36).slice(2),
        file: f,
        progress: 0,
        status: 'pending',
      }))
      setUploadQueue(items)
      setIsMultiUploadOpen(true)
    }
  }, [])

  // Also allow multi-file from file input
  const handleMultiFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return
    const files = Array.from(e.target.files)

    if (files.length === 1) {
      setSelectedFile(files[0])
      setIsUploadOpen(true)
    } else {
      const items: UploadItem[] = files.map(f => ({
        id: Math.random().toString(36).slice(2),
        file: f,
        progress: 0,
        status: 'pending',
      }))
      setUploadQueue(items)
      setIsMultiUploadOpen(true)
    }
    // Reset so the same files can be re-selected
    e.target.value = ''
  }

  // Upload all files in the queue
  const handleMultiUpload = async () => {
    if (!multiUploadAgentId || uploadQueue.length === 0) return

    for (let i = 0; i < uploadQueue.length; i++) {
      const item = uploadQueue[i]
      if (item.status !== 'pending') continue

      // Mark as uploading
      setUploadQueue(prev => prev.map(u =>
        u.id === item.id ? { ...u, status: 'uploading', progress: 10 } : u
      ))

      try {
        // Simulate progress steps
        setUploadQueue(prev => prev.map(u =>
          u.id === item.id ? { ...u, progress: 40 } : u
        ))

        await apiClient.uploadDocument(multiUploadAgentId, item.file)

        setUploadQueue(prev => prev.map(u =>
          u.id === item.id ? { ...u, status: 'done', progress: 100 } : u
        ))
      } catch (err) {
        setUploadQueue(prev => prev.map(u =>
          u.id === item.id ? { ...u, status: 'error', error: 'Upload failed', progress: 0 } : u
        ))
      }
    }

    queryClient.invalidateQueries({ queryKey: ['documents'] })
  }

  const removeFromQueue = (id: string) => {
    setUploadQueue(prev => prev.filter(u => u.id !== id))
  }

  const allUploadsComplete = uploadQueue.length > 0 && uploadQueue.every(u => u.status === 'done' || u.status === 'error')

  const toggleDocSelection = (id: string) => {
    const newSet = new Set(selectedDocIds)
    if (newSet.has(id)) {
      newSet.delete(id)
    } else {
      newSet.add(id)
    }
    setSelectedDocIds(newSet)
  }

  const selectAll = () => {
    if (selectedDocIds.size === filteredDocuments.length) {
      setSelectedDocIds(new Set())
    } else {
      setSelectedDocIds(new Set(filteredDocuments.map(d => d._id)))
    }
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  const isLoading = docsLoading || foldersLoading

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading documents...</p>
        </div>
      </div>
    )
  }

  return (
    <div
      className="flex h-[calc(100vh-8rem)] relative"
      onDragEnter={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDragOver={handleDragOver}
      onDrop={handleDrop}
    >
      {/* Drag overlay */}
      {isDragOver && (
        <div className="absolute inset-0 z-50 bg-background/80 backdrop-blur-sm flex items-center justify-center">
          <div className="border-2 border-dashed border-primary rounded-xl p-12 text-center">
            <CloudUpload className="h-16 w-16 text-primary mx-auto mb-4" />
            <h3 className="text-lg font-semibold mb-1">Drop files to upload</h3>
            <p className="text-sm text-muted-foreground">
              PDF, DOCX, TXT, XLSX, CSV files accepted
            </p>
          </div>
        </div>
      )}
      {/* Hidden file input (supports multi-select) */}
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.docx,.txt,.xlsx,.csv"
        multiple
        className="hidden"
        onChange={handleMultiFileSelect}
      />

      {/* Sidebar */}
      <div className="w-64 border-r bg-muted/30 flex flex-col">
        <div className="p-4 border-b">
          <Button
            className="w-full"
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload className="h-4 w-4 mr-2" />
            Upload
          </Button>
        </div>

        <ScrollArea className="flex-1">
          <div className="p-2 space-y-1">
            {/* Quick Access */}
            <button
              onClick={() => { setViewMode('all'); setCurrentFolderId(null) }}
              className={cn(
                'w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm hover:bg-accent',
                viewMode === 'all' && !currentFolderId && 'bg-accent'
              )}
            >
              <FileText className="h-4 w-4" />
              All Documents
              <span className="ml-auto text-xs text-muted-foreground">
                {documents.length}
              </span>
            </button>

            <button
              onClick={() => { setViewMode('favorites'); setCurrentFolderId(null) }}
              className={cn(
                'w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm hover:bg-accent',
                viewMode === 'favorites' && 'bg-accent'
              )}
            >
              <Star className="h-4 w-4" />
              Favorites
              <span className="ml-auto text-xs text-muted-foreground">
                {documents.filter(d => d.is_favorite).length}
              </span>
            </button>

            <button
              onClick={() => { setViewMode('recent'); setCurrentFolderId(null) }}
              className={cn(
                'w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm hover:bg-accent',
                viewMode === 'recent' && 'bg-accent'
              )}
            >
              <Clock className="h-4 w-4" />
              Recent
            </button>

            <Separator className="my-2" />

            {/* Folders */}
            <div className="flex items-center justify-between px-3 py-1">
              <span className="text-xs font-medium text-muted-foreground uppercase">
                Folders
              </span>
              <Button
                variant="ghost"
                size="icon"
                className="h-5 w-5"
                onClick={() => setIsNewFolderOpen(true)}
              >
                <FolderPlus className="h-3 w-3" />
              </Button>
            </div>

            {/* Folder Tree */}
            {folderTree.rootFolders.map(folder => (
              <FolderItem
                key={folder._id}
                folder={folder}
                level={0}
                isSelected={currentFolderId === folder._id}
                isExpanded={expandedFolders.has(folder._id)}
                onSelect={() => {
                  setViewMode('folder')
                  setCurrentFolderId(folder._id)
                }}
                onToggleExpand={() => {
                  const newSet = new Set(expandedFolders)
                  if (newSet.has(folder._id)) {
                    newSet.delete(folder._id)
                  } else {
                    newSet.add(folder._id)
                  }
                  setExpandedFolders(newSet)
                }}
                onDelete={() => deleteFolderMutation.mutate(folder._id)}
                getChildren={folderTree.getChildren}
                expandedFolders={expandedFolders}
                setExpandedFolders={setExpandedFolders}
                currentFolderId={currentFolderId}
                setCurrentFolderId={setCurrentFolderId}
                setViewMode={setViewMode}
              />
            ))}

            {folders.length === 0 && (
              <p className="px-3 py-2 text-xs text-muted-foreground">
                No folders yet
              </p>
            )}

            <Separator className="my-2" />

            {/* Tags */}
            <div className="px-3 py-1">
              <span className="text-xs font-medium text-muted-foreground uppercase">
                Tags
              </span>
            </div>
            <div className="px-3 py-1 flex flex-wrap gap-1">
              {allTags.map(tag => (
                <Badge
                  key={tag.name}
                  variant="outline"
                  className="text-xs cursor-pointer hover:bg-accent"
                  style={{ borderColor: tag.color, color: tag.color }}
                  onClick={() => setSearchQuery(tag.name)}
                >
                  {tag.name}
                </Badge>
              ))}
              {allTags.length === 0 && (
                <p className="text-xs text-muted-foreground">No tags yet</p>
              )}
            </div>
          </div>
        </ScrollArea>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="p-4 border-b flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            {/* Breadcrumb */}
            {viewMode === 'folder' && currentFolderId ? (
              <div className="flex items-center gap-1 text-sm">
                <button
                  onClick={() => { setViewMode('all'); setCurrentFolderId(null) }}
                  className="text-muted-foreground hover:text-foreground"
                >
                  <Home className="h-4 w-4" />
                </button>
                {folderPath.map((folder, index) => (
                  <span key={folder._id} className="flex items-center gap-1">
                    <ChevronRight className="h-4 w-4 text-muted-foreground" />
                    <button
                      onClick={() => setCurrentFolderId(folder._id)}
                      className={cn(
                        'hover:text-foreground',
                        index === folderPath.length - 1
                          ? 'font-medium'
                          : 'text-muted-foreground'
                      )}
                    >
                      {folder.name}
                    </button>
                  </span>
                ))}
              </div>
            ) : (
              <h2 className="text-lg font-semibold">
                {viewMode === 'all' && 'All Documents'}
                {viewMode === 'favorites' && 'Favorites'}
                {viewMode === 'recent' && 'Recent'}
              </h2>
            )}
          </div>

          <div className="flex items-center gap-2">
            {/* Search */}
            <div className="relative w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search documents..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
              />
            </div>

            {/* Bulk Actions */}
            {selectedDocIds.size > 0 && (
              <div className="flex items-center gap-2 border-l pl-2">
                <span className="text-sm text-muted-foreground">
                  {selectedDocIds.size} selected
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setIsMoveDialogOpen(true)}
                >
                  Move
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setIsTagDialogOpen(true)}
                >
                  <Tag className="h-4 w-4 mr-1" />
                  Tag
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleBulkDelete}
                  className="text-destructive"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            )}
          </div>
        </div>

        {/* Documents List */}
        <ScrollArea className="flex-1">
          <div className="p-4">
            {filteredDocuments.length === 0 ? (
              <Card
                className="border-2 border-dashed cursor-pointer hover:border-primary/50 transition-colors"
                onClick={() => !searchQuery && fileInputRef.current?.click()}
              >
                <CardContent className="flex flex-col items-center justify-center py-16">
                  <CloudUpload className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-semibold mb-2">
                    {searchQuery ? 'No matching documents' : 'No documents yet'}
                  </h3>
                  <p className="text-sm text-muted-foreground mb-6 text-center max-w-md">
                    {searchQuery
                      ? 'Try a different search term'
                      : 'Drag & drop files here, or click to upload'}
                  </p>
                  {!searchQuery && (
                    <Button onClick={(e) => { e.stopPropagation(); fileInputRef.current?.click() }}>
                      <Upload className="h-4 w-4 mr-2" />
                      Upload Document
                    </Button>
                  )}
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-1">
                {/* Select All Header */}
                <div className="flex items-center gap-3 px-3 py-2 text-xs text-muted-foreground font-medium">
                  <Checkbox
                    checked={selectedDocIds.size === filteredDocuments.length && filteredDocuments.length > 0}
                    onCheckedChange={selectAll}
                  />
                  <span className="w-8" />
                  <span className="flex-1">Name</span>
                  <span className="w-20">Size</span>
                  <span className="w-24">Modified</span>
                  <span className="w-8" />
                </div>

                {/* Document Rows */}
                {filteredDocuments.map(doc => (
                  <DocumentRow
                    key={doc._id}
                    document={doc}
                    isSelected={selectedDocIds.has(doc._id)}
                    onSelect={() => toggleDocSelection(doc._id)}
                    onDelete={() => deleteMutation.mutate(doc._id)}
                    onToggleFavorite={() => favoriteMutation.mutate(doc._id)}
                  />
                ))}
              </div>
            )}
          </div>
        </ScrollArea>
      </div>

      {/* Upload Dialog */}
      <Dialog open={isUploadOpen} onOpenChange={setIsUploadOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Upload Document</DialogTitle>
            <DialogDescription>
              Upload a document to use in your agent's knowledge base
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            {selectedFile && (
              <div className="p-3 bg-muted rounded-md">
                <div className="flex items-center gap-2">
                  <FileText className="h-5 w-5 text-muted-foreground" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{selectedFile.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {formatFileSize(selectedFile.size)}
                    </p>
                  </div>
                </div>
              </div>
            )}
            <div className="space-y-2">
              <Label>Assign to Agent</Label>
              <Select value={selectedAgentId} onValueChange={setSelectedAgentId}>
                <SelectTrigger>
                  <SelectValue placeholder="Select an agent..." />
                </SelectTrigger>
                <SelectContent>
                  {agents.map(agent => (
                    <SelectItem key={agent._id} value={agent._id}>
                      {agent.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsUploadOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleUpload}
              disabled={!selectedAgentId || uploadMutation.isPending}
            >
              {uploadMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Uploading...
                </>
              ) : (
                'Upload'
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* New Folder Dialog */}
      <Dialog open={isNewFolderOpen} onOpenChange={setIsNewFolderOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create Folder</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Folder Name</Label>
              <Input
                value={newFolderName}
                onChange={e => setNewFolderName(e.target.value)}
                placeholder="Enter folder name..."
              />
            </div>
            <div className="space-y-2">
              <Label>Color</Label>
              <div className="flex gap-2">
                {FOLDER_COLORS.map(color => (
                  <button
                    key={color}
                    onClick={() => setNewFolderColor(color)}
                    className={cn(
                      'w-8 h-8 rounded-full border-2',
                      newFolderColor === color ? 'border-foreground' : 'border-transparent'
                    )}
                    style={{ backgroundColor: color }}
                  />
                ))}
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsNewFolderOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreateFolder}
              disabled={!newFolderName.trim() || createFolderMutation.isPending}
            >
              Create
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Tag Dialog */}
      <Dialog open={isTagDialogOpen} onOpenChange={setIsTagDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Tag</DialogTitle>
            <DialogDescription>
              Add a tag to {selectedDocIds.size} selected document(s)
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Tag Name</Label>
              <Input
                value={newTagName}
                onChange={e => setNewTagName(e.target.value)}
                placeholder="Enter tag name..."
              />
            </div>
            <div className="space-y-2">
              <Label>Color</Label>
              <div className="flex gap-2 flex-wrap">
                {TAG_COLORS.map(color => (
                  <button
                    key={color}
                    onClick={() => setNewTagColor(color)}
                    className={cn(
                      'w-6 h-6 rounded-full border-2',
                      newTagColor === color ? 'border-foreground' : 'border-transparent'
                    )}
                    style={{ backgroundColor: color }}
                  />
                ))}
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsTagDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleAddTag}
              disabled={!newTagName.trim() || bulkTagMutation.isPending}
            >
              Add Tag
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Move Dialog */}
      <Dialog open={isMoveDialogOpen} onOpenChange={setIsMoveDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Move Documents</DialogTitle>
            <DialogDescription>
              Move {selectedDocIds.size} document(s) to a folder
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2 max-h-64 overflow-auto">
            <button
              onClick={() => handleMoveToFolder(null)}
              className="w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm hover:bg-accent text-left"
            >
              <Home className="h-4 w-4" />
              Root (No Folder)
            </button>
            {folders.map(folder => (
              <button
                key={folder._id}
                onClick={() => handleMoveToFolder(folder._id)}
                className="w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm hover:bg-accent text-left"
              >
                <Folder className="h-4 w-4" style={{ color: folder.color }} />
                {folder.name}
              </button>
            ))}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsMoveDialogOpen(false)}>
              Cancel
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Multi-file Upload Dialog */}
      <Dialog open={isMultiUploadOpen} onOpenChange={(open) => {
        if (!open && !uploadQueue.some(u => u.status === 'uploading')) {
          setIsMultiUploadOpen(false)
          setUploadQueue([])
          setMultiUploadAgentId('')
        }
      }}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Upload {uploadQueue.length} Files</DialogTitle>
            <DialogDescription>
              Select an agent and upload all files
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Assign to Agent</Label>
              <Select value={multiUploadAgentId} onValueChange={setMultiUploadAgentId}>
                <SelectTrigger>
                  <SelectValue placeholder="Select an agent..." />
                </SelectTrigger>
                <SelectContent>
                  {agents.map(agent => (
                    <SelectItem key={agent._id} value={agent._id}>
                      {agent.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2 max-h-60 overflow-auto">
              {uploadQueue.map(item => (
                <div key={item.id} className="flex items-center gap-3 p-2 bg-muted/50 rounded-md">
                  <FileText className="h-4 w-4 text-muted-foreground shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm truncate">{item.file.name}</p>
                    <div className="flex items-center gap-2 mt-1">
                      <Progress value={item.progress} className="h-1.5 flex-1" />
                      <span className="text-xs text-muted-foreground w-16 text-right">
                        {item.status === 'done' ? (
                          <span className="text-green-500">Done</span>
                        ) : item.status === 'error' ? (
                          <span className="text-destructive">Failed</span>
                        ) : item.status === 'uploading' ? (
                          `${item.progress}%`
                        ) : (
                          formatFileSize(item.file.size)
                        )}
                      </span>
                    </div>
                  </div>
                  {item.status === 'pending' && (
                    <button
                      onClick={() => removeFromQueue(item.id)}
                      className="p-1 hover:bg-muted rounded shrink-0"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  )}
                  {item.status === 'done' && (
                    <Check className="h-4 w-4 text-green-500 shrink-0" />
                  )}
                </div>
              ))}
            </div>
          </div>
          <DialogFooter>
            {allUploadsComplete ? (
              <Button onClick={() => {
                setIsMultiUploadOpen(false)
                setUploadQueue([])
                setMultiUploadAgentId('')
              }}>
                Close
              </Button>
            ) : (
              <>
                <Button
                  variant="outline"
                  onClick={() => {
                    setIsMultiUploadOpen(false)
                    setUploadQueue([])
                    setMultiUploadAgentId('')
                  }}
                  disabled={uploadQueue.some(u => u.status === 'uploading')}
                >
                  Cancel
                </Button>
                <Button
                  onClick={handleMultiUpload}
                  disabled={!multiUploadAgentId || uploadQueue.some(u => u.status === 'uploading')}
                >
                  {uploadQueue.some(u => u.status === 'uploading') ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Uploading...
                    </>
                  ) : (
                    <>Upload All</>
                  )}
                </Button>
              </>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

// Folder Item Component
function FolderItem({
  folder,
  level,
  isSelected,
  isExpanded,
  onSelect,
  onToggleExpand,
  onDelete,
  getChildren,
  expandedFolders,
  setExpandedFolders,
  currentFolderId,
  setCurrentFolderId,
  setViewMode,
}: {
  folder: FolderType
  level: number
  isSelected: boolean
  isExpanded: boolean
  onSelect: () => void
  onToggleExpand: () => void
  onDelete: () => void
  getChildren: (parentId: string) => FolderType[]
  expandedFolders: Set<string>
  setExpandedFolders: (set: Set<string>) => void
  currentFolderId: string | null
  setCurrentFolderId: (id: string | null) => void
  setViewMode: (mode: ViewMode) => void
}) {
  const children = getChildren(folder._id)
  const hasChildren = children.length > 0

  return (
    <>
      <div
        className={cn(
          'group flex items-center gap-1 px-2 py-1.5 rounded-md text-sm hover:bg-accent cursor-pointer',
          isSelected && 'bg-accent'
        )}
        style={{ paddingLeft: `${8 + level * 12}px` }}
      >
        {hasChildren ? (
          <button
            onClick={(e) => { e.stopPropagation(); onToggleExpand() }}
            className="p-0.5 hover:bg-muted rounded"
          >
            {isExpanded ? (
              <ChevronDown className="h-3 w-3" />
            ) : (
              <ChevronRight className="h-3 w-3" />
            )}
          </button>
        ) : (
          <span className="w-4" />
        )}
        <button onClick={onSelect} className="flex items-center gap-2 flex-1 min-w-0">
          {isExpanded || isSelected ? (
            <FolderOpen className="h-4 w-4 shrink-0" style={{ color: folder.color }} />
          ) : (
            <Folder className="h-4 w-4 shrink-0" style={{ color: folder.color }} />
          )}
          <span className="truncate">{folder.name}</span>
          <span className="text-xs text-muted-foreground ml-auto">
            {folder.document_count}
          </span>
        </button>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button className="p-1 opacity-0 group-hover:opacity-100 hover:bg-muted rounded">
              <MoreHorizontal className="h-3 w-3" />
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem
              onClick={() => {
                if (confirm(`Delete folder "${folder.name}"? Documents will be moved to root.`)) {
                  onDelete()
                }
              }}
              className="text-destructive"
            >
              <Trash2 className="h-4 w-4 mr-2" />
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      {isExpanded && hasChildren && children.map(child => (
        <FolderItem
          key={child._id}
          folder={child}
          level={level + 1}
          isSelected={currentFolderId === child._id}
          isExpanded={expandedFolders.has(child._id)}
          onSelect={() => {
            setViewMode('folder')
            setCurrentFolderId(child._id)
          }}
          onToggleExpand={() => {
            const newSet = new Set(expandedFolders)
            if (newSet.has(child._id)) {
              newSet.delete(child._id)
            } else {
              newSet.add(child._id)
            }
            setExpandedFolders(newSet)
          }}
          onDelete={() => onDelete()}
          getChildren={getChildren}
          expandedFolders={expandedFolders}
          setExpandedFolders={setExpandedFolders}
          currentFolderId={currentFolderId}
          setCurrentFolderId={setCurrentFolderId}
          setViewMode={setViewMode}
        />
      ))}
    </>
  )
}

// Document Row Component
function DocumentRow({
  document,
  isSelected,
  onSelect,
  onDelete,
  onToggleFavorite,
}: {
  document: Document
  isSelected: boolean
  onSelect: () => void
  onDelete: () => void
  onToggleFavorite: () => void
}) {
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  return (
    <div
      className={cn(
        'flex items-center gap-3 px-3 py-2 rounded-md hover:bg-accent/50 group',
        isSelected && 'bg-accent'
      )}
    >
      <Checkbox checked={isSelected} onCheckedChange={onSelect} />
      <button
        onClick={onToggleFavorite}
        className="p-1 hover:bg-muted rounded"
      >
        <Star
          className={cn(
            'h-4 w-4',
            document.is_favorite
              ? 'fill-yellow-400 text-yellow-400'
              : 'text-muted-foreground'
          )}
        />
      </button>
      <div className="flex-1 min-w-0 flex items-center gap-2">
        <FileText className="h-4 w-4 text-muted-foreground shrink-0" />
        <span className="truncate">{document.filename}</span>
        <Badge variant="outline" className="text-[10px] shrink-0">
          {document.file_type.toUpperCase()}
        </Badge>
        {document.tags?.map(tag => (
          <Badge
            key={tag.name}
            variant="outline"
            className="text-[10px]"
            style={{ borderColor: tag.color, color: tag.color }}
          >
            {tag.name}
          </Badge>
        ))}
      </div>
      <span className="w-20 text-sm text-muted-foreground">
        {formatFileSize(document.size_bytes)}
      </span>
      <span className="w-24 text-sm text-muted-foreground">
        {new Date(document.uploaded_at).toLocaleDateString()}
      </span>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button className="p-1 opacity-0 group-hover:opacity-100 hover:bg-muted rounded">
            <MoreHorizontal className="h-4 w-4" />
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem onClick={onToggleFavorite}>
            <Star className="h-4 w-4 mr-2" />
            {document.is_favorite ? 'Remove from favorites' : 'Add to favorites'}
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            onClick={() => {
              if (confirm(`Delete "${document.filename}"?`)) onDelete()
            }}
            className="text-destructive"
          >
            <Trash2 className="h-4 w-4 mr-2" />
            Delete
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  )
}
