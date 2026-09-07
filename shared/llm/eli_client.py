"""Ericsson Language Intelligence (ELI) API Client for Exude 2.0."""

import logging
import time
import httpx
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class ELIClient:
    """Client for Ericsson Language Intelligence (ELI) API.
    
    Supports both API Key and JWT authentication methods.
    """
    
    # Optional enterprise LLM gateway (placeholder — not used when provider is ollama)
    ELI_GATEWAY_URL = "https://llm.example.invalid"
    ELI_API_URL = "https://llm.example.invalid"
    
    # Available models
    AVAILABLE_MODELS = {
        "mistral-24b": "Mistral-24b by MistralAI, deployed in 4-bit",
        "qwen2.5-14b": "Qwen2.5-14b by Alibaba, deployed in 4-bit",
        "qwen3-14b": "Qwen3-14b by Alibaba, deployed in 4-bit",
        "mistral3.2-24b": "Mistral3.2-24b by MistralAI, deployed in 4-bit"
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        cf_access_client_id: Optional[str] = None,
        cf_access_client_secret: Optional[str] = None,
        client_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        model: str = "mistral3.2-24b",
        timeout: int = 300
    ):
        """Initialize ELI client.
        
        Args:
            api_key: ELI API key (for API key authentication)
            cf_access_client_id: Cloudflare Access Client ID (for API key method)
            cf_access_client_secret: Cloudflare Access Client Secret (for API key method)
            client_id: Azure AD Application (client) ID (for JWT method)
            tenant_id: Azure AD Directory (tenant) ID (for JWT method)
            client_secret: Azure AD Client Secret (for JWT method)
            model: Model ID to use (default: mistral3.2-24b)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.cf_access_client_id = cf_access_client_id
        self.cf_access_client_secret = cf_access_client_secret
        self.client_id = client_id
        self.tenant_id = tenant_id
        self.client_secret = client_secret
        self.model = model
        self.timeout = timeout
        
        # JWT token management
        self.jwt_token = None
        self.jwt_expiry = None
        
        # API timing tracking
        self.api_timings = []  # List of (timestamp, duration, model) tuples
        
        # Determine authentication method
        if client_id and tenant_id and client_secret:
            self.auth_method = "jwt"
            logger.info("ELI client initialized with JWT authentication")
        elif api_key and cf_access_client_id and cf_access_client_secret:
            self.auth_method = "api_key"
            logger.info("ELI client initialized with API key authentication")
        else:
            raise ValueError(
                "Either provide (client_id, tenant_id, client_secret) for JWT auth "
                "or (api_key, cf_access_client_id, cf_access_client_secret) for API key auth"
            )
        
        # Validate model
        if model not in self.AVAILABLE_MODELS:
            logger.warning(f"Model {model} not in available models. Using mistral3.2-24b")
            self.model = "mistral3.2-24b"
    
    def _get_jwt_token(self) -> str:
        """Get JWT token from Microsoft Graph API.
        
        Returns:
            JWT access token
        """
        # Check if token is still valid
        if self.jwt_token and self.jwt_expiry:
            if datetime.now() < self.jwt_expiry - timedelta(minutes=5):  # Renew 5 min before expiry
                return self.jwt_token
        
        # Get new token
        logger.info("Fetching new JWT token from Microsoft Graph API")
        
        SCOPE = "e10ddc1e-3ef0-44b9-a4fe-1256fdaee51d/.default"
        GRANT_TYPE = "client_credentials"
        MS_TOKEN_URL = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        data = {
            "client_id": self.client_id,
            "scope": SCOPE,
            "client_secret": self.client_secret,
            "grant_type": GRANT_TYPE
        }
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(MS_TOKEN_URL, headers=headers, data=data)
                resp.raise_for_status()
                
                token_data = resp.json()
                self.jwt_token = token_data["access_token"]
                
                # Calculate expiry (default to 1 hour if not provided)
                expires_in = token_data.get("expires_in", 3600)
                self.jwt_expiry = datetime.now() + timedelta(seconds=expires_in)
                
                logger.info(f"JWT token obtained, expires at {self.jwt_expiry}")
                return self.jwt_token
        
        except Exception as e:
            logger.error(f"Failed to get JWT token: {e}")
            raise
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for API request.
        
        Returns:
            Dictionary of headers
        """
        headers = {
            "accept": "application/json",
            "Content-Type": "application/json"
        }
        
        if self.auth_method == "jwt":
            token = self._get_jwt_token()
            headers["Authorization"] = f"Bearer {token}"
        elif self.auth_method == "api_key":
            # DESIGN DECISION: Use Bearer token format for API key (verified working)
            # Tested: Authorization: Bearer {api_key} works correctly
            # Cloudflare Access headers are required for gateway access
            headers["Authorization"] = f"Bearer {self.api_key}"
            headers["CF-Access-Client-Id"] = self.cf_access_client_id
            headers["CF-Access-Client-Secret"] = self.cf_access_client_secret
        
        return headers
    
    def list_models(self) -> List[Dict[str, str]]:
        """List available models.
        
        Returns:
            List of available models with IDs and descriptions
        """
        try:
            headers = self._get_headers()
            
            # DESIGN DECISION: Disable SSL verification for corporate environments
            with httpx.Client(timeout=self.timeout, verify=False) as client:
                resp = client.get(
                    f"{self.ELI_API_URL}/api/v1/llm/list",
                    headers=headers
                )
                resp.raise_for_status()
                result = resp.json()
                
                # DESIGN DECISION: Handle ELI response format
                # ELI returns: {"message": "...", "status": "success", "models": [...]}
                if "models" in result and isinstance(result["models"], list):
                    # Convert to standard format
                    return [
                        {"id": model_id, "description": self.AVAILABLE_MODELS.get(model_id, "No description")}
                        for model_id in result["models"]
                    ]
                else:
                    # Fallback: return as-is if different format
                    return result
        
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            # Return static list as fallback
            return [
                {"id": model_id, "description": desc}
                for model_id, desc in self.AVAILABLE_MODELS.items()
            ]
    
    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 8192,  # DESIGN DECISION: Increased for 24B models (can handle more)
        stream: bool = False
    ) -> str:
        """Generate text using ELI API.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            
        Returns:
            Generated text
        """
        # Start timing
        api_start_time = time.time()
        
        try:
            headers = self._get_headers()
            
            # Build prompt - ELI API expects "prompt" field, not "messages"
            # Combine system prompt and user prompt into a single prompt string
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            else:
                full_prompt = prompt
            
            # Build request payload
            # ELI API expects: {"prompt": "...", "model": "...", "max_new_tokens": ..., "temperature": ..., "stream": ...}
            payload = {
                "prompt": full_prompt,
                "model": self.model,
                "max_new_tokens": max_tokens,  # ELI API uses max_new_tokens, not max_tokens
                "temperature": temperature,
                "stream": stream
            }
            
            # Log payload structure for debugging
            logger.debug(f"ELI API payload structure: model={self.model}, has_prompt={'prompt' in payload}, prompt_length={len(full_prompt)}, has_messages={'messages' in payload}")
            
            # DESIGN DECISION: Disable SSL verification for corporate environments
            # Corporate proxies often have certificate issues
            # WARNING: Only use in trusted corporate networks
            with httpx.Client(timeout=self.timeout, verify=False) as client:
                if stream:
                    # Handle streaming response
                    with client.stream(
                        "POST",
                        f"{self.ELI_API_URL}/api/v1/llm/generate",
                        headers=headers,
                        json=payload
                    ) as response:
                        response.raise_for_status()
                        full_text = ""
                        for line in response.iter_lines():
                            if line.startswith("data: "):
                                data = line[6:]  # Remove "data: " prefix
                                if data == "[DONE]":
                                    break
                                try:
                                    chunk = json.loads(data)
                                    if "choices" in chunk and len(chunk["choices"]) > 0:
                                        delta = chunk["choices"][0].get("delta", {})
                                        content = delta.get("content", "")
                                        if content:
                                            full_text += content
                                except json.JSONDecodeError:
                                    continue
                        return full_text
                else:
                    # Handle non-streaming response
                    request_start = time.time()
                    resp = client.post(
                        f"{self.ELI_API_URL}/api/v1/llm/generate",
                        headers=headers,
                        json=payload
                    )
                    request_time = time.time() - request_start
                    resp.raise_for_status()
                    
                    result = resp.json()
                    
                    # Calculate total API time
                    api_total_time = time.time() - api_start_time
                    
                    # Store timing information
                    self.api_timings.append({
                        "timestamp": datetime.now().isoformat(),
                        "request_time": request_time,
                        "total_time": api_total_time,
                        "model": self.model,
                        "prompt_length": len(prompt),
                        "response_length": len(result.get("choices", [{}])[0].get("message", {}).get("content", "")) if "choices" in result else 0
                    })
                    
                    # Log timing information
                    logger.info(f"ELI API call timing - Request: {request_time:.2f}s, Total: {api_total_time:.2f}s, Model: {self.model}")
                    
                    # DESIGN DECISION: Handle ELI API response format
                    # ELI API returns: {"completions": ["response text"], "message": "...", "status": "success"}
                    # The "completions" field is a list of strings, not objects
                    
                    # Check for "completions" field first (ELI API format)
                    if "completions" in result and len(result["completions"]) > 0:
                        completion = result["completions"][0]
                        if isinstance(completion, str):
                            return completion
                        elif isinstance(completion, dict):
                            # Handle if it's an object (fallback)
                            if "text" in completion:
                                return completion["text"]
                            elif "content" in completion:
                                return completion["content"]
                    
                    # Check for "choices" field
                    if "choices" in result and len(result["choices"]) > 0:
                        choice = result["choices"][0]
                        if isinstance(choice, dict):
                            if "text" in choice:
                                return choice["text"]
                            elif "message" in choice and isinstance(choice["message"], dict):
                                return choice["message"].get("content", "")
                            elif "content" in choice:
                                return choice["content"]
                    
                    # Check direct fields
                    for field in ["text", "message", "response", "content"]:
                        if field in result:
                            value = result[field]
                            if isinstance(value, str):
                                return value
                            elif isinstance(value, dict) and "content" in value:
                                return value["content"]
                    
                    # Log full response for debugging
                    logger.warning(f"Unexpected response format. Full response: {json.dumps(result, indent=2)}")
                    return str(result)
        
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            raise
    
    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        temperature: float = 0.1
    ) -> Dict[str, Any]:
        """Generate structured JSON response.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            json_schema: Optional JSON schema for validation
            temperature: Sampling temperature
            
        Returns:
            Generated JSON as dictionary
        """
        # Add JSON instruction to system prompt
        json_instruction = "You must respond with valid JSON only. Do not include any text outside the JSON."
        if json_schema:
            json_instruction += f"\n\nJSON Schema:\n{json.dumps(json_schema, indent=2)}"
        
        if system_prompt:
            full_system_prompt = f"{system_prompt}\n\n{json_instruction}"
        else:
            full_system_prompt = json_instruction
        
        text = self.generate_text(prompt, full_system_prompt, temperature)
        
        # Parse JSON from response
        try:
            # Try to extract JSON from response (might have markdown code blocks)
            if "```json" in text:
                json_start = text.find("```json") + 7
                json_end = text.find("```", json_start)
                text = text[json_start:json_end].strip()
            elif "```" in text:
                json_start = text.find("```") + 3
                json_end = text.find("```", json_start)
                text = text[json_start:json_end].strip()
            
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON: {e}. Raw text: {text}")
            return {"error": "Failed to generate valid JSON", "raw_text": text}
    
    def generate_with_rag(
        self,
        query: str,
        context: List[str],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1
    ) -> str:
        """Generate response using RAG context.
        
        Args:
            query: User query
            context: List of retrieved context documents
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            
        Returns:
            Generated response with RAG context
        """
        # Format context
        context_text = "\n\n".join([f"Context {i+1}:\n{ctx}" for i, ctx in enumerate(context)])
        
        # Build prompt
        full_prompt = f"""Context Information:
{context_text}

User Question: {query}

Your Task: Provide a detailed answer that directly addresses the user's question. Use the context information above to support your response."""
        
        return self.generate_text(full_prompt, system_prompt, temperature)
    
    def get_timing_stats(self) -> Dict[str, Any]:
        """Get API timing statistics.
        
        Returns:
            Dictionary with timing statistics
        """
        if not self.api_timings:
            return {
                "total_calls": 0,
                "message": "No API calls made yet"
            }
        
        timings = self.api_timings
        request_times = [t["request_time"] for t in timings]
        total_times = [t["total_time"] for t in timings]
        
        return {
            "total_calls": len(timings),
            "avg_request_time": sum(request_times) / len(request_times),
            "min_request_time": min(request_times),
            "max_request_time": max(request_times),
            "avg_total_time": sum(total_times) / len(total_times),
            "min_total_time": min(total_times),
            "max_total_time": max(total_times),
            "total_time_all_calls": sum(total_times),
            "model": self.model,
            "recent_calls": timings[-10:] if len(timings) > 10 else timings
        }


# Global ELI client instance
_eli_client_instance: Optional[ELIClient] = None


def get_eli_client(config: Dict[str, Any] = None) -> ELIClient:
    """Get global ELI client instance.
    
    Args:
        config: Optional configuration dictionary with ELI settings
        
    Returns:
        ELIClient instance
    """
    global _eli_client_instance
    
    if _eli_client_instance is None:
        if config is None:
            from shared.config import get_config
            config = get_config()
        
        eli_config = config.get_section("eli") if hasattr(config, 'get_section') else config.get("eli", {})
        
        _eli_client_instance = ELIClient(
            api_key=eli_config.get("api_key"),
            cf_access_client_id=eli_config.get("cf_access_client_id"),
            cf_access_client_secret=eli_config.get("cf_access_client_secret"),
            client_id=eli_config.get("client_id"),
            tenant_id=eli_config.get("tenant_id"),
            client_secret=eli_config.get("client_secret"),
            model=eli_config.get("model", "mistral3.2-24b"),
            timeout=eli_config.get("timeout", 300)
        )
    
    return _eli_client_instance

