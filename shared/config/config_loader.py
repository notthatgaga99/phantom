"""Configuration loader with YAML and environment variable support."""

import os
import yaml
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv
from pydantic_settings import BaseSettings


class ConfigLoader:
    """Load configuration from YAML and environment variables."""
    
    def __init__(self, config_path: str = None):
        """Initialize configuration loader.
        
        Args:
            config_path: Path to config.yaml file. If None, searches in parent directories.
        """
        # Load environment variables
        load_dotenv()
        
        # Find config file
        if config_path is None:
            config_path = self._find_config_file()
        
        self.config_path = Path(config_path)
        self.config = self._load_yaml()
        self._override_with_env()
    
    def _find_config_file(self) -> Path:
        """Find config.yaml in current or parent directories."""
        current = Path(__file__).parent
        while current != current.parent:
            config_file = current / "config.yaml"
            if config_file.exists():
                return config_file
            current = current.parent
        
        # Fallback to default location
        return Path(__file__).parent / "config.yaml"
    
    def _load_yaml(self) -> Dict[str, Any]:
        """Load YAML configuration file."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            return {}
    
    def _override_with_env(self):
        """Override config values with environment variables."""
        # LLM
        if os.getenv("OLLAMA_BASE_URL"):
            self.config.setdefault("llm", {})["base_url"] = os.getenv("OLLAMA_BASE_URL")
        if os.getenv("OLLAMA_MODEL"):
            self.config.setdefault("llm", {})["model"] = os.getenv("OLLAMA_MODEL")

        # ELI
        if os.getenv("ELI_API_KEY"):
            self.config.setdefault("eli", {})["api_key"] = os.getenv("ELI_API_KEY")
        if os.getenv("ELI_CF_ACCESS_CLIENT_ID"):
            self.config.setdefault("eli", {})["cf_access_client_id"] = os.getenv("ELI_CF_ACCESS_CLIENT_ID")
        if os.getenv("ELI_CF_ACCESS_CLIENT_SECRET"):
            self.config.setdefault("eli", {})["cf_access_client_secret"] = os.getenv("ELI_CF_ACCESS_CLIENT_SECRET")
        if os.getenv("ELI_MODEL"):
            self.config.setdefault("eli", {})["model"] = os.getenv("ELI_MODEL")
        
        # Vector DB
        if os.getenv("MILVUS_HOST"):
            self.config.setdefault("vector_db", {})["host"] = os.getenv("MILVUS_HOST")
        if os.getenv("MILVUS_PORT"):
            self.config.setdefault("vector_db", {})["port"] = int(os.getenv("MILVUS_PORT"))
        
        # Graph DB
        if os.getenv("NEO4J_URI"):
            self.config.setdefault("graph_db", {})["uri"] = os.getenv("NEO4J_URI")
        if os.getenv("NEO4J_USER"):
            self.config.setdefault("graph_db", {})["user"] = os.getenv("NEO4J_USER")
        if os.getenv("NEO4J_PASSWORD"):
            self.config.setdefault("graph_db", {})["password"] = os.getenv("NEO4J_PASSWORD")
        if os.getenv("NEO4J_DATABASE"):
            self.config.setdefault("graph_db", {})["database"] = os.getenv("NEO4J_DATABASE")
        
        # PostgreSQL
        if os.getenv("POSTGRES_HOST"):
            self.config.setdefault("postgresql", {})["host"] = os.getenv("POSTGRES_HOST")
        if os.getenv("POSTGRES_PORT"):
            self.config.setdefault("postgresql", {})["port"] = int(os.getenv("POSTGRES_PORT"))
        if os.getenv("POSTGRES_DB"):
            self.config.setdefault("postgresql", {})["database"] = os.getenv("POSTGRES_DB")
        if os.getenv("POSTGRES_USER"):
            self.config.setdefault("postgresql", {})["user"] = os.getenv("POSTGRES_USER")
        if os.getenv("POSTGRES_PASSWORD"):
            self.config.setdefault("postgresql", {})["password"] = os.getenv("POSTGRES_PASSWORD")
        
        # API
        if os.getenv("API_KEY"):
            self.config.setdefault("api", {})["api_key"] = os.getenv("API_KEY")
        if os.getenv("SECRET_KEY"):
            self.config.setdefault("api", {})["secret_key"] = os.getenv("SECRET_KEY")
        
        # Logging
        if os.getenv("LOG_LEVEL"):
            self.config.setdefault("logging", {})["level"] = os.getenv("LOG_LEVEL")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-separated key.
        
        Args:
            key: Dot-separated key (e.g., 'llm.model')
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        
        return value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """Get entire configuration section.
        
        Args:
            section: Section name (e.g., 'llm')
            
        Returns:
            Configuration section dictionary
        """
        return self.config.get(section, {})


# Global config instance
_config_instance: ConfigLoader = None


def get_config(config_path: str = None) -> ConfigLoader:
    """Get global configuration instance.
    
    Args:
        config_path: Optional path to config file
        
    Returns:
        ConfigLoader instance
    """
    global _config_instance
    
    if _config_instance is None:
        _config_instance = ConfigLoader(config_path)
    
    return _config_instance








