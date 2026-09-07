"""Security utilities following OWASP Top 10 best practices."""

import logging
import re
from typing import Optional
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from ..config import get_config

logger = logging.getLogger(__name__)


def validate_api_key(api_key: Optional[str] = None) -> bool:
    """Validate API key against configured secret.
    
    Args:
        api_key: API key to validate
        
    Returns:
        True if valid, False otherwise
    """
    config = get_config()
    expected_key = config.get("api.api_key") or config.get("api_key")
    
    if not expected_key:
        # No API key configured, allow all requests (development mode)
        logger.warning("No API key configured - allowing all requests")
        return True
    
    if not api_key:
        return False
    
    return api_key == expected_key


def sanitize_input(text: str, max_length: int = 10000) -> str:
    """Sanitize user input to prevent injection attacks.
    
    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized text
    """
    if not isinstance(text, str):
        return ""
    
    # Truncate to max length
    if len(text) > max_length:
        text = text[:max_length]
        logger.warning(f"Input truncated to {max_length} characters")
    
    # Remove null bytes
    text = text.replace("\x00", "")
    
    # Remove control characters (except newlines and tabs)
    text = re.sub(r"[\x00-\x08\x0B-\x0C\x0E-\x1F]", "", text)
    
    return text


def get_api_key_header():
    """Get API key header security scheme.
    
    Returns:
        APIKeyHeader instance
    """
    return APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: Optional[str] = Security(get_api_key_header())) -> Optional[str]:
    """Verify API key for FastAPI dependency injection.
    
    Args:
        api_key: API key from header
        
    Returns:
        API key if valid, None if no key required
        
    Raises:
        HTTPException if invalid
    """
    config = get_config()
    expected_key = config.get("api.api_key") or config.get("api_key")
    
    # If no API key is configured, allow all requests (development mode)
    if not expected_key or expected_key == "":
        return None
    
    # If API key is configured, validate it
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )
    
    if api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )
    
    return api_key

