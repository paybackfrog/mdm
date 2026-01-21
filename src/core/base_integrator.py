"""
Base Integrator Class
Abstract base class for all system integrators
"""

from abc import ABC, abstractmethod
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from src.core.database_connection import DatabaseConnection

logger = logging.getLogger(__name__)


class BaseIntegrator(ABC):
    """Base class for all system integrators"""
    
    def __init__(self, system_name: str, config: Dict[str, Any], db: DatabaseConnection):
        """
        Initialize integrator
        
        Args:
            system_name: Name of the system (e.g., 'SAP', 'RIB_FM')
            config: System configuration dictionary
            db: Database connection instance
        """
        self.system_name = system_name
        self.config = config
        self.db = db
        self.enabled = config.get('enabled', False)
        self.sync_frequency = config.get('sync_frequency', 'daily')
        self.entities = config.get('entities', [])
    
    @abstractmethod
    def authenticate(self) -> bool:
        """Authenticate with the external system"""
        pass
    
    @abstractmethod
    def extract_data(self, entity_type: str, **kwargs) -> List[Dict[str, Any]]:
        """
        Extract data from external system
        
        Args:
            entity_type: Type of entity to extract (e.g., 'persons', 'invoices')
            **kwargs: Additional parameters for extraction
        
        Returns:
            List of dictionaries containing extracted data
        """
        pass
    
    @abstractmethod
    def transform_data(self, raw_data: List[Dict[str, Any]], entity_type: str) -> List[Dict[str, Any]]:
        """
        Transform raw data to MDM schema format
        
        Args:
            raw_data: Raw data from external system
            entity_type: Type of entity being transformed
        
        Returns:
            List of dictionaries in MDM schema format
        """
        pass
    
    def load_data(self, transformed_data: List[Dict[str, Any]], entity_type: str) -> Dict[str, Any]:
        """
        Load transformed data into MDM database
        
        Args:
            transformed_data: Transformed data ready for database
            entity_type: Type of entity being loaded
        
        Returns:
            Dictionary with load statistics
        """
        if not transformed_data:
            logger.warning(f"No data to load for {entity_type}")
            return {
                'records_processed': 0,
                'records_successful': 0,
                'records_failed': 0,
                'status': 'Success'
            }
        
        start_time = datetime.now()
        successful = 0
        failed = 0
        
        try:
            # Get the appropriate load method for entity type
            load_method = getattr(self, f'_load_{entity_type}', None)
            if not load_method:
                logger.error(f"No load method found for entity type: {entity_type}")
                raise NotImplementedError(f"Load method for {entity_type} not implemented")
            
            # Execute load
            result = load_method(transformed_data)
            successful = result.get('successful', 0)
            failed = result.get('failed', 0)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # Log sync operation
            self._log_sync_operation(entity_type, len(transformed_data), successful, failed, 'Success', None, start_time, end_time)
            
            return {
                'records_processed': len(transformed_data),
                'records_successful': successful,
                'records_failed': failed,
                'status': 'Success' if failed == 0 else 'Partial',
                'duration_seconds': duration
            }
        
        except Exception as e:
            logger.error(f"Error loading {entity_type} data: {e}", exc_info=True)
            end_time = datetime.now()
            self._log_sync_operation(entity_type, len(transformed_data), 0, len(transformed_data), 'Failed', str(e), start_time, end_time)
            
            return {
                'records_processed': len(transformed_data),
                'records_successful': 0,
                'records_failed': len(transformed_data),
                'status': 'Failed',
                'error': str(e)
            }
    
    def sync_entity(self, entity_type: str, **kwargs) -> Dict[str, Any]:
        """
        Complete sync process: extract, transform, load
        
        Args:
            entity_type: Type of entity to sync
            **kwargs: Additional parameters for extraction
        
        Returns:
            Dictionary with sync results
        """
        if not self.enabled:
            logger.info(f"System {self.system_name} is disabled, skipping sync")
            return {'status': 'Skipped', 'reason': 'System disabled'}
        
        if entity_type not in self.entities:
            logger.warning(f"Entity type {entity_type} not configured for {self.system_name}")
            return {'status': 'Skipped', 'reason': 'Entity not configured'}
        
        try:
            # Authenticate
            if not self.authenticate():
                logger.error(f"Authentication failed for {self.system_name}")
                return {'status': 'Failed', 'reason': 'Authentication failed'}
            
            # Extract
            logger.info(f"Extracting {entity_type} from {self.system_name}")
            raw_data = self.extract_data(entity_type, **kwargs)
            logger.info(f"Extracted {len(raw_data)} records from {self.system_name}")
            
            # Transform
            logger.info(f"Transforming {entity_type} data")
            transformed_data = self.transform_data(raw_data, entity_type)
            logger.info(f"Transformed {len(transformed_data)} records")
            
            # Load
            logger.info(f"Loading {entity_type} data into MDM database")
            load_result = self.load_data(transformed_data, entity_type)
            
            return {
                'status': load_result['status'],
                'extracted': len(raw_data),
                'transformed': len(transformed_data),
                'loaded': load_result
            }
        
        except Exception as e:
            logger.error(f"Error syncing {entity_type} from {self.system_name}: {e}", exc_info=True)
            return {
                'status': 'Failed',
                'error': str(e)
            }
    
    def _log_sync_operation(self, entity_type: str, processed: int, successful: int, 
                           failed: int, status: str, error_message: Optional[str],
                           start_time: datetime, end_time: datetime):
        """Log sync operation to database"""
        try:
            query = """
                INSERT INTO [dbo].[Data_Sync_Log] 
                (System_Name, Entity_Type, Operation, Records_Processed, Records_Successful, 
                 Records_Failed, Status, Error_Message, Start_Time, End_Time)
                VALUES (?, ?, 'SYNC', ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.system_name,
                entity_type,
                processed,
                successful,
                failed,
                status,
                error_message,
                start_time,
                end_time
            )
            self.db.execute_non_query(query, params)
        except Exception as e:
            logger.error(f"Failed to log sync operation: {e}")
    
    # Abstract methods for entity-specific loading (to be implemented by subclasses)
    def _load_persons(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load persons data - to be implemented by subclasses"""
        raise NotImplementedError("_load_persons must be implemented by subclass")
    
    def _load_legal_entities(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load legal entities data - to be implemented by subclasses"""
        raise NotImplementedError("_load_legal_entities must be implemented by subclass")
    
    def _load_contact_data(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load contact data - to be implemented by subclasses"""
        raise NotImplementedError("_load_contact_data must be implemented by subclass")
    
    def _load_invoices(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load invoices data - to be implemented by subclasses"""
        raise NotImplementedError("_load_invoices must be implemented by subclass")
    
    def _load_budget(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load budget data - to be implemented by subclasses"""
        raise NotImplementedError("_load_budget must be implemented by subclass")
    
    def _load_facilities(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load facilities data - to be implemented by subclasses"""
        raise NotImplementedError("_load_facilities must be implemented by subclass")
    
    def _load_facility_defects(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load facility defects data - to be implemented by subclasses"""
        raise NotImplementedError("_load_facility_defects must be implemented by subclass")
    
    def _load_craftsman_orders(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load craftsman orders data - to be implemented by subclasses"""
        raise NotImplementedError("_load_craftsman_orders must be implemented by subclass")
