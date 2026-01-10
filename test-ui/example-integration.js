/**
 * Example: Integrating AI Agent Chat into Your Web Application
 *
 * This file demonstrates how to integrate the WebSocket chat
 * functionality into your own web application.
 */

class AgentChatClient {
    constructor(config) {
        this.apiUrl = config.apiUrl || 'ws://localhost:8000';
        this.agentId = config.agentId;
        this.token = config.token;
        this.onMessage = config.onMessage || (() => {});
        this.onError = config.onError || console.error;
        this.onConnect = config.onConnect || (() => {});
        this.onDisconnect = config.onDisconnect || (() => {});

        this.ws = null;
        this.conversationId = null;
        this.connected = false;
    }

    /**
     * Connect to the WebSocket chat endpoint
     */
    connect() {
        const wsUrl = `${this.apiUrl}/ws/chat/${this.agentId}?token=${encodeURIComponent(this.token)}`;

        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
            this.connected = true;
            this.onConnect();
            console.log('Connected to agent:', this.agentId);
        };

        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };

        this.ws.onerror = (error) => {
            this.onError(error);
            console.error('WebSocket error:', error);
        };

        this.ws.onclose = (event) => {
            this.connected = false;
            this.onDisconnect(event);
            console.log('Disconnected from agent');
        };
    }

    /**
     * Handle incoming WebSocket messages
     */
    handleMessage(data) {
        switch (data.type) {
            case 'conversation_started':
                this.conversationId = data.conversation_id;
                this.onMessage({
                    type: 'conversation_started',
                    conversationId: data.conversation_id
                });
                break;

            case 'chunk':
                this.onMessage({
                    type: 'token',
                    content: data.content,
                    conversationId: data.conversation_id
                });
                break;

            case 'complete':
                this.onMessage({
                    type: 'complete',
                    conversationId: data.conversation_id
                });
                break;

            case 'error':
                this.onMessage({
                    type: 'error',
                    message: data.message
                });
                break;
        }
    }

    /**
     * Send a message to the agent
     *
     * @param {string} message - The message to send
     * @param {object} runtimeContext - Optional runtime context variables
     */
    sendMessage(message, runtimeContext = {}) {
        if (!this.connected || !this.ws) {
            throw new Error('Not connected to agent');
        }

        const payload = {
            message: message,
            conversation_id: this.conversationId,
            runtime_context: runtimeContext
        };

        this.ws.send(JSON.stringify(payload));
    }

    /**
     * Disconnect from the WebSocket
     */
    disconnect() {
        if (this.ws) {
            this.ws.close();
            this.ws = null;
            this.connected = false;
        }
    }

    /**
     * Start a new conversation
     */
    newConversation() {
        this.conversationId = null;
    }
}

// ==========================================
// USAGE EXAMPLES
// ==========================================

// Example 1: Basic Chat Integration
function example1_BasicChat() {
    const chat = new AgentChatClient({
        apiUrl: 'ws://localhost:8000',
        agentId: '507f1f77bcf86cd799439011',
        token: 'your-jwt-token-here',

        onMessage: (data) => {
            if (data.type === 'token') {
                // Append token to chat UI
                appendToChat(data.content);
            } else if (data.type === 'complete') {
                // Response complete
                console.log('Response complete');
            } else if (data.type === 'error') {
                // Handle error
                showError(data.message);
            }
        },

        onConnect: () => {
            console.log('Connected! Ready to chat.');
            enableChatInput();
        },

        onDisconnect: () => {
            console.log('Disconnected');
            disableChatInput();
        }
    });

    // Connect
    chat.connect();

    // Send message
    document.getElementById('sendBtn').addEventListener('click', () => {
        const message = document.getElementById('messageInput').value;
        chat.sendMessage(message);
    });
}

// Example 2: React Integration
function example2_ReactComponent() {
    const React = window.React; // Assuming React is loaded

    const ChatComponent = () => {
        const [messages, setMessages] = React.useState([]);
        const [connected, setConnected] = React.useState(false);
        const [currentMessage, setCurrentMessage] = React.useState('');
        const chatRef = React.useRef(null);

        React.useEffect(() => {
            const chat = new AgentChatClient({
                apiUrl: 'ws://localhost:8000',
                agentId: process.env.REACT_APP_AGENT_ID,
                token: localStorage.getItem('jwt_token'),

                onMessage: (data) => {
                    if (data.type === 'token') {
                        // Append to last message
                        setMessages(prev => {
                            const updated = [...prev];
                            const lastMsg = updated[updated.length - 1];
                            if (lastMsg && lastMsg.role === 'assistant') {
                                lastMsg.content += data.content;
                            } else {
                                updated.push({ role: 'assistant', content: data.content });
                            }
                            return updated;
                        });
                    }
                },

                onConnect: () => setConnected(true),
                onDisconnect: () => setConnected(false)
            });

            chatRef.current = chat;
            chat.connect();

            return () => chat.disconnect();
        }, []);

        const sendMessage = () => {
            if (!currentMessage.trim()) return;

            // Add user message to UI
            setMessages(prev => [...prev, { role: 'user', content: currentMessage }]);

            // Send to agent
            chatRef.current.sendMessage(currentMessage);
            setCurrentMessage('');
        };

        return (
            <div className="chat-container">
                <div className="messages">
                    {messages.map((msg, i) => (
                        <div key={i} className={`message ${msg.role}`}>
                            {msg.content}
                        </div>
                    ))}
                </div>
                <div className="input-area">
                    <input
                        type="text"
                        value={currentMessage}
                        onChange={(e) => setCurrentMessage(e.target.value)}
                        onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                        disabled={!connected}
                    />
                    <button onClick={sendMessage} disabled={!connected}>
                        Send
                    </button>
                </div>
            </div>
        );
    };

    return ChatComponent;
}

