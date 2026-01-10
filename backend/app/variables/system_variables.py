"""
System variables provider.

Built-in platform variables that are always available:
- current_date: Current date (YYYY-MM-DD)
- current_datetime: Current datetime (ISO 8601)
- current_time: Current time (HH:MM:SS)
- current_year: Current year
- current_month: Current month name
- current_day: Current day of month
- current_weekday: Current day of week
- platform_name: Platform name
- platform_version: Platform version
"""
from datetime import datetime
from typing import Dict, Any


def get_system_variables() -> Dict[str, Any]:
    """
    Get system variables.

    These are built-in variables that are always available
    and automatically updated.

    Returns:
        Dictionary of system variables
    """
    now = datetime.utcnow()

    return {
        # Date/Time
        "current_date": now.strftime("%Y-%m-%d"),
        "current_datetime": now.isoformat() + "Z",
        "current_time": now.strftime("%H:%M:%S"),
        "current_timestamp": int(now.timestamp()),

        # Date components
        "current_year": now.year,
        "current_month": now.strftime("%B"),  # Full month name
        "current_month_number": now.month,
        "current_day": now.day,
        "current_weekday": now.strftime("%A"),  # Full day name
        "current_weekday_number": now.weekday(),

        # Platform info
        "platform_name": "AI Agent Platform",
        "platform_version": "1.0.0",

        # Common patterns
        "newline": "\n",
        "tab": "\t",
    }


def get_system_variables_for_conversation(
    conversation_id: str,
    user_id: str,
    agent_id: str,
    org_id: str
) -> Dict[str, Any]:
    """
    Get system variables with context IDs.

    Args:
        conversation_id: Current conversation ID
        user_id: Current user ID
        agent_id: Current agent ID
        org_id: Organization ID

    Returns:
        Dictionary of system variables with IDs
    """
    variables = get_system_variables()

    # Add context IDs
    variables.update({
        "conversation_id": conversation_id,
        "user_id": user_id,
        "agent_id": agent_id,
        "org_id": org_id,
    })

    return variables
