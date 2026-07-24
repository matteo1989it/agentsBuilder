'use client'

/**
 * Chat page - Select an agent and start a conversation.
 *
 * Features:
 * - Agent selection dropdown
 * - Real-time chat interface
 * - Conversation persistence
 * - Loading states
 */

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { MessageSquare, Bot, Loader2, ArrowLeft } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { ChatInterface } from '@/components/chat/chat-interface'
import { apiClient } from '@/lib/api'

export default function ChatPage() {
  const [selectedAgentId, setSelectedAgentId] = useState<string>('')
  const [conversationId, setConversationId] = useState<string | null>(null)

  // Fetch agents
  const { data: agents = [], isLoading, error } = useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.getAgents(),
  })

  const selectedAgent = agents.find((agent) => agent._id === selectedAgentId)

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

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Card>
          <CardContent className="p-6">
            <p className="text-destructive">Failed to load agents. Please try again.</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="h-[calc(100vh-8rem)] md:h-[calc(100vh-8rem)] flex flex-col space-y-4 md:space-y-6">
      {/* Header - Hidden when chat is active on mobile */}
      {(!selectedAgentId || typeof window !== 'undefined' && window.innerWidth >= 768) && (
        <div className="flex items-center justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-2xl md:text-3xl font-bold">Chat</h1>
            <p className="text-muted-foreground mt-1 md:mt-2 text-sm md:text-base truncate">
              {selectedAgent
                ? `Chatting with ${selectedAgent.name}`
                : 'Start a conversation with your AI agents'}
            </p>
          </div>
          {selectedAgentId && (
            <Button
              variant="outline"
              onClick={() => {
                setSelectedAgentId('')
                setConversationId(null)
              }}
              className="shrink-0"
            >
              <ArrowLeft className="h-4 w-4 mr-2" />
              <span className="hidden sm:inline">Change Agent</span>
              <span className="sm:hidden">Back</span>
            </Button>
          )}
        </div>
      )}

      {/* Agent Selection */}
      {!selectedAgentId && (
        <Card className="w-full max-w-md mx-auto">
          <CardHeader className="pb-3 md:pb-6">
            <CardTitle className="text-lg md:text-xl">Select an Agent</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {agents.length === 0 ? (
              <div className="text-center py-6 md:py-8">
                <Bot className="h-10 w-10 md:h-12 md:w-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-base md:text-lg font-semibold mb-2">No agents available</h3>
                <p className="text-sm text-muted-foreground">
                  Create an agent first to start chatting.
                </p>
              </div>
            ) : (
              <>
                <div className="space-y-2">
                  <Label className="text-sm">Choose an agent to chat with</Label>
                  <Select value={selectedAgentId} onValueChange={setSelectedAgentId}>
                    <SelectTrigger className="h-11 md:h-10">
                      <SelectValue placeholder="Select an agent..." />
                    </SelectTrigger>
                    <SelectContent>
                      {agents.map((agent) => (
                        <SelectItem key={agent._id} value={agent._id} className="py-3">
                          <div className="flex items-center gap-2">
                            <Bot className="h-4 w-4" />
                            <span>{agent.name}</span>
                            <span className="text-xs text-muted-foreground">
                              ({agent.type})
                            </span>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                {selectedAgent && (
                  <div className="space-y-2 p-3 md:p-4 bg-muted rounded-lg">
                    <h4 className="font-medium text-sm">Agent Info</h4>
                    <div className="space-y-1 text-sm text-muted-foreground">
                      <p>
                        <span className="font-medium">Type:</span> {selectedAgent.type}
                      </p>
                      <p>
                        <span className="font-medium">Model:</span>{' '}
                        {selectedAgent.model_config.provider} /{' '}
                        {selectedAgent.model_config.model}
                      </p>
                      {selectedAgent.tools && selectedAgent.tools.length > 0 && (
                        <p>
                          <span className="font-medium">Tools:</span>{' '}
                          {selectedAgent.tools.length} available
                        </p>
                      )}
                    </div>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      )}

      {/* Chat Interface */}
      {selectedAgentId && selectedAgent && (
        <Card className="flex-1 flex flex-col overflow-hidden">
          <ChatInterface
            agentId={selectedAgentId}
            agentName={selectedAgent.name}
            conversationId={conversationId}
            onConversationStart={setConversationId}
          />
        </Card>
      )}

      {/* Instructions */}
      {!selectedAgentId && agents.length > 0 && (
        <Card className="w-full max-w-md mx-auto">
          <CardHeader className="pb-3 md:pb-6">
            <CardTitle className="flex items-center gap-2 text-lg md:text-xl">
              <MessageSquare className="h-5 w-5" />
              How it works
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ol className="space-y-2 text-sm text-muted-foreground list-decimal list-inside">
              <li>Select an agent from the dropdown above</li>
              <li>Start typing your message in the chat input</li>
              <li>Get real-time responses streamed token-by-token</li>
              <li>Your conversation is automatically saved</li>
              <li className="hidden md:list-item">Use the agent's tools and knowledge base during chat</li>
            </ol>
            <p className="mt-4 text-xs text-muted-foreground md:hidden">
              Tip: Swipe right to open conversation history
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
