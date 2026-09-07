"""LangChain-based LLM client wrapper for efficient LLM interactions."""

import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import sys
from langchain_community.llms import Ollama
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from langchain_core.runnables import RunnablePassthrough

from shared.config import get_config

logger = logging.getLogger(__name__)

# Import guardrails (with fallback)
try:
    # Add training directory to path
    training_path = Path(__file__).parent.parent.parent / "training"
    if str(training_path) not in sys.path:
        sys.path.insert(0, str(training_path))
    
    from context_aware_guardrails import ContextAwareGuardrails
    from comprehensive_guardrails_system import ComprehensiveGuardrails, ResponseCache
    GUARDRAILS_AVAILABLE = True
except ImportError:
    logger.warning("Guardrails not available. Running without guardrails.")
    GUARDRAILS_AVAILABLE = False


class LLMClient:
    """Efficient LLM client supporting Ollama and Ericsson ELI API."""
    
    def __init__(self, config: Dict[str, Any] = None, enable_guardrails: bool = True, enable_caching: bool = True):
        """Initialize LLM client.
        
        Args:
            config: Optional configuration dictionary or ConfigLoader. If None, loads from global config.
            enable_guardrails: Enable context-aware guardrails (default: True)
            enable_caching: Enable response caching (default: True)
        """
        if config is None:
            config = get_config()
        
        # Handle both ConfigLoader objects and dict configs
        if hasattr(config, 'get_section'):
            # ConfigLoader object - get llm section
            llm_config = config.get_section("llm")
            # Ensure it's a dict for consistent access
            if not isinstance(llm_config, dict):
                llm_config = {}
        else:
            # Dict config - use directly
            llm_config = config if isinstance(config, dict) else {}
        
        # Extract values with defaults
        self.provider = llm_config.get("provider", "ollama")
        self.model_name = llm_config.get("model", "llama3.1:8b")
        self.base_url = llm_config.get("base_url", "http://localhost:11434")
        self.temperature = llm_config.get("temperature", 0.0)
        self.max_tokens = llm_config.get("max_tokens", 2048)
        self.timeout = llm_config.get("timeout", 300)
        
        # Initialize guardrails if available
        self.enable_guardrails = enable_guardrails and GUARDRAILS_AVAILABLE
        self.enable_caching = enable_caching
        
        if self.enable_guardrails:
            try:
                self.guardrails = ComprehensiveGuardrails()
                # Use improved context-aware input guardrails (fallback to basic if not available)
                try:
                    from improved_context_aware_guardrails import ImprovedContextAwareGuardrails
                    self.guardrails.input_guardrails = ImprovedContextAwareGuardrails()
                except ImportError:
                    from context_aware_guardrails import ContextAwareGuardrails
                    self.guardrails.input_guardrails = ContextAwareGuardrails()
                if enable_caching:
                    self.cache = ResponseCache(ttl_seconds=3600)
                else:
                    self.cache = None
                logger.info("Context-aware guardrails enabled for LLM client")
            except Exception as e:
                logger.warning(f"Failed to initialize guardrails: {e}")
                self.enable_guardrails = False
                self.guardrails = None
                self.cache = None
        else:
            self.guardrails = None
            self.cache = None
        
        # Initialize provider-specific client
        if self.provider == "eli":
            # Use Ericsson ELI API
            from .eli_client import get_eli_client
            self.llm = get_eli_client(config)
            logger.info(f"LLM client initialized with ELI API, model: {self.model_name}")
        else:
            # Use Ollama (default)
            self.llm = Ollama(
                model=self.model_name,
                base_url=self.base_url,
                temperature=self.temperature,
                timeout=self.timeout
            )
            logger.info(f"LLM client initialized with Ollama, model: {self.model_name}")
    
    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        verbose: bool = True,
        max_tokens: Optional[int] = None,
        user_id: str = "default",
        context: Optional[str] = None
    ) -> str:
        """Generate text from prompt with context-aware guardrails.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt for context
            temperature: Optional temperature override
            verbose: Whether to use verbose mode (default: True)
            max_tokens: Optional max tokens override
            user_id: User ID for rate limiting (default: "default")
            context: Optional context for better intent detection
            
        Returns:
            Generated text
        """
        # Check cache first
        if self.enable_caching and self.cache:
            cached_response = self.cache.get(prompt, system_prompt)
            if cached_response:
                logger.info("Cache hit - returning cached response")
                return cached_response
        
        # Apply context-aware guardrails if enabled
        if self.enable_guardrails and self.guardrails:
            # Validate request with context awareness
            allowed, errors = self.guardrails.validate_request(
                prompt,
                system_prompt,
                user_id
            )
            
            if not allowed:
                error_msg = f"Request blocked by guardrails: {', '.join(errors)}"
                logger.warning(error_msg)
                raise ValueError(error_msg)
            
            # Sanitize input
            prompt = self.guardrails.input_guardrails.sanitize_input(prompt)
        
        try:
            # Enhanced verbose system prompt
            if verbose and not system_prompt:
                default_system_prompt = """Your responses should be:
1. VERBOSE and DETAILED - provide comprehensive explanations
2. DIRECT - answer the user's question explicitly
3. THOROUGH - include relevant details, examples, and context
4. STRUCTURED - organize information clearly
5. ACTIONABLE - provide practical recommendations when applicable

Always directly address what the user asks. Be detailed and comprehensive in your responses."""
                system_prompt = default_system_prompt
            elif verbose and system_prompt:
                # Enhance existing system prompt with verbose instructions
                verbose_enhancement = """

RESPONSE REQUIREMENTS:
- Be VERBOSE and DETAILED in your response
- Directly answer the user's question
- Provide comprehensive explanations with examples
- Structure information clearly
- Include actionable recommendations when applicable"""
                system_prompt = system_prompt + verbose_enhancement
            
            # Use ELI client directly if provider is ELI
            if self.provider == "eli":
                temp = temperature if temperature is not None else self.temperature
                max_toks = max_tokens if max_tokens is not None else self.max_tokens
                return self.llm.generate_text(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temp,
                    max_tokens=max_toks
                )
            
            # Use LangChain for Ollama
            if system_prompt:
                template = ChatPromptTemplate.from_messages([
                    ("system", system_prompt),
                    ("human", "{prompt}")
                ])
            else:
                template = ChatPromptTemplate.from_messages([
                    ("human", "{prompt}")
                ])
            
            chain = template | self.llm | StrOutputParser()
            
            # Override temperature if provided
            if temperature is not None:
                self.llm.temperature = temperature
            
            # LangChain templates expect the prompt variable
            result = chain.invoke({"prompt": prompt})
            
            # Reset temperature
            if temperature is not None:
                self.llm.temperature = self.temperature
            
            # Apply output guardrails if enabled
            if self.enable_guardrails and self.guardrails:
                # Validate response
                response_allowed, response_errors, metadata = self.guardrails.validate_response(
                    result,
                    context
                )
                
                if not response_allowed:
                    error_msg = f"Response blocked by guardrails: {', '.join(response_errors)}"
                    logger.warning(error_msg)
                    raise ValueError(error_msg)
                
                # Filter response
                result = self.guardrails.output_guardrails.filter_output(result)
                
                # Check for warnings
                if response_errors:
                    logger.warning(f"Response warnings: {', '.join(response_errors)}")
            
            # Cache response if enabled
            if self.enable_caching and self.cache:
                self.cache.set(prompt, system_prompt, result)
            
            return result
        
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            raise
    
    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate structured JSON response.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt for context
            json_schema: Optional JSON schema for validation
            
        Returns:
            Generated JSON as dictionary
        """
        try:
            # Add JSON instruction to system prompt
            json_instruction = "You must respond with valid JSON only. Do not include any text outside the JSON."
            if system_prompt:
                full_system_prompt = f"{system_prompt}\n\n{json_instruction}"
            else:
                full_system_prompt = json_instruction
            
            template = ChatPromptTemplate.from_messages([
                ("system", full_system_prompt),
                ("human", "{prompt}")
            ])
            
            parser = JsonOutputParser()
            chain = template | self.llm | parser
            
            result = chain.invoke({"prompt": prompt})
            
            return result
        
        except Exception as e:
            logger.error(f"Error generating JSON: {e}")
            # Fallback to text generation and manual parsing
            text = self.generate_text(prompt, full_system_prompt)
            import json
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse JSON from text: {text}")
                return {"error": "Failed to generate valid JSON", "raw_text": text}
    
    def generate_with_rag(
        self,
        query: str,
        context: List[str],
        system_prompt: Optional[str] = None
    ) -> str:
        """Generate response using RAG (Retrieval Augmented Generation).
        
        Args:
            query: User query
            context: List of retrieved context documents
            system_prompt: Optional system prompt for context
            
        Returns:
            Generated response with RAG context
        """
        try:
            # Format context
            context_text = "\n\n".join([f"Context {i+1}:\n{ctx}" for i, ctx in enumerate(context)])
            
            # Enhanced verbose prompt template
            verbose_instruction = """
