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
    <div className="h-[calc(100vh-8rem)] flex flex-col space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Chat</h1>
          <p className="text-muted-foreground mt-2">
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
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Change Agent
          </Button>
        )}
      </div>

      {/* Agent Selection */}
      {!selectedAgentId && (
        <Card className="max-w-md mx-auto">
          <CardHeader>
            <CardTitle>Select an Agent</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {agents.length === 0 ? (
              <div className="text-center py-8">
                <Bot className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">No agents available</h3>
                <p className="text-sm text-muted-foreground">
                  Create an agent first to start chatting.
                </p>
              </div>
            ) : (
              <>
                <div className="space-y-2">
                  <Label>Choose an agent to chat with</Label>
                  <Select value={selectedAgentId} onValueChange={setSelectedAgentId}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select an agent..." />
                    </SelectTrigger>
                    <SelectContent>
                      {agents.map((agent) => (
                        <SelectItem key={agent._id} value={agent._id}>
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
                  <div className="space-y-2 p-4 bg-muted rounded-lg">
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
        <Card className="max-w-md mx-auto">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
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
              <li>Use the agent's tools and knowledge base during chat</li>
            </ol>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
