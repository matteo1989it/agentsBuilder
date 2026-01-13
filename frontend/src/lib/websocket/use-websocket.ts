/**
 * WebSocket hook for real-time agent chat.
 *
 * Manages WebSocket connections, message sending/receiving,
 * and connection state.
 */

import { useEffect, useRef, useState, useCallback } from 'react'
import { useAuth } from '@/lib/auth/auth-context'

export interface ChatMessage {
  type: 'conversation_started' | 'chunk' | 'complete' | 'error'
  content?: string
  conversation_id?: string
  message?: string
}

export interface UseWebSocketOptions {
  agentId: string
  conversationId?: string | null
  onMessage?: (message: ChatMessage) => void
  onError?: (error: Error) => void
  onConnect?: () => void
  onDisconnect?: () => void
}

export function useWebSocket({
  agentId,
  conversationId,
  onMessage,
  onError,
  onConnect,
  onDisconnect,
}: UseWebSocketOptions) {
  const { accessToken } = useAuth()
  const [isConnected, setIsConnected] = useState(false)
  const [isConnecting, setIsConnecting] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>()
  const shouldReconnectRef = useRef(true)

  // Get WebSocket URL from environment
  const getWebSocketUrl = useCallback(() => {
    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000'
    const token = accessToken || ''
    return `${wsUrl}/ws/chat/${agentId}?token=${token}`
  }, [agentId, accessToken])

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (!accessToken) {
      console.warn('Cannot connect to WebSocket: no access token')
      return
    }

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      console.log('WebSocket already connected')
      return
    }

    setIsConnecting(true)

    try {
      const url = getWebSocketUrl()
      const ws = new WebSocket(url)

      ws.onopen = () => {
        console.log('WebSocket connected')
        setIsConnected(true)
        setIsConnecting(false)
        onConnect?.()
      }

      ws.onmessage = (event) => {
        try {
          const message: ChatMessage = JSON.parse(event.data)
          onMessage?.(message)
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error)
          onError?.(error as Error)
        }
      }

      ws.onerror = (event) => {
        console.error('WebSocket error:', event)
        setIsConnecting(false)
        onError?.(new Error('WebSocket connection error'))
      }

      ws.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason)
        setIsConnected(false)
        setIsConnecting(false)
        wsRef.current = null
        onDisconnect?.()

        // Auto-reconnect if disconnected unexpectedly
        if (shouldReconnectRef.current && event.code !== 1000) {
          console.log('Attempting to reconnect in 3 seconds...')
          reconnectTimeoutRef.current = setTimeout(() => {
            connect()
          }, 3000)
        }
      }

      wsRef.current = ws
    } catch (error) {
      console.error('Failed to create WebSocket:', error)
      setIsConnecting(false)
      onError?.(error as Error)
    }
  }, [accessToken, getWebSocketUrl, onConnect, onMessage, onError, onDisconnect])

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    shouldReconnectRef.current = false
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }
    if (wsRef.current) {
      wsRef.current.close(1000, 'Client disconnect')
      wsRef.current = null
    }
    setIsConnected(false)
    setIsConnecting(false)
  }, [])

  // Send message
  const sendMessage = useCallback(
    (message: string, currentConversationId?: string | null) => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        console.error('WebSocket is not connected')
        onError?.(new Error('WebSocket is not connected'))
        return
      }

      try {
        const payload = {
          message,
          conversation_id: currentConversationId || conversationId || null,
        }
        wsRef.current.send(JSON.stringify(payload))
      } catch (error) {
        console.error('Failed to send message:', error)
        onError?.(error as Error)
      }
    },
    [conversationId, onError]
  )

  // Connect on mount if we have a token
  useEffect(() => {
    if (accessToken) {
      connect()
    }

    return () => {
      disconnect()
    }
  }, [accessToken, connect, disconnect])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      shouldReconnectRef.current = false
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (wsRef.current) {
        wsRef.current.close(1000, 'Component unmount')
      }
    }
  }, [])

  return {
    isConnected,
    isConnecting,
    sendMessage,
    connect,
    disconnect,
  }
}
