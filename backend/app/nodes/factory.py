"""
Node factory for creating and managing workflow nodes.

Implements the factory pattern to allow dynamic node creation
and registration of new node types.
"""
import logging
from typing import Dict, Type, List, Optional, Any
from abc import ABC, abstractmethod

from .interfaces import INode, NodeConfiguration, NodeCategory

logger = logging.getLogger(__name__)


class NodeFactory(ABC):
    """
    Abstract base class for node factories.
    
    Each node type should have its own factory implementation
    that knows how to create instances of that node.
    """
    
    @abstractmethod
    def create_node(self, config: Dict[str, Any]) -> INode:
        """
        Create a node instance from configuration.
        
        Args:
            config: Node configuration dictionary
            
        Returns:
            Node instance
        """
        pass
    
    @abstractmethod
    def get_node_type(self) -> str:
        """Get the node type this factory creates."""
        pass
    
    @abstractmethod
    def get_node_config(self) -> NodeConfiguration:
        """Get the node configuration schema."""
        pass


class BaseNodeFactory(NodeFactory):
    """
    Base implementation of NodeFactory.
    
    Provides common functionality for node factories.
    """
    
    def __init__(self, node_class: Type[INode], node_config: NodeConfiguration):
        """
        Initialize base node factory.
        
        Args:
            node_class: Node class to instantiate
            node_config: Node configuration schema
        """
        self.node_class = node_class
        self.node_config = node_config
    
    def create_node(self, config: Dict[str, Any]) -> INode:
        """Create node instance from configuration."""
        try:
            return self.node_class(config)
        except Exception as e:
            logger.error(f"Failed to create node of type {self.get_node_type()}: {e}")
            raise ValueError(f"Node creation failed: {e}")
    
    def get_node_type(self) -> str:
        """Get node type."""
        return self.node_config.type
    
    def get_node_config(self) -> NodeConfiguration:
        """Get node configuration schema."""
        return self.node_config


