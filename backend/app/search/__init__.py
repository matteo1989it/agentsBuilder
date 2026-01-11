"""
Conversation search module using ElasticSearch.

Provides full-text search across conversation messages with:
- Date-based index sharding (conversations-YYYY-MM)
- Full-text search on message content
- Filtering by agent, user, date range
- Highlighting of search matches
"""
