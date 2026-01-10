"""
WebSocket connection manager.

Manages WebSocket connections for chat endpoints with:
- Connection lifecycle
- Rate limiting
- Message broadcasting
- Connection tracking
"""
import logging
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections.

    Tracks active connections and provides methods for
    sending messages and managing connection lifecycle.
    """

    def __init__(self):
        """Initialize connection manager."""
        # Map of user_id -> Set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Map of WebSocket -> user_id for reverse lookup
        self.connection_users: Dict[WebSocket, str] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        """
        Accept and track WebSocket connection.

        Args:
            websocket: WebSocket connection
            user_id: User ID
        """
        await websocket.accept()

        # Add to active connections
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()

        self.active_connections[user_id].add(websocket)
        self.connection_users[websocket] = user_id

        logger.info(f"WebSocket connected for user {user_id}. Total connections: {self.get_connection_count()}")

    def disconnect(self, websocket: WebSocket):
        """
        Remove WebSocket connection.

        Args:
            websocket: WebSocket connection to remove
        """
        user_id = self.connection_users.get(websocket)
        if not user_id:
            return

        # Remove from user's connections
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

        # Remove from connection map
        if websocket in self.connection_users:
            del self.connection_users[websocket]

        logger.info(f"WebSocket disconnected for user {user_id}. Total connections: {self.get_connection_count()}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """
        Send message to specific WebSocket connection.

        Args:
            message: Message dictionary (will be JSON encoded)
            websocket: Target WebSocket connection
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            self.disconnect(websocket)

    async def send_personal_text(self, text: str, websocket: WebSocket):
        """
        Send text to specific WebSocket connection.

        Args:
            text: Text message
            websocket: Target WebSocket connection
        """
        try:
            await websocket.send_text(text)
        except Exception as e:
            logger.error(f"Error sending text: {e}")
            self.disconnect(websocket)

    async def broadcast_to_user(self, message: dict, user_id: str):
        """
        Broadcast message to all connections for a user.

        Args:
            message: Message dictionary
            user_id: Target user ID
        """
        if user_id not in self.active_connections:
            return

        connections = list(self.active_connections[user_id])
        for websocket in connections:
            await self.send_personal_message(message, websocket)

    def get_connection_count(self) -> int:
        """
        Get total number of active connections.

        Returns:
            Total connection count
        """
        return sum(len(conns) for conns in self.active_connections.values())

    def get_user_connection_count(self, user_id: str) -> int:
        """
        Get number of connections for a specific user.

        Args:
            user_id: User ID

        Returns:
            Connection count for user
        """
        if user_id not in self.active_connections:
            return 0
        return len(self.active_connections[user_id])


# Global connection manager instance
ws_manager = ConnectionManager()