class NodeRegistry:
    """
    Registry for managing node factories and types.
    
    Provides centralized registration and discovery of node types.
    """
    
    def __init__(self):
        """Initialize node registry."""
        self._factories: Dict[str, NodeFactory] = {}
        self._node_configs: Dict[str, NodeConfiguration] = {}
        self._category_index: Dict[NodeCategory, List[str]] = {}
        self._tag_index: Dict[str, List[str]] = {}
    
    def register_factory(self, factory: NodeFactory) -> None:
        """
        Register a node factory.
        
        Args:
            factory: Node factory to register
        """
        node_type = factory.get_node_type()
        node_config = factory.get_node_config()
        
        if node_type in self._factories:
            logger.warning(f"Node type {node_type} already registered, overwriting")
        
        self._factories[node_type] = factory
        self._node_configs[node_type] = node_config
        
        # Update category index
        category = node_config.category
        if category not in self._category_index:
            self._category_index[category] = []
        if node_type not in self._category_index[category]:
            self._category_index[category].append(node_type)
        
        # Update tag index
        for tag in node_config.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = []
            if node_type not in self._tag_index[tag]:
                self._tag_index[tag].append(node_type)
        
        logger.info(f"Registered node factory: {node_type} ({category.value})")
    
    def unregister_factory(self, node_type: str) -> bool:
        """
        Unregister a node factory.
        
        Args:
            node_type: Node type to unregister
            
        Returns:
            True if successfully unregistered
        """
        if node_type not in self._factories:
            return False
        
        # Remove from factories
        del self._factories[node_type]
        
        # Remove from configs
        if node_type in self._node_configs:
            node_config = self._node_configs[node_type]
            del self._node_configs[node_type]
            
            # Update category index
            category = node_config.category
            if category in self._category_index:
                if node_type in self._category_index[category]:
                    self._category_index[category].remove(node_type)
                if not self._category_index[category]:
                    del self._category_index[category]
            
            # Update tag index
            for tag in node_config.tags:
                if tag in self._tag_index:
                    if node_type in self._tag_index[tag]:
                        self._tag_index[tag].remove(node_type)
                    if not self._tag_index[tag]:
                        del self._tag_index[tag]
        
        logger.info(f"Unregistered node factory: {node_type}")
        return True
    
    def create_node(self, node_type: str, config: Dict[str, Any]) -> INode:
        """
        Create a node instance.
        
        Args:
            node_type: Type of node to create
            config: Node configuration
            
        Returns:
            Node instance
            
        Raises:
            ValueError: If node type not registered
        """
        if node_type not in self._factories:
            available_types = list(self._factories.keys())
            raise ValueError(f"Unknown node type: {node_type}. Available types: {available_types}")
        
        factory = self._factories[node_type]
        return factory.create_node(config)
    
    def get_node_config(self, node_type: str) -> Optional[NodeConfiguration]:
        """
        Get node configuration schema.
        
        Args:
            node_type: Node type
            
        Returns:
            Node configuration or None if not found
        """
        return self._node_configs.get(node_type)
    
    def get_all_node_configs(self) -> Dict[str, NodeConfiguration]:
        """Get all registered node configurations."""
        return self._node_configs.copy()
    
    def get_node_types_by_category(self, category: NodeCategory) -> List[str]:
        """
        Get node types by category.
        
        Args:
            category: Node category
            
        Returns:
            List of node types in category
        """
        return self._category_index.get(category, []).copy()
    
    def get_node_types_by_tag(self, tag: str) -> List[str]:
        """
        Get node types by tag.
        
        Args:
            tag: Tag to search for
            
        Returns:
            List of node types with tag
        """
        return self._tag_index.get(tag, []).copy()
    
    def search_nodes(self, query: str | None = "", category: Optional[NodeCategory] = None, 
                    tags: Optional[List[str]] = None) -> List[NodeConfiguration]:
        """
        Search for nodes.
        
        Args:
            query: Search query for name/description
            category: Filter by category
            tags: Filter by tags (must match all)
            
        Returns:
            List of matching node configurations
        """
        results = []
        
        for node_type, config in self._node_configs.items():
            # Category filter
            if category and config.category != category:
                continue
            
            # Tags filter (must match all provided tags)
            if tags:
                if not all(tag in config.tags for tag in tags):
                    continue
            
            # Text search
            if query:
                query_lower = query.lower()
                if (query_lower not in config.name.lower() and 
                    query_lower not in config.description.lower()):
                    continue
            
            results.append(config)
        
        return results
    
    def is_registered(self, node_type: str) -> bool:
        """
        Check if a node type is registered.
        
        Args:
            node_type: Node type to check
            
        Returns:
            True if registered
        """
        return node_type in self._factories
    
    def get_registered_types(self) -> List[str]:
        """Get list of all registered node types."""
        return list(self._factories.keys())
    
    def get_categories(self) -> List[NodeCategory]:
        """Get list of all categories with registered nodes."""
        return list(self._category_index.keys())
    
    def get_tags(self) -> List[str]:
        """Get list of all tags used by registered nodes."""
        return list(self._tag_index.keys())


# Global node registry instance
_node_registry: Optional[NodeRegistry] = None


def get_node_registry() -> NodeRegistry:
    """
    Get the global node registry instance.
    
    Returns:
        NodeRegistry instance
    """
    global _node_registry
    if _node_registry is None:
        _node_registry = NodeRegistry()
    return _node_registry


def register_node_factory(factory: NodeFactory) -> None:
    """
    Register a node factory with the global registry.
    
    Args:
        factory: Node factory to register
    """
    registry = get_node_registry()
    registry.register_factory(factory)


def create_node(node_type: str, config: Dict[str, Any]) -> INode:
    """
    Create a node using the global registry.
    
    Args:
        node_type: Type of node to create
        config: Node configuration
        
    Returns:
        Node instance
    """
    registry = get_node_registry()
    return registry.create_node(node_type, config)


def get_node_config(node_type: str) -> Optional[NodeConfiguration]:
    """
    Get node configuration using the global registry.
    
    Args:
        node_type: Node type
        
    Returns:
        Node configuration or None
    """
    registry = get_node_registry()
    return registry.get_node_config(node_type)