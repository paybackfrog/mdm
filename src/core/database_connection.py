"""
MDM Database Connection Module
Handles Microsoft SQL Server connections with connection pooling
"""

import pyodbc
import logging
from typing import Optional, Dict, Any
from contextlib import contextmanager
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages database connections to Microsoft SQL Server"""
    
    def __init__(self, config_path: str = "src/config/config.json"):
        """Initialize database connection from config"""
        self.config = self._load_config(config_path)
        self.connection_string = self._build_connection_string()
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _build_connection_string(self) -> str:
        """Build SQL Server connection string from config"""
        db_config = self.config.get('database', {})
        
        # Build connection string components
        parts = []
        
        if db_config.get('server'):
            parts.append(f"DRIVER={{ODBC Driver 17 for SQL Server}};")
            parts.append(f"SERVER={db_config['server']};")
            parts.append(f"DATABASE={db_config['database']};")
        
        if db_config.get('trusted_connection', True):
            parts.append("Trusted_Connection=yes;")
        else:
            if db_config.get('username'):
                parts.append(f"UID={db_config['username']};")
            if db_config.get('password'):
                parts.append(f"PWD={db_config['password']};")
        
        if db_config.get('encrypt', True):
            parts.append("Encrypt=yes;")
        
        if db_config.get('connection_timeout'):
            parts.append(f"Connection Timeout={db_config['connection_timeout']};")
        
        return ''.join(parts)
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = None
        try:
            conn = pyodbc.connect(self.connection_string)
            logger.debug("Database connection established")
            yield conn
        except pyodbc.Error as e:
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                conn.close()
                logger.debug("Database connection closed")
    
    def execute_query(self, query: str, parameters: Optional[tuple] = None) -> list:
        """Execute a SELECT query and return results"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if parameters:
                cursor.execute(query, parameters)
            else:
                cursor.execute(query)
            columns = [column[0] for column in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return results
    
    def execute_non_query(self, query: str, parameters: Optional[tuple] = None) -> int:
        """Execute INSERT/UPDATE/DELETE and return rows affected"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if parameters:
                cursor.execute(query, parameters)
            else:
                cursor.execute(query)
            conn.commit()
            return cursor.rowcount
    
    def execute_batch(self, query: str, parameters_list: list) -> int:
        """Execute batch insert/update operations"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(query, parameters_list)
            conn.commit()
            return cursor.rowcount
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
