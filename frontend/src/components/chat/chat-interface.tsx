'use client'

/**
 * Enhanced Chat interface component for real-time agent conversations.
 *
 * Features:
 * - Real-time message streaming via WebSocket
 * - Markdown rendering with GFM support
 * - Code block syntax highlighting
 * - Copy message/code buttons
 * - Stop generation button
 * - Conversation history sidebar with API integration
 * - Message feedback (thumbs up/down)
 * - Rename/delete conversations
 * - Regenerate responses
 * - Mobile-optimized with swipe gestures
 * - Responsive design with overlay sidebar on mobile
 */

import { useState, useEffect, useRef, useCallback, forwardRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion, AnimatePresence, useMotionValue, useTransform, PanInfo } from 'framer-motion'
import {
  Send,
  Loader2,
  Bot,
  User,
  WifiOff,
  Wifi,
  Copy,
  Check,
  Square,
  RefreshCw,
  MessageSquare,
  Plus,
  Trash2,
  ChevronLeft,
  ChevronRight,
  MoreVertical,
  Pencil,
  ThumbsUp,
  ThumbsDown,
  Archive,
  Search,
  Menu,
  X,
  Download,
  Sparkles,
} from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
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
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { useWebSocket, ChatMessage as WSMessage } from '@/lib/websocket/use-websocket'
import { apiClient } from '@/lib/api'
import { cn } from '@/lib/utils'
import type { ConversationSummary, Message as ApiMessage } from '@/types'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  feedback?: { type: 'positive' | 'negative' }
}

export interface ChatInterfaceProps {
  agentId: string
  agentName: string
  conversationId?: string | null
  onConversationStart?: (conversationId: string) => void
  showSidebar?: boolean
}

// Generate unique ID
const generateId = () => `msg_${Math.random().toString(36).substring(2, 15)}`

// Custom hook for detecting mobile viewport
function useIsMobile(breakpoint = 768) {
  const [isMobile, setIsMobile] = useState(false)

  useEffect(() => {
    const checkMobile = () => setIsMobile(window.innerWidth < breakpoint)
    checkMobile()
    window.addEventListener('resize', checkMobile)
    return () => window.removeEventListener('resize', checkMobile)
  }, [breakpoint])

  return isMobile
}

// Swipe threshold for opening/closing sidebar
const SWIPE_THRESHOLD = 50

