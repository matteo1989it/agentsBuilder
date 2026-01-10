#!/bin/bash

# Setup Test Agent for Chat UI
# This script creates a simple test agent for the chat UI

set -e

echo "🤖 AI Agent Platform - Test Agent Setup"
echo "========================================"
echo ""

# Check if jq is available
if ! command -v jq &> /dev/null; then
    echo "⚠️  Warning: 'jq' not found. Install it for better JSON handling."
    echo "   On Ubuntu/Debian: sudo apt-get install jq"
    echo "   On macOS: brew install jq"
    echo ""
fi

# Configuration
API_URL="${API_URL:-http://localhost:8000}"

# Get JWT token
echo "📝 Please provide your JWT token from LogTo:"
echo "(Press Ctrl+D when done, or Ctrl+C to cancel)"
echo ""
read -r JWT_TOKEN

if [ -z "$JWT_TOKEN" ]; then
    echo "❌ JWT token is required"
    exit 1
fi

echo ""
echo "🔍 Getting user info..."

# Get current user
USER_RESPONSE=$(curl -s -X GET "$API_URL/api/users/me" \
    -H "Authorization: Bearer $JWT_TOKEN" \
    -H "Content-Type: application/json")

if echo "$USER_RESPONSE" | grep -q "detail"; then
    echo "❌ Failed to get user info:"
    echo "$USER_RESPONSE"
    exit 1
fi

# Extract org_id
if command -v jq &> /dev/null; then
    ORG_ID=$(echo "$USER_RESPONSE" | jq -r '.org_id')
    USER_EMAIL=$(echo "$USER_RESPONSE" | jq -r '.email')
    echo "✅ User: $USER_EMAIL"
    echo "✅ Organization ID: $ORG_ID"
else
    echo "✅ User info retrieved"
    echo "$USER_RESPONSE"
    echo ""
    echo "📝 Please enter your Organization ID from the response above:"
    read -r ORG_ID
fi

echo ""
echo "🎨 Creating test agent..."

# Create test agent
AGENT_RESPONSE=$(curl -s -X POST "$API_URL/api/agents" \
    -H "Authorization: Bearer $JWT_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{
        "org_id": "'"$ORG_ID"'",
        "name": "Test Chat Assistant",
        "type": "single",
        "system_prompt_template": "You are a helpful AI assistant created for testing.\n\nUser: {{user.name}}\nToday: {{system.current_date}}\nTime: {{system.current_time}}\n\nBe friendly, concise, and helpful. Feel free to use the current date/time information in your responses.",
        "model_config": {
            "provider": "openai",
            "model": "gpt-4-turbo-preview",
            "temperature": 0.7
        },
        "tools": [],
        "required_user_variables": [],
        "optional_user_variables": ["name", "timezone"],
        "agent_variables": {}
    }')

if echo "$AGENT_RESPONSE" | grep -q "detail"; then
    echo "❌ Failed to create agent:"
    echo "$AGENT_RESPONSE"
    exit 1
fi

# Extract agent ID
if command -v jq &> /dev/null; then
    AGENT_ID=$(echo "$AGENT_RESPONSE" | jq -r '._id')
    AGENT_NAME=$(echo "$AGENT_RESPONSE" | jq -r '.name')
    echo "✅ Agent created: $AGENT_NAME"
    echo "✅ Agent ID: $AGENT_ID"
else
    echo "✅ Agent created!"
    echo "$AGENT_RESPONSE"
    echo ""
    echo "📝 Please copy the Agent ID (_id) from the response above"
fi

echo ""
echo "👤 Setting up user variables..."

# Set user variables
USER_VAR_RESPONSE=$(curl -s -X PUT "$API_URL/api/variables/user/me" \
    -H "Authorization: Bearer $JWT_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{
        "variables": {
            "name": "Test User",
            "timezone": "UTC"
        }
    }')

if echo "$USER_VAR_RESPONSE" | grep -q "detail"; then
    echo "⚠️  Warning: Failed to set user variables (non-critical)"
else
    echo "✅ User variables set"
fi

echo ""
echo "✨ Setup Complete!"
echo "=================="
echo ""
echo "📋 Your Configuration:"
echo "   API URL:  $API_URL"
if [ -n "$AGENT_ID" ]; then
    echo "   Agent ID: $AGENT_ID"
fi
echo ""
echo "🚀 Next Steps:"
echo "   1. Open test-ui/chat.html in your browser"
echo "   2. Paste your JWT token"
if [ -n "$AGENT_ID" ]; then
    echo "   3. Paste Agent ID: $AGENT_ID"
else
    echo "   3. Paste the Agent ID from above"
fi
echo "   4. Click 'Connect to Agent'"
echo "   5. Start chatting!"
echo ""
echo "💡 Tip: Save your JWT token and Agent ID for future tests"
echo ""
