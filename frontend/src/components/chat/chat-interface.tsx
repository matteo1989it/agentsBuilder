'use client'

/**
 * Chat interface component for real-time agent conversations.
 *
 * Features:
 * - Real-time message streaming via WebSocket
 * - Message history display
 * - Auto-scroll to latest message
 * - Connection status indicator
 * - Loading states
 */

import { useState, useEffect, useRef } from 'react'
import { Send, Loader2, Bot, User, WifiOff, Wifi } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { useWebSocket, ChatMessage as WSMessage } from '@/lib/websocket/use-websocket'
import { cn } from '@/lib/utils'

export interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

export interface ChatInterfaceProps {
  agentId: string
  agentName: string
  conversationId?: string | null
  onConversationStart?: (conversationId: string) => void
}

export function ChatInterface({
  agentId,
  agentName,
  conversationId: initialConversationId,
  onConversationStart,
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputMessage, setInputMessage] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(
    initialConversationId || null
  )
  const [streamingContent, setStreamingContent] = useState('')
  const [isSending, setIsSending] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Handle WebSocket messages
  const handleMessage = (message: WSMessage) => {
    switch (message.type) {
      case 'conversation_started':
        if (message.conversation_id) {
          setConversationId(message.conversation_id)
          onConversationStart?.(message.conversation_id)
        }
        break

      case 'chunk':
        // Accumulate streaming chunks
        if (message.content) {
          setStreamingContent((prev) => prev + message.content)
        }
        break

      case 'complete':
        // Finalize the assistant's message
        if (streamingContent) {
          setMessages((prev) => [
            ...prev,
            {
              role: 'assistant',
              content: streamingContent,
              timestamp: new Date(),
            },
          ])
          setStreamingContent('')
        }
        setIsSending(false)
        break

      case 'error':
        console.error('Chat error:', message.message)
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: `Error: ${message.message || 'An error occurred'}`,
            timestamp: new Date(),
          },
        ])
        setStreamingContent('')
        setIsSending(false)
        break
    }
  }

  const handleError = (error: Error) => {
    console.error('WebSocket error:', error)
    setMessages((prev) => [
      ...prev,
      {
        role: 'assistant',
        content: `Connection error: ${error.message}`,
        timestamp: new Date(),
      },
    ])
    setIsSending(false)
  }

  // Initialize WebSocket
  const { isConnected, isConnecting, sendMessage } = useWebSocket({
    agentId,
    conversationId,
    onMessage: handleMessage,
    onError: handleError,
  })

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  const handleSendMessage = () => {
    if (!inputMessage.trim() || isSending || !isConnected) return

    // Add user message to UI
    const userMessage: Message = {
      role: 'user',
      content: inputMessage.trim(),
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, userMessage])

    // Send via WebSocket
    sendMessage(inputMessage.trim(), conversationId)

    // Clear input and set sending state
    setInputMessage('')
    setIsSending(true)
  }

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="border-b p-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center">
            <Bot className="h-5 w-5 text-primary" />
          </div>
          <div>
            <h2 className="font-semibold">{agentName}</h2>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              {isConnecting ? (
                <>
                  <Loader2 className="h-3 w-3 animate-spin" />
                  Connecting...
                </>
              ) : isConnected ? (
                <>
                  <Wifi className="h-3 w-3 text-green-500" />
                  Connected
                </>
              ) : (
                <>
                  <WifiOff className="h-3 w-3 text-red-500" />
                  Disconnected
                </>
              )}
            </div>
          </div>
        </div>
        {conversationId && (
          <Badge variant="secondary" className="text-xs">
            ID: {conversationId.slice(0, 8)}...
          </Badge>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && !streamingContent && (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <Bot className="h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">Start a conversation</h3>
            <p className="text-sm text-muted-foreground max-w-md">
              Send a message to {agentName} to begin. Your conversation will be
              saved automatically.
            </p>
          </div>
        )}

        {messages.map((message, index) => (
          <MessageBubble key={index} message={message} />
        ))}

        {/* Streaming message */}
        {streamingContent && (
          <MessageBubble
            message={{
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

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t p-4">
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
            className="flex-1"
          />
          <Button
            onClick={handleSendMessage}
            disabled={!isConnected || !inputMessage.trim() || isSending}
            size="icon"
          >
            {isSending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </div>
        {!isConnected && !isConnecting && (
          <p className="text-xs text-destructive mt-2">
            Connection lost. Attempting to reconnect...
          </p>
        )}
      </div>
    </div>
  )
}

function MessageBubble({
  message,
  isStreaming = false,
}: {
  message: Message
  isStreaming?: boolean
}) {
  const isUser = message.role === 'user'

  return (
    <div
      className={cn(
        'flex items-start gap-3',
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
      <div className={cn('flex flex-col gap-1', isUser ? 'items-end' : 'items-start')}>
        <Card
          className={cn(
            'max-w-[80%]',
            isUser ? 'bg-blue-500 text-white' : 'bg-muted'
          )}
        >
          <CardContent className="p-3">
            <p className="text-sm whitespace-pre-wrap break-words">
              {message.content}
              {isStreaming && <span className="inline-block w-1 h-4 ml-1 bg-current animate-pulse" />}
            </p>
          </CardContent>
        </Card>
        <span className="text-xs text-muted-foreground px-1">
          {message.timestamp.toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </span>
      </div>
    </div>
  )
}