export function ChatInterface({
  agentId,
  agentName,
  conversationId: initialConversationId,
  onConversationStart,
  showSidebar = true,
}: ChatInterfaceProps) {
  const queryClient = useQueryClient()
  const isMobile = useIsMobile()
  const [messages, setMessages] = useState<Message[]>([])
  const [inputMessage, setInputMessage] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(
    initialConversationId || null
  )
  const [streamingContent, setStreamingContent] = useState('')
  const [streamingMessageId, setStreamingMessageId] = useState<string | null>(null)
  const [isSending, setIsSending] = useState(false)
  const [isSidebarOpen, setIsSidebarOpen] = useState(!isMobile) // Closed by default on mobile
  const [copiedMessageId, setCopiedMessageId] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState('')

  // Dialog states
  const [renameDialogOpen, setRenameDialogOpen] = useState(false)
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
  const [selectedConversation, setSelectedConversation] = useState<ConversationSummary | null>(null)
  const [newTitle, setNewTitle] = useState('')

  // Edit message state
  const [editingMessageId, setEditingMessageId] = useState<string | null>(null)
  const [editingContent, setEditingContent] = useState('')

  // Suggested follow-up questions
  const [suggestedQuestions, setSuggestedQuestions] = useState<string[]>([])
  const [isLoadingSuggestions, setIsLoadingSuggestions] = useState(false)

  const messagesEndRef = useRef<HTMLDivElement>(null)
  const abortControllerRef = useRef<AbortController | null>(null)
  const chatContainerRef = useRef<HTMLDivElement>(null)

  // Close sidebar on mobile when viewport changes
  useEffect(() => {
    if (isMobile) {
      setIsSidebarOpen(false)
    }
  }, [isMobile])

  // Handle swipe gesture for sidebar
  const handleSwipe = useCallback((info: PanInfo) => {
    if (!showSidebar) return

    const { offset, velocity } = info
    const swipeRight = offset.x > SWIPE_THRESHOLD && velocity.x > 0
    const swipeLeft = offset.x < -SWIPE_THRESHOLD && velocity.x < 0

    if (isMobile) {
      if (swipeRight && !isSidebarOpen) {
        setIsSidebarOpen(true)
      } else if (swipeLeft && isSidebarOpen) {
        setIsSidebarOpen(false)
      }
    }
  }, [isMobile, isSidebarOpen, showSidebar])

  // Fetch conversations from API
  const { data: conversations = [], isLoading: isLoadingConversations } = useQuery({
    queryKey: ['conversations', agentId, searchQuery],
    queryFn: () => apiClient.getConversations({
      agent_id: agentId,
      search: searchQuery || undefined,
      limit: 50,
    }),
  })

  // Update conversation mutation
  const updateConversationMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: { title?: string; status?: 'active' | 'archived' } }) =>
      apiClient.updateConversation(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
    },
  })

  // Delete conversation mutation
  const deleteConversationMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteConversation(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
      if (selectedConversation?._id === conversationId) {
        handleNewConversation()
      }
    },
  })

  // Feedback mutation
  const feedbackMutation = useMutation({
    mutationFn: ({ messageId, type }: { messageId: string; type: 'positive' | 'negative' }) =>
      apiClient.addMessageFeedback(conversationId!, messageId, type),
    onSuccess: (_, { messageId, type }) => {
      setMessages(prev => prev.map(m =>
        m.id === messageId ? { ...m, feedback: { type } } : m
      ))
    },
  })

  // Handle WebSocket messages
  const handleMessage = useCallback((message: WSMessage) => {
    switch (message.type) {
      case 'conversation_started':
        if (message.conversation_id) {
          setConversationId(message.conversation_id)
          onConversationStart?.(message.conversation_id)
          queryClient.invalidateQueries({ queryKey: ['conversations'] })
        }
        break

      case 'chunk':
        if (message.content) {
          setStreamingContent((prev) => prev + message.content)
        }
        break

      case 'complete':
        if (streamingContent || streamingMessageId) {
          const finalContent = streamingContent
          setMessages((prev) => [
            ...prev,
            {
              id: streamingMessageId || generateId(),
              role: 'assistant',
              content: finalContent,
              timestamp: new Date(),
            },
          ])
          setStreamingContent('')
          setStreamingMessageId(null)

          // Generate follow-up suggestions
          const lastUserMsg = messages.filter(m => m.role === 'user').pop()
          if (lastUserMsg && finalContent) {
            generateSuggestions(finalContent, lastUserMsg.content)
          }
        }
        setIsSending(false)
        abortControllerRef.current = null
        queryClient.invalidateQueries({ queryKey: ['conversations'] })
        break

      case 'error':
        console.error('Chat error:', message.message)
        setMessages((prev) => [
          ...prev,
          {
            id: generateId(),
            role: 'assistant',
            content: `Error: ${message.message || 'An error occurred'}`,
            timestamp: new Date(),
          },
        ])
        setStreamingContent('')
        setStreamingMessageId(null)
        setIsSending(false)
        abortControllerRef.current = null
        break
    }
  }, [streamingContent, streamingMessageId, onConversationStart, queryClient])

  const handleError = useCallback((error: Error) => {
    console.error('WebSocket error:', error)
    setMessages((prev) => [
      ...prev,
      {
        id: generateId(),
        role: 'assistant',
        content: `Connection error: ${error.message}`,
        timestamp: new Date(),
      },
    ])
    setIsSending(false)
    abortControllerRef.current = null
  }, [])

  // Initialize WebSocket
  const { isConnected, isConnecting, sendMessage, disconnect } = useWebSocket({
    agentId,
    conversationId,
    onMessage: handleMessage,
    onError: handleError,
  })

  // Load conversation messages when selecting from sidebar
  useEffect(() => {
    if (conversationId && !isSending) {
      apiClient.getConversation(conversationId).then((conv) => {
        const loadedMessages: Message[] = conv.messages.map((m: ApiMessage) => ({
          id: m.id || generateId(),
          role: m.role as 'user' | 'assistant',
          content: m.content,
          timestamp: new Date(m.timestamp),
          feedback: m.feedback,
        }))
        setMessages(loadedMessages)
      }).catch(console.error)
    }
  }, [conversationId, isSending])

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  const handleSendMessage = useCallback(() => {
    if (!inputMessage.trim() || isSending || !isConnected) return

    const messageId = generateId()
    const userMessage: Message = {
      id: messageId,
      role: 'user',
      content: inputMessage.trim(),
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, userMessage])

    // Prepare for streaming response
    setStreamingMessageId(generateId())
    abortControllerRef.current = new AbortController()

    sendMessage(inputMessage.trim(), conversationId)

    setInputMessage('')
    setIsSending(true)
    setSuggestedQuestions([])
  }, [inputMessage, isSending, isConnected, conversationId, sendMessage])

  const handleStopGeneration = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }
    // Finalize current streaming content
    if (streamingContent) {
      setMessages((prev) => [
        ...prev,
        {
          id: streamingMessageId || generateId(),
          role: 'assistant',
          content: streamingContent + '\n\n*[Generation stopped]*',
          timestamp: new Date(),
        },
      ])
    }
    setStreamingContent('')
    setStreamingMessageId(null)
    setIsSending(false)
    disconnect()
  }, [streamingContent, streamingMessageId, disconnect])

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const handleCopyMessage = async (message: Message) => {
    try {
      await navigator.clipboard.writeText(message.content)
      setCopiedMessageId(message.id)
      setTimeout(() => setCopiedMessageId(null), 2000)
    } catch (err) {
      console.error('Failed to copy:', err)
    }
  }

  const handleNewConversation = () => {
    setMessages([])
    setConversationId(null)
    setStreamingContent('')
    setStreamingMessageId(null)
    setIsSending(false)
    setSuggestedQuestions([])
  }

  const handleSelectConversation = async (conv: ConversationSummary) => {
    setConversationId(conv._id)
  }

  const handleRenameConversation = (conv: ConversationSummary) => {
    setSelectedConversation(conv)
    setNewTitle(conv.title || '')
    setRenameDialogOpen(true)
  }

  const handleConfirmRename = () => {
    if (selectedConversation && newTitle.trim()) {
      updateConversationMutation.mutate({
        id: selectedConversation._id,
        data: { title: newTitle.trim() },
      })
    }
    setRenameDialogOpen(false)
    setSelectedConversation(null)
  }

  const handleArchiveConversation = (conv: ConversationSummary) => {
    updateConversationMutation.mutate({
      id: conv._id,
      data: { status: conv.status === 'archived' ? 'active' : 'archived' },
    })
  }

  const handleDeleteConversation = (conv: ConversationSummary) => {
    setSelectedConversation(conv)
    setDeleteDialogOpen(true)
  }

  const handleConfirmDelete = () => {
    if (selectedConversation) {
      deleteConversationMutation.mutate(selectedConversation._id)
    }
    setDeleteDialogOpen(false)
    setSelectedConversation(null)
  }

  const handleFeedback = (messageId: string, type: 'positive' | 'negative') => {
    if (!conversationId) return
    feedbackMutation.mutate({ messageId, type })
  }

  // Export conversation as Markdown
  const handleExportMarkdown = useCallback(() => {
    if (messages.length === 0) return

    const lines: string[] = [
      `# Conversation with ${agentName}`,
      `*Exported on ${new Date().toLocaleString()}*`,
      '',
      '---',
      '',
    ]

    for (const msg of messages) {
      const role = msg.role === 'user' ? 'You' : agentName
      const time = msg.timestamp.toLocaleString()
      lines.push(`### ${role}`)
      lines.push(`*${time}*`)
      lines.push('')
      lines.push(msg.content)
      lines.push('')
      lines.push('---')
      lines.push('')
    }

    const markdown = lines.join('\n')
    const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `conversation-${conversationId || 'new'}-${new Date().toISOString().slice(0, 10)}.md`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }, [messages, agentName, conversationId])

  // Generate suggested follow-up questions after AI response
  const generateSuggestions = useCallback(async (assistantContent: string, userContent: string) => {
    setIsLoadingSuggestions(true)
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/chat/suggestions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agent_id: agentId,
          last_user_message: userContent,
          last_assistant_message: assistantContent.slice(0, 2000),
        }),
      })
      if (response.ok) {
        const data = await response.json()
        setSuggestedQuestions(data.suggestions || [])
      }
    } catch {
      // Silently fail - suggestions are non-critical
    } finally {
      setIsLoadingSuggestions(false)
    }
  }, [agentId])

  // Handle clicking a suggested question
  const handleSuggestedQuestion = useCallback((question: string) => {
    setSuggestedQuestions([])
    setInputMessage(question)
    // Auto-send
    if (!isSending && isConnected) {
      const messageId = generateId()
      const userMessage: Message = {
        id: messageId,
        role: 'user',
        content: question,
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, userMessage])
      setStreamingMessageId(generateId())
      abortControllerRef.current = new AbortController()
      sendMessage(question, conversationId)
      setInputMessage('')
      setIsSending(true)
    }
  }, [isSending, isConnected, conversationId, sendMessage])

  // Handle editing a user message
  const handleStartEdit = (message: Message) => {
    setEditingMessageId(message.id)
    setEditingContent(message.content)
  }

  const handleCancelEdit = () => {
    setEditingMessageId(null)
    setEditingContent('')
  }

  const handleConfirmEdit = useCallback(() => {
    if (!editingMessageId || !editingContent.trim() || isSending || !isConnected) return

    // Find the index of the message being edited
    const messageIndex = messages.findIndex(m => m.id === editingMessageId)
    if (messageIndex === -1) return

    // Update the edited message and remove all subsequent messages
    const updatedMessages = messages.slice(0, messageIndex)
    const editedMessage: Message = {
      id: editingMessageId,
      role: 'user',
      content: editingContent.trim(),
      timestamp: new Date(),
    }
    updatedMessages.push(editedMessage)
    setMessages(updatedMessages)

    // Clear edit state
    setEditingMessageId(null)
    setEditingContent('')

    // Prepare for streaming response
    setStreamingMessageId(generateId())
    abortControllerRef.current = new AbortController()

    // Send the edited message to get a new response
    sendMessage(editingContent.trim(), conversationId)
    setIsSending(true)
  }, [editingMessageId, editingContent, messages, isSending, isConnected, conversationId, sendMessage])

  // Handle regenerating the last AI response
  const handleRegenerate = useCallback(() => {
    if (isSending || !isConnected || messages.length < 2) return

    // Find the last user message
    let lastUserMessageIndex = -1
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].role === 'user') {
        lastUserMessageIndex = i
        break
      }
    }

    if (lastUserMessageIndex === -1) return

    const lastUserMessage = messages[lastUserMessageIndex]

    // Remove messages after the last user message (the AI response we want to regenerate)
    const updatedMessages = messages.slice(0, lastUserMessageIndex + 1)
    setMessages(updatedMessages)

    // Prepare for streaming response
    setStreamingMessageId(generateId())
    abortControllerRef.current = new AbortController()

    // Resend the last user message
    sendMessage(lastUserMessage.content, conversationId)
    setIsSending(true)
  }, [messages, isSending, isConnected, conversationId, sendMessage])

  // Check if a message can be regenerated (is the last assistant message)
  const canRegenerate = useCallback((message: Message) => {
    if (message.role !== 'assistant' || isSending) return false
    // Find if this is the last assistant message
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].role === 'assistant') {
        return messages[i].id === message.id
      }
    }
    return false
  }, [messages, isSending])

  // Close sidebar when selecting conversation on mobile
  const handleSelectConversationMobile = async (conv: ConversationSummary) => {
    await handleSelectConversation(conv)
    if (isMobile) {
      setIsSidebarOpen(false)
    }
  }

  return (
    <TooltipProvider>
      <motion.div
        ref={chatContainerRef}
        className="flex h-full relative overflow-hidden"
        onPanEnd={(_, info) => handleSwipe(info)}
      >
        {/* Mobile Overlay */}
        <AnimatePresence>
          {isMobile && isSidebarOpen && showSidebar && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/50 z-40 md:hidden"
              onClick={() => setIsSidebarOpen(false)}
            />
          )}
        </AnimatePresence>

        {/* Sidebar */}
        {showSidebar && (
          <AnimatePresence>
            {(isSidebarOpen || !isMobile) && (
              <motion.div
                initial={isMobile ? { x: -288 } : false}
                animate={{ x: 0 }}
                exit={isMobile ? { x: -288 } : undefined}
                transition={{ type: 'spring', damping: 25, stiffness: 300 }}
                className={cn(
                  'bg-muted/30 flex flex-col z-50',
                  isMobile
                    ? 'fixed inset-y-0 left-0 w-72 border-r shadow-xl'
                    : cn(
                        'border-r transition-all duration-300',
                        isSidebarOpen ? 'w-72' : 'w-0 overflow-hidden'
                      )
                )}
              >
                {/* Mobile Header with Close Button */}
                {isMobile && (
                  <div className="flex items-center justify-between p-3 border-b">
                    <span className="font-semibold">Conversations</span>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-9 w-9"
                      onClick={() => setIsSidebarOpen(false)}
                    >
                      <X className="h-5 w-5" />
                    </Button>
                  </div>
                )}
                <div className={cn('p-3 space-y-2', !isMobile && 'border-b')}>
                  <Button
                    className="w-full h-11 text-base"
                    size="sm"
                    onClick={() => {
                      handleNewConversation()
                      if (isMobile) setIsSidebarOpen(false)
                    }}
                  >
                    <Plus className="h-5 w-5 mr-2" />
                    New Chat
                  </Button>
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                      placeholder="Search conversations..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="pl-9 h-10 text-sm"
                    />
                  </div>
                </div>
                <ScrollArea className="flex-1">
                  <div className="p-2 space-y-1">
                    {isLoadingConversations ? (
                      <div className="flex items-center justify-center py-8">
                        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
                      </div>
                    ) : conversations.length === 0 ? (
                      <p className="text-sm text-muted-foreground text-center py-4">
                        {searchQuery ? 'No conversations found' : 'No conversations yet'}
                      </p>
                    ) : (
                      conversations.map((conv) => (
                        <div
                          key={conv._id}
                          className={cn(
                            'group flex items-center gap-1 rounded-md hover:bg-accent active:bg-accent/80',
                            conversationId === conv._id && 'bg-accent'
                          )}
                        >
                          <button
                            onClick={() => handleSelectConversationMobile(conv)}
                            className="flex-1 text-left p-3 text-sm min-w-0"
                          >
                            <div className="flex items-center gap-2">
                              <MessageSquare className="h-4 w-4 shrink-0" />
                              <span className="truncate flex-1">
                                {conv.title || 'New Conversation'}
                              </span>
                              {conv.status === 'archived' && (
                                <Archive className="h-3 w-3 text-muted-foreground" />
                              )}
                            </div>
                            <p className="text-xs text-muted-foreground truncate mt-1">
                              {conv.last_message_preview || 'No messages'}
                            </p>
                          </button>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button
                                variant="ghost"
                                size="icon"
                                className={cn(
                                  'h-9 w-9',
                                  isMobile ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'
                                )}
                              >
                                <MoreVertical className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem onClick={() => handleRenameConversation(conv)}>
                                <Pencil className="h-4 w-4 mr-2" />
                                Rename
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => handleArchiveConversation(conv)}>
                                <Archive className="h-4 w-4 mr-2" />
                                {conv.status === 'archived' ? 'Unarchive' : 'Archive'}
                              </DropdownMenuItem>
                              <DropdownMenuSeparator />
                              <DropdownMenuItem
                                onClick={() => handleDeleteConversation(conv)}
                                className="text-destructive"
                              >
                                <Trash2 className="h-4 w-4 mr-2" />
                                Delete
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      ))
                    )}
                  </div>
                </ScrollArea>
              </motion.div>
            )}
          </AnimatePresence>
        )}

        {/* Sidebar Toggle - Desktop Only */}
        {showSidebar && !isMobile && (
          <button
            onClick={() => setIsSidebarOpen(!isSidebarOpen)}
            className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-background border rounded-r-md p-1 hover:bg-accent"
            style={{ left: isSidebarOpen ? '288px' : '0' }}
          >
            {isSidebarOpen ? (
              <ChevronLeft className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </button>
        )}

        {/* Main Chat Area */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Header */}
          <div className="border-b p-3 md:p-4 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 md:gap-3">
              {/* Mobile Menu Button */}
              {showSidebar && isMobile && (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-10 w-10 shrink-0"
                  onClick={() => setIsSidebarOpen(true)}
                >
                  <Menu className="h-5 w-5" />
                </Button>
              )}
              <div className="h-9 w-9 md:h-10 md:w-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                <Bot className="h-4 w-4 md:h-5 md:w-5 text-primary" />
              </div>
              <div className="min-w-0">
                <h2 className="font-semibold text-sm md:text-base truncate">{agentName}</h2>
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  {isConnecting ? (
                    <>
                      <Loader2 className="h-3 w-3 animate-spin" />
                      <span className="hidden sm:inline">Connecting...</span>
                    </>
                  ) : isConnected ? (
                    <>
                      <Wifi className="h-3 w-3 text-green-500" />
                      <span className="hidden sm:inline">Connected</span>
                    </>
                  ) : (
                    <>
                      <WifiOff className="h-3 w-3 text-red-500" />
                      <span className="hidden sm:inline">Disconnected</span>
                    </>
                  )}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1 shrink-0">
              {messages.length > 0 && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8"
                      onClick={handleExportMarkdown}
                    >
                      <Download className="h-4 w-4" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Export as Markdown</TooltipContent>
                </Tooltip>
              )}
              {conversationId && (
                <Badge variant="secondary" className="text-xs hidden sm:flex">
                  ID: {conversationId.slice(0, 8)}...
                </Badge>
              )}
            </div>
          </div>

          {/* Messages */}
          <ScrollArea className="flex-1">
            <div className="p-4 space-y-4">
              {messages.length === 0 && !streamingContent && (
                <div className="flex flex-col items-center justify-center h-full min-h-[300px] text-center">
                  <Bot className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-semibold mb-2">Start a conversation</h3>
                  <p className="text-sm text-muted-foreground max-w-md">
                    Send a message to {agentName} to begin. Your conversation will be
                    saved automatically.
                  </p>
                </div>
              )}

              {messages.map((message) => (
                <MessageBubble
                  key={message.id}
                  message={message}
                  isCopied={copiedMessageId === message.id}
                  onCopy={() => handleCopyMessage(message)}
                  onFeedback={conversationId ? (type) => handleFeedback(message.id, type) : undefined}
                  showFeedback={message.role === 'assistant' && !!conversationId}
                  isEditing={editingMessageId === message.id}
                  editingContent={editingMessageId === message.id ? editingContent : ''}
                  onStartEdit={message.role === 'user' && !isSending ? () => handleStartEdit(message) : undefined}
                  onCancelEdit={handleCancelEdit}
                  onConfirmEdit={handleConfirmEdit}
                  onEditingContentChange={setEditingContent}
                  canRegenerate={canRegenerate(message)}
                  onRegenerate={handleRegenerate}
                />
              ))}

              {/* Streaming message */}
              {streamingContent && (
                <MessageBubble
                  message={{
                    id: streamingMessageId || 'streaming',
                    role: 'assistant',
                    content: streamingContent,
                    timestamp: new Date(),
                  }}
                  isStreaming
                />
              )}

              {/* Loading indicator */}
              {isSending && !streamingContent && (
                <div className="flex items-start gap-3">
                  <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <Bot className="h-4 w-4 text-primary" />
                  </div>
                  <Card className="bg-muted">
                    <CardContent className="p-3">
                      <div className="flex items-center gap-2">
                        <Loader2 className="h-4 w-4 animate-spin" />
                        <span className="text-sm text-muted-foreground">Thinking...</span>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              )}

              {/* Suggested follow-up questions */}
              {suggestedQuestions.length > 0 && !isSending && (
                <div className="flex flex-col gap-2 mt-2">
                  <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                    <Sparkles className="h-3 w-3" />
                    <span>Suggested follow-ups</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {suggestedQuestions.map((question, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleSuggestedQuestion(question)}
                        className="text-left text-sm px-3 py-2 rounded-lg border border-border bg-background hover:bg-accent transition-colors max-w-full"
                      >
                        {question}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </ScrollArea>

          {/* Input - Mobile Optimized */}
          <div className="border-t p-3 md:p-4 safe-area-bottom">
            <div className="flex items-center gap-2">
              <Input
                placeholder={
                  isConnected
                    ? 'Type a message...'
                    : 'Connecting to agent...'
                }
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                disabled={!isConnected || isSending}
                className="flex-1 h-11 md:h-10 text-base md:text-sm"
              />
              {isSending ? (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      onClick={handleStopGeneration}
                      size="icon"
                      variant="destructive"
                      className="h-11 w-11 md:h-10 md:w-10 shrink-0"
                    >
                      <Square className="h-5 w-5 md:h-4 md:w-4" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Stop generation</TooltipContent>
                </Tooltip>
              ) : (
                <Button
                  onClick={handleSendMessage}
                  disabled={!isConnected || !inputMessage.trim()}
                  size="icon"
                  className="h-11 w-11 md:h-10 md:w-10 shrink-0"
                >
                  <Send className="h-5 w-5 md:h-4 md:w-4" />
                </Button>
              )}
            </div>
            {!isConnected && !isConnecting && (
              <p className="text-xs text-destructive mt-2">
                Connection lost. Attempting to reconnect...
              </p>
            )}
          </div>
        </div>
      </motion.div>

      {/* Rename Dialog */}
      <Dialog open={renameDialogOpen} onOpenChange={setRenameDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Rename Conversation</DialogTitle>
            <DialogDescription>
              Enter a new title for this conversation.
            </DialogDescription>
          </DialogHeader>
          <Input
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Conversation title"
            onKeyDown={(e) => e.key === 'Enter' && handleConfirmRename()}
          />
          <DialogFooter>
            <Button variant="outline" onClick={() => setRenameDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleConfirmRename} disabled={!newTitle.trim()}>
              Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Conversation</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this conversation? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleConfirmDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </TooltipProvider>
  )
}

// Code block component with copy button
function CodeBlock({
  language,
  children,
}: {
  language: string | undefined
  children: string
}) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(children)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      console.error('Failed to copy:', err)
    }
  }

  return (
    <div className="relative group my-2">
      <div className="absolute right-2 top-2 opacity-0 group-hover:opacity-100 transition-opacity">
        <Button
          size="icon"
          variant="ghost"
          className="h-6 w-6"
          onClick={handleCopy}
        >
          {copied ? (
            <Check className="h-3 w-3 text-green-500" />
          ) : (
            <Copy className="h-3 w-3" />
          )}
        </Button>
      </div>
      {language && (
        <div className="absolute left-2 top-2 text-xs text-muted-foreground bg-muted px-2 py-0.5 rounded">
          {language}
        </div>
      )}
      <SyntaxHighlighter
        style={oneDark}
        language={language || 'text'}
        PreTag="div"
        customStyle={{
          margin: 0,
          borderRadius: '0.5rem',
          paddingTop: language ? '2rem' : '1rem',
        }}
      >
        {children}
      </SyntaxHighlighter>
    </div>
  )
}

function MessageBubble({
  message,
  isStreaming = false,
  isCopied = false,
  onCopy,
  onFeedback,
  showFeedback = false,
  isEditing = false,
  editingContent = '',
  onStartEdit,
  onCancelEdit,
  onConfirmEdit,
  onEditingContentChange,
  canRegenerate = false,
  onRegenerate,
}: {
  message: Message
  isStreaming?: boolean
  isCopied?: boolean
  onCopy?: () => void
  onFeedback?: (type: 'positive' | 'negative') => void
  showFeedback?: boolean
  isEditing?: boolean
  editingContent?: string
  onStartEdit?: () => void
  onCancelEdit?: () => void
  onConfirmEdit?: () => void
  onEditingContentChange?: (content: string) => void
  canRegenerate?: boolean
  onRegenerate?: () => void
}) {
  const isUser = message.role === 'user'
  const editInputRef = useRef<HTMLTextAreaElement>(null)

  // Focus input when entering edit mode
  useEffect(() => {
    if (isEditing && editInputRef.current) {
      editInputRef.current.focus()
      editInputRef.current.setSelectionRange(
        editInputRef.current.value.length,
        editInputRef.current.value.length
      )
    }
  }, [isEditing])

  // Handle keyboard shortcuts in edit mode
  const handleEditKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      onConfirmEdit?.()
    } else if (e.key === 'Escape') {
      e.preventDefault()
      onCancelEdit?.()
    }
  }

  return (
    <div
      className={cn(
        'flex items-start gap-3 group',
        isUser && 'flex-row-reverse'
      )}
    >
      {/* Avatar */}
      <div
        className={cn(
          'h-8 w-8 rounded-full flex items-center justify-center flex-shrink-0',
          isUser ? 'bg-blue-500' : 'bg-primary/10'
        )}
      >
        {isUser ? (
          <User className="h-4 w-4 text-white" />
        ) : (
          <Bot className="h-4 w-4 text-primary" />
        )}
      </div>

      {/* Message */}
      <div className={cn('flex flex-col gap-1 max-w-[80%]', isUser ? 'items-end' : 'items-start')}>
        <Card
          className={cn(
            isUser ? 'bg-blue-500 text-white' : 'bg-muted',
            isEditing && 'ring-2 ring-primary'
          )}
        >
          <CardContent className="p-3">
            {isEditing ? (
              <div className="space-y-2">
                <textarea
                  ref={editInputRef}
                  value={editingContent}
                  onChange={(e) => onEditingContentChange?.(e.target.value)}
                  onKeyDown={handleEditKeyDown}
                  className="w-full min-h-[60px] bg-transparent text-sm resize-none focus:outline-none text-white placeholder:text-white/60"
                  placeholder="Edit your message..."
                />
                <div className="flex items-center justify-end gap-2">
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 text-xs text-white hover:text-white hover:bg-white/20"
                    onClick={onCancelEdit}
                  >
                    Cancel
                  </Button>
                  <Button
                    size="sm"
                    className="h-7 text-xs bg-white text-blue-500 hover:bg-white/90"
                    onClick={onConfirmEdit}
                    disabled={!editingContent.trim()}
                  >
                    Save & Send
                  </Button>
                </div>
              </div>
            ) : isUser ? (
              <p className="text-sm whitespace-pre-wrap break-words">
                {message.content}
              </p>
            ) : (
              <div className="text-sm prose prose-sm dark:prose-invert max-w-none">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    code({ node, className, children, ...props }) {
                      const match = /language-(\w+)/.exec(className || '')
                      const isInline = !match && !String(children).includes('\n')

                      if (isInline) {
                        return (
                          <code
                            className="bg-muted-foreground/20 px-1 py-0.5 rounded text-sm"
                            {...props}
                          >
                            {children}
                          </code>
                        )
                      }

                      return (
                        <CodeBlock language={match?.[1]}>
                          {String(children).replace(/\n$/, '')}
                        </CodeBlock>
                      )
                    },
                    table({ children }) {
                      return (
                        <div className="overflow-x-auto my-2">
                          <table className="min-w-full border-collapse border border-border">
                            {children}
                          </table>
                        </div>
                      )
                    },
                    th({ children }) {
                      return (
                        <th className="border border-border px-3 py-2 bg-muted text-left font-semibold">
                          {children}
                        </th>
                      )
                    },
                    td({ children }) {
                      return (
                        <td className="border border-border px-3 py-2">
                          {children}
                        </td>
                      )
                    },
                    a({ href, children }) {
                      return (
                        <a
                          href={href}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-blue-500 hover:underline"
                        >
                          {children}
                        </a>
                      )
                    },
                  }}
                >
                  {message.content}
                </ReactMarkdown>
                {isStreaming && (
                  <span className="inline-block w-2 h-4 ml-1 bg-current animate-pulse" />
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Message Actions */}
        {!isEditing && (
          <div className={cn(
            'flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity',
            isUser ? 'flex-row-reverse' : ''
          )}>
            {/* Edit button for user messages */}
            {onStartEdit && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    size="icon"
                    variant="ghost"
                    className="h-6 w-6"
                    onClick={onStartEdit}
                  >
                    <Pencil className="h-3 w-3" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Edit message</TooltipContent>
              </Tooltip>
            )}

            {onCopy && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    size="icon"
                    variant="ghost"
                    className="h-6 w-6"
                    onClick={onCopy}
                  >
                    {isCopied ? (
                      <Check className="h-3 w-3 text-green-500" />
                    ) : (
                      <Copy className="h-3 w-3" />
                    )}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  {isCopied ? 'Copied!' : 'Copy message'}
                </TooltipContent>
              </Tooltip>
            )}

            {/* Regenerate button for assistant messages */}
            {canRegenerate && onRegenerate && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    size="icon"
                    variant="ghost"
                    className="h-6 w-6"
                    onClick={onRegenerate}
                  >
                    <RefreshCw className="h-3 w-3" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Regenerate response</TooltipContent>
              </Tooltip>
            )}

            {/* Feedback buttons for assistant messages */}
            {showFeedback && onFeedback && (
              <>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      size="icon"
                      variant="ghost"
                      className={cn(
                        'h-6 w-6',
                        message.feedback?.type === 'positive' && 'text-green-500'
                      )}
                      onClick={() => onFeedback('positive')}
                    >
                      <ThumbsUp className="h-3 w-3" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Good response</TooltipContent>
                </Tooltip>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      size="icon"
                      variant="ghost"
                      className={cn(
                        'h-6 w-6',
                        message.feedback?.type === 'negative' && 'text-red-500'
                      )}
                      onClick={() => onFeedback('negative')}
                    >
                      <ThumbsDown className="h-3 w-3" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Bad response</TooltipContent>
                </Tooltip>
              </>
            )}

            <span className="text-xs text-muted-foreground px-1">
              {message.timestamp.toLocaleTimeString([], {
                hour: '2-digit',
                minute: '2-digit',
              })}
            </span>
          </div>
        )}
      </div>
    </div>
  )
}