// Example 3: With Runtime Context
function example3_WithContext() {
    const chat = new AgentChatClient({
        apiUrl: 'ws://localhost:8000',
        agentId: '507f1f77bcf86cd799439011',
        token: 'your-jwt-token',
        onMessage: handleMessage
    });

    chat.connect();

    // Send message with runtime context
    chat.sendMessage(
        "What's my engagement rate?",
        {
            selected_metric: 'engagement',
            time_period: 'last_30_days',
            platform: 'instagram'
        }
    );
}

// Example 4: Streaming to Custom UI
function example4_CustomStreaming() {
    let currentResponse = '';

    const chat = new AgentChatClient({
        apiUrl: 'ws://localhost:8000',
        agentId: '507f1f77bcf86cd799439011',
        token: 'your-jwt-token',

        onMessage: (data) => {
            const responseDiv = document.getElementById('streaming-response');

            if (data.type === 'conversation_started') {
                currentResponse = '';
                responseDiv.innerHTML = '<div class="typing">Agent is thinking...</div>';
            }
            else if (data.type === 'token') {
                currentResponse += data.content;

                // Update UI with markdown rendering (if using marked.js)
                if (window.marked) {
                    responseDiv.innerHTML = marked.parse(currentResponse);
                } else {
                    responseDiv.textContent = currentResponse;
                }

                // Auto-scroll
                responseDiv.scrollTop = responseDiv.scrollHeight;
            }
            else if (data.type === 'complete') {
                // Add to message history
                saveToHistory({
                    role: 'assistant',
                    content: currentResponse,
                    timestamp: new Date()
                });
            }
        }
    });

    chat.connect();
}

// Example 5: Error Handling
function example5_ErrorHandling() {
    const chat = new AgentChatClient({
        apiUrl: 'ws://localhost:8000',
        agentId: '507f1f77bcf86cd799439011',
        token: 'your-jwt-token',

        onMessage: (data) => {
            if (data.type === 'error') {
                // Handle different error types
                if (data.message.includes('required variable')) {
                    // Show variable setup UI
                    showVariableSetup();
                } else if (data.message.includes('rate limit')) {
                    // Show rate limit message
                    showRateLimitWarning();
                } else {
                    // Generic error
                    showError(data.message);
                }
            }
        },

        onError: (error) => {
            console.error('WebSocket error:', error);
            showConnectionError();
        },

        onDisconnect: (event) => {
            if (event.code === 1008) {
                // Policy violation (auth error)
                showAuthError();
                redirectToLogin();
            } else {
                // Try to reconnect
                setTimeout(() => {
                    chat.connect();
                }, 5000);
            }
        }
    });

    chat.connect();
}

// Example 6: TypeScript Type Definitions
const TypeScriptTypes = `
interface AgentChatConfig {
    apiUrl?: string;
    agentId: string;
    token: string;
    onMessage?: (data: MessageData) => void;
    onError?: (error: Error) => void;
    onConnect?: () => void;
    onDisconnect?: (event: CloseEvent) => void;
}

interface MessageData {
    type: 'conversation_started' | 'token' | 'complete' | 'error';
    conversationId?: string;
    content?: string;
    message?: string;
}

declare class AgentChatClient {
    constructor(config: AgentChatConfig);
    connect(): void;
    sendMessage(message: string, runtimeContext?: Record<string, any>): void;
    disconnect(): void;
    newConversation(): void;
}
`;

// Placeholder helper functions (implement based on your UI framework)
function appendToChat(content) { console.log('Append:', content); }
function enableChatInput() { console.log('Enable input'); }
function disableChatInput() { console.log('Disable input'); }
function showError(message) { console.error(message); }
function handleMessage(data) { console.log('Message:', data); }
function saveToHistory(msg) { console.log('Save:', msg); }
function showVariableSetup() { console.log('Show variable setup'); }
function showRateLimitWarning() { console.log('Rate limited'); }
function showConnectionError() { console.log('Connection error'); }
function showAuthError() { console.log('Auth error'); }
function redirectToLogin() { window.location.href = '/login'; }

// Export for use in modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = AgentChatClient;
}
