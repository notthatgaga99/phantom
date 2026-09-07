"""
Guarded LLM Client - Version 2.0 with Comprehensive Guardrails

This is a guarded version of LLMClient that includes:
- Input validation and sanitization
- Output validation and filtering
- Hallucination detection
- Rate limiting
- Token limiting
- Response caching (optional)
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import sys

# Add training directory to path for guardrails
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "training"))

from shared.llm.llm_client import LLMClient, get_llm_client
from shared.config import get_config

logger = logging.getLogger(__name__)

# Import guardrails (with fallback if not available)
try:
    from comprehensive_guardrails_system import (
        ComprehensiveGuardrails,
        GuardedELIClient
    )
    GUARDRAILS_AVAILABLE = True
except ImportError:
    logger.warning("Guardrails not available. Install from training/comprehensive_guardrails_system.py")
    GUARDRAILS_AVAILABLE = False


class GuardedLLMClient(LLMClient):
    """
    Guarded version of LLMClient with comprehensive security and quality guardrails.
    
    This version adds:
    - Input validation (prompt injection, code injection)
    - Output validation (harmful content, PII)
    - Hallucination detection
    - Rate limiting
    - Token limiting
    - Optional response caching
    """
    
    def __init__(self, config: Dict[str, Any] = None, enable_guardrails: bool = True, enable_caching: bool = True):
        """Initialize guarded LLM client.
        
        Args:
            config: Optional configuration dictionary
            enable_guardrails: Enable guardrails (default: True)
            enable_caching: Enable response caching (default: True)
        """
        # Initialize base LLM client
        super().__init__(config)
        
        self.enable_guardrails = enable_guardrails and GUARDRAILS_AVAILABLE
        self.enable_caching = enable_caching
        
        # Initialize guardrails if available
        if self.enable_guardrails:
            try:
                from comprehensive_guardrails_system import (
                    ComprehensiveGuardrails,
                    ResponseCache
                )
                self.guardrails = ComprehensiveGuardrails()
                if enable_caching:
                    self.cache = ResponseCache(ttl_seconds=3600)  # 1 hour cache
                else:
                    self.cache = None
                logger.info("Guardrails enabled for LLM client")
            except Exception as e:
                logger.warning(f"Failed to initialize guardrails: {e}")
                self.enable_guardrails = False
                self.guardrails = None
                self.cache = None
        else:
            self.guardrails = None
            self.cache = None
            if not GUARDRAILS_AVAILABLE:
                logger.warning("Guardrails not available - running without guardrails")
    
    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        verbose: bool = True,
        max_tokens: Optional[int] = None,
        user_id: str = "default",
        context: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate text with guardrails.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Optional temperature override
            verbose: Whether to use verbose mode
            max_tokens: Optional max tokens override
            user_id: User ID for rate limiting (default: "default")
            context: Optional context for hallucination detection
            **kwargs: Additional arguments
            
        Returns:
            Generated text (or error message if blocked)
        """
        # Check cache first
        if self.enable_caching and self.cache:
            cached_response = self.cache.get(prompt, system_prompt)
            if cached_response:
                logger.info("Cache hit - returning cached response")
                return cached_response
        
        # Apply guardrails if enabled
        if self.enable_guardrails and self.guardrails:
            # Sanitize input
            sanitized_prompt = self.guardrails.input_guardrails.sanitize_input(prompt)
            
            # Validate request
            allowed, errors = self.guardrails.validate_request(
                sanitized_prompt,
                system_prompt,
                user_id
            )
            
            if not allowed:
                error_msg = f"Request blocked by guardrails: {', '.join(errors)}"
                logger.warning(error_msg)
                raise ValueError(error_msg)
        
        # Generate response using base class
        try:
            response = super().generate_text(
                prompt=sanitized_prompt if self.enable_guardrails else prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                verbose=verbose,
                max_tokens=max_tokens
            )
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            raise
        
        # Apply output guardrails if enabled
        if self.enable_guardrails and self.guardrails:
            # Validate response
            response_allowed, response_errors, metadata = self.guardrails.validate_response(
                response,
                context
            )
            
            if not response_allowed:
                error_msg = f"Response blocked by guardrails: {', '.join(response_errors)}"
                logger.warning(error_msg)
                raise ValueError(error_msg)
            
            # Filter response
            filtered_response = self.guardrails.output_guardrails.filter_output(response)
            
            # Check for warnings
            if response_errors:
                logger.warning(f"Response warnings: {', '.join(response_errors)}")
            
            # Check confidence
            if metadata.get('confidence', 1.0) < 0.4:
                logger.warning(f"Low confidence response: {metadata.get('confidence', 0):.2f}")
            
            response = filtered_response
        
        # Cache response if enabled
        if self.enable_caching and self.cache:
            self.cache.set(prompt, system_prompt, response)
        
        return response
    
    def get_guardrail_stats(self) -> Dict[str, Any]:
        """Get guardrail statistics."""
        if not self.enable_guardrails or not self.guardrails:
            return {"guardrails_enabled": False}
        
        stats = {
            "guardrails_enabled": True,
            "cache_enabled": self.cache is not None,
        }
        
        # Add rate limiter stats
        if hasattr(self.guardrails.rate_limiter, 'requests'):
            stats["rate_limiter"] = {
                "active_users": len(self.guardrails.rate_limiter.requests)
            }
        
        # Add token limiter stats
        if hasattr(self.guardrails.token_limiter, 'daily_usage'):
            stats["token_limiter"] = {
                "active_users": len(self.guardrails.token_limiter.daily_usage)
            }
        
        return stats


def get_guarded_llm_client(
    config: Dict[str, Any] = None,
    enable_guardrails: bool = True,
    enable_caching: bool = True
) -> GuardedLLMClient:
    """Get guarded LLM client instance.
    
    Args:
        config: Optional configuration dictionary
        enable_guardrails: Enable guardrails (default: True)
        enable_caching: Enable response caching (default: True)
        
    Returns:
        GuardedLLMClient instance
    """
    return GuardedLLMClient(config, enable_guardrails, enable_caching)


# For backward compatibility - can replace get_llm_client with this
def get_llm_client_guarded(
    config: Dict[str, Any] = None,
    enable_guardrails: bool = True,
    enable_caching: bool = True
) -> GuardedLLMClient:
    """Get guarded LLM client (alias for get_guarded_llm_client)."""
    return get_guarded_llm_client(config, enable_guardrails, enable_caching)