IMPORTANT INSTRUCTIONS:
1. You MUST directly answer the user's question. Do not provide generic responses.
2. Be VERBOSE and DETAILED. Provide comprehensive explanations with examples.
3. Use the context information provided to support your answer.
4. If the context contains specific data (versions, CVEs, dependencies), cite them explicitly.
5. Structure your response clearly with:
   - Direct answer to the question
   - Detailed explanation
   - Relevant examples from context
   - Actionable recommendations if applicable
6. If you cannot answer from the context, say so explicitly and explain why.
7. Be thorough - the user wants detailed information, not brief summaries.
"""
            
            # Build prompt
            if system_prompt:
                full_system_prompt = f"""{system_prompt}

{verbose_instruction}"""
            else:
                full_system_prompt = verbose_instruction
            
            full_prompt = f"""{full_system_prompt}

Context Information:
{context_text}

User Question: {query}

Your Task: Provide a VERBOSE, DETAILED answer that directly addresses the user's question. Use the context information above to support your response. Be comprehensive and thorough."""
            
            return self.generate_text(full_prompt, system_prompt=full_system_prompt)
        
        except Exception as e:
            logger.error(f"Error generating with RAG: {e}")
            raise


# Global LLM client instance
_llm_client_instance: LLMClient = None


def get_llm_client(config: Dict[str, Any] = None) -> LLMClient:
    """Get global LLM client instance.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        LLMClient instance
    """
    global _llm_client_instance
    
    if _llm_client_instance is None:
        _llm_client_instance = LLMClient(config)
    
    return _llm_client_instance

