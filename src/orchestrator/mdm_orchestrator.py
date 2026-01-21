"""
MDM Orchestrator
Coordinates data synchronization across all integrated systems
"""

import logging
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import schedule
import time

from src.core.database_connection import DatabaseConnection
from src.integrators.sap_integrator import SAPIntegrator
from src.integrators.rib_fm_integrator import RIBFMIntegrator
from src.integrators.kcrm_integrator import KCRMIntegrator
from src.integrators.okaevo_integrator import OkaevoIntegrator
from src.integrators.ewo_integrator import EWOIntegrator

logger = logging.getLogger(__name__)


class MDMOrchestrator:
    """Orchestrates MDM data synchronization"""
    
    def __init__(self, config_path: str = "src/config/config.json"):
        """Initialize orchestrator with configuration"""
        self.config_path = config_path
        self.config = self._load_config(config_path)
        self.db = DatabaseConnection(config_path)
        self.integrators: Dict[str, Any] = {}
        self._initialize_integrators()
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _initialize_integrators(self):
        """Initialize all system integrators"""
        systems_config = self.config.get('systems', {})
        
        # Initialize SAP integrator
        if 'SAP' in systems_config:
            self.integrators['SAP'] = SAPIntegrator(systems_config['SAP'], self.db)
        
        # Initialize RIB FM integrator
        if 'RIB_FM' in systems_config:
            self.integrators['RIB_FM'] = RIBFMIntegrator(systems_config['RIB_FM'], self.db)
        
        # Initialize kCRM Eichstätt integrator
        if 'kCRM_Eichstaett' in systems_config:
            self.integrators['kCRM_Eichstaett'] = KCRMIntegrator(systems_config['kCRM_Eichstaett'], self.db)
        
        # Initialize Okaevo/AKDB integrator
        if 'Okaevo_AKDB' in systems_config:
            self.integrators['Okaevo_AKDB'] = OkaevoIntegrator(systems_config['Okaevo_AKDB'], self.db)
        
        # Initialize ewo integrator
        if 'ewo' in systems_config:
            self.integrators['ewo'] = EWOIntegrator(systems_config['ewo'], self.db)
        
        # TODO: Initialize other integrators (RIB_iTWO, HAG, SD_Work, DATEV, Bavarian_Registration_Systems)
        # when their implementations are ready
        
        logger.info(f"Initialized {len(self.integrators)} integrators")
    
    def sync_system(self, system_name: str, entity_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Sync data from a specific system
        
        Args:
            system_name: Name of the system to sync
            entity_types: List of entity types to sync (None = all configured entities)
        
        Returns:
            Dictionary with sync results
        """
        if system_name not in self.integrators:
            logger.error(f"System {system_name} not found or not initialized")
            return {'status': 'Failed', 'error': f'System {system_name} not found'}
        
        integrator = self.integrators[system_name]
        
        if not integrator.enabled:
            logger.info(f"System {system_name} is disabled")
            return {'status': 'Skipped', 'reason': 'System disabled'}
        
        # Get entity types to sync
        if entity_types is None:
            entity_types = integrator.entities
        
        results = {}
        
        for entity_type in entity_types:
            logger.info(f"Syncing {entity_type} from {system_name}")
            result = integrator.sync_entity(entity_type)
            results[entity_type] = result
        
        return {
            'system': system_name,
            'status': 'Success',
            'results': results
        }
    
    def sync_all_systems(self, entity_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Sync data from all enabled systems
        
        Args:
            entity_types: List of entity types to sync (None = all configured entities)
        
        Returns:
            Dictionary with sync results for all systems
        """
        results = {}
        
        for system_name, integrator in self.integrators.items():
            if integrator.enabled:
                logger.info(f"Starting sync for {system_name}")
                try:
                    result = self.sync_system(system_name, entity_types)
                    results[system_name] = result
                except Exception as e:
                    logger.error(f"Error syncing {system_name}: {e}", exc_info=True)
                    results[system_name] = {
                        'status': 'Failed',
                        'error': str(e)
                    }
            else:
                logger.info(f"Skipping disabled system: {system_name}")
                results[system_name] = {'status': 'Skipped', 'reason': 'Disabled'}
        
        return results
    
    def sync_all_parallel(self, entity_types: Optional[List[str]] = None, max_workers: int = 4) -> Dict[str, Any]:
        """
        Sync data from all enabled systems in parallel
        
        Args:
            entity_types: List of entity types to sync
            max_workers: Maximum number of parallel workers
        
        Returns:
            Dictionary with sync results for all systems
        """
        results = {}
        enabled_systems = {name: integrator for name, integrator in self.integrators.items() 
                          if integrator.enabled}
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_system = {
                executor.submit(self.sync_system, system_name, entity_types): system_name
                for system_name in enabled_systems.keys()
            }
            
            for future in as_completed(future_to_system):
                system_name = future_to_system[future]
                try:
                    result = future.result()
                    results[system_name] = result
                except Exception as e:
                    logger.error(f"Error syncing {system_name}: {e}", exc_info=True)
                    results[system_name] = {
                        'status': 'Failed',
                        'error': str(e)
                    }
        
        return results
    
    def schedule_syncs(self):
        """Schedule automatic syncs based on system configurations"""
        systems_config = self.config.get('systems', {})
        
        for system_name, system_config in systems_config.items():
            if not system_config.get('enabled', False):
                continue
            
            sync_frequency = system_config.get('sync_frequency', 'daily')
            
            if sync_frequency == 'hourly':
                schedule.every().hour.do(self.sync_system, system_name)
            elif sync_frequency == 'daily':
                schedule.every().day.at("02:00").do(self.sync_system, system_name)
            elif sync_frequency == 'weekly':
                schedule.every().monday.at("02:00").do(self.sync_system, system_name)
            
            logger.info(f"Scheduled {sync_frequency} sync for {system_name}")
    
    def run_scheduler(self):
        """Run the scheduler (blocking)"""
        self.schedule_syncs()
        logger.info("MDM scheduler started")
        
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def get_sync_status(self, system_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Get sync status from database
        
        Args:
            system_name: Optional system name to filter by
        
        Returns:
            Dictionary with sync status information
        """
        if system_name:
            query = """
                SELECT TOP 10
                    System_Name,
                    Entity_Type,
                    Operation,
                    Records_Processed,
                    Records_Successful,
                    Records_Failed,
                    Status,
                    Start_Time,
                    End_Time,
                    Duration_Seconds
                FROM [dbo].[Data_Sync_Log]
                WHERE System_Name = ?
                ORDER BY Start_Time DESC
            """
            results = self.db.execute_query(query, (system_name,))
        else:
            query = """
                SELECT TOP 50
                    System_Name,
                    Entity_Type,
                    Operation,
                    Records_Processed,
                    Records_Successful,
                    Records_Failed,
                    Status,
                    Start_Time,
                    End_Time,
                    Duration_Seconds
                FROM [dbo].[Data_Sync_Log]
                ORDER BY Start_Time DESC
            """
            results = self.db.execute_query(query)
        
        return {
            'status': 'Success',
            'records': results
        }
