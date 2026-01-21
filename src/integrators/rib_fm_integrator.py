"""
RIB FM (Facility Management) System Integrator
Handles data extraction from RIB Facility Management system
"""

import logging
import requests
from typing import Dict, List, Any, Optional
from src.core.base_integrator import BaseIntegrator

logger = logging.getLogger(__name__)


class RIBFMIntegrator(BaseIntegrator):
    """Integrator for RIB Facility Management system"""
    
    def __init__(self, config: Dict[str, Any], db):
        super().__init__('RIB_FM', config, db)
        self.base_url = config.get('base_url', '')
        self.api_version = config.get('api_version', '')
        self.auth_config = config.get('authentication', {})
        self.api_key: Optional[str] = None
    
    def authenticate(self) -> bool:
        """Authenticate with RIB FM using API key"""
        try:
            self.api_key = self.auth_config.get('api_key', '')
            if not self.api_key:
                logger.error("RIB FM API key not configured")
                return False
            logger.info("RIB FM authentication successful")
            return True
        except Exception as e:
            logger.error(f"RIB FM authentication error: {e}")
            return False
    
    def _make_api_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make authenticated API request to RIB FM"""
        if not self.api_key:
            if not self.authenticate():
                return None
        
        url = f"{self.base_url}/{endpoint}"
        headers = {
            'X-API-Key': self.api_key,
            'Accept': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"RIB FM API request failed: {e}")
            return None
    
    def extract_data(self, entity_type: str, **kwargs) -> List[Dict[str, Any]]:
        """Extract data from RIB FM"""
        endpoint_mapping = {
            'facilities': '/api/facilities',
            'facility_defects': '/api/defects',
            'craftsman_orders': '/api/orders'
        }
        
        endpoint = endpoint_mapping.get(entity_type)
        if not endpoint:
            logger.error(f"Unknown entity type for RIB FM: {entity_type}")
            return []
        
        params = {}
        if 'modified_since' in kwargs:
            params['modified_since'] = kwargs['modified_since']
        if 'status' in kwargs:
            params['status'] = kwargs['status']
        
        result = self._make_api_request(endpoint, params)
        if result and 'data' in result:
            return result['data']
        elif result and isinstance(result, list):
            return result
        else:
            return []
    
    def transform_data(self, raw_data: List[Dict[str, Any]], entity_type: str) -> List[Dict[str, Any]]:
        """Transform RIB FM data to MDM schema"""
        if not raw_data:
            return []
        
        transformer_map = {
            'facilities': self._transform_facilities,
            'facility_defects': self._transform_facility_defects,
            'craftsman_orders': self._transform_craftsman_orders
        }
        
        transformer = transformer_map.get(entity_type)
        if not transformer:
            logger.warning(f"No transformer for entity type: {entity_type}")
            return []
        
        transformed = []
        for record in raw_data:
            try:
                transformed_record = transformer(record)
                if transformed_record:
                    transformed.append(transformed_record)
            except Exception as e:
                logger.error(f"Error transforming {entity_type} record: {e}")
                continue
        
        return transformed
    
    def _transform_facilities(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform RIB FM facility record to MDM format"""
        return {
            'BBO_ID': record.get('bbo_id') or record.get('bboId'),
            'Facility_Name': record.get('name') or record.get('facility_name'),
            'Facility_Type': record.get('type') or record.get('facility_type'),
            'Legal_Entity_ID': record.get('legal_entity_id'),
            'Is_Active': record.get('is_active', True),
            'Source_System': 'RIB_FM',
            'External_ID': str(record.get('id') or record.get('facility_id'))
        }
    
    def _transform_facility_defects(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform RIB FM defect record to MDM format"""
        return {
            'Facility_ID': record.get('facility_id'),
            'Defect_Description': record.get('description') or record.get('defect_description'),
            'Defect_Type': record.get('type') or record.get('defect_type'),
            'Priority': record.get('priority'),
            'Status': record.get('status', 'Open'),
            'Reported_Date': record.get('reported_date') or record.get('reportedDate'),
            'Resolved_Date': record.get('resolved_date') or record.get('resolvedDate'),
            'Reported_By_Person_ID': record.get('reported_by_person_id'),
            'Assigned_To_Person_ID': record.get('assigned_to_person_id'),
            'Source_System': 'RIB_FM',
            'External_ID': str(record.get('id') or record.get('defect_id'))
        }
    
    def _transform_craftsman_orders(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform RIB FM craftsman order record to MDM format"""
        return {
            'Defect_ID': record.get('defect_id'),
            'Facility_ID': record.get('facility_id'),
            'Order_Number': record.get('order_number') or record.get('orderNumber'),
            'Order_Description': record.get('description') or record.get('order_description'),
            'Craftsman_Name': record.get('craftsman_name') or record.get('craftsmanName'),
            'Craftsman_Contact': record.get('craftsman_contact') or record.get('craftsmanContact'),
            'Order_Date': record.get('order_date') or record.get('orderDate'),
            'Completion_Date': record.get('completion_date') or record.get('completionDate'),
            'Status': record.get('status', 'Pending'),
            'Cost_Estimate': record.get('cost_estimate') or record.get('costEstimate'),
            'Actual_Cost': record.get('actual_cost') or record.get('actualCost'),
            'Source_System': 'RIB_FM',
            'External_ID': str(record.get('id') or record.get('order_id'))
        }
    
    def _load_facilities(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load facilities into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Facilities] AS target
            USING (SELECT ? AS External_ID) AS source
            ON target.External_ID = source.External_ID AND target.Source_System = 'RIB_FM'
            WHEN MATCHED THEN
                UPDATE SET
                    BBO_ID = ?,
                    Facility_Name = ?,
                    Facility_Type = ?,
                    Legal_Entity_ID = ?,
                    Is_Active = ?,
                    Modified_Date = GETDATE()
            WHEN NOT MATCHED THEN
                INSERT (BBO_ID, Facility_Name, Facility_Type, Legal_Entity_ID, Is_Active, Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, 'RIB_FM', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'),
                    record.get('BBO_ID'), record.get('Facility_Name'), record.get('Facility_Type'),
                    record.get('Legal_Entity_ID'), record.get('Is_Active'),
                    # INSERT values
                    record.get('BBO_ID'), record.get('Facility_Name'), record.get('Facility_Type'),
                    record.get('Legal_Entity_ID'), record.get('Is_Active'), record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading facility record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
    
    def _load_facility_defects(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load facility defects into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Facility_Defects] AS target
            USING (SELECT ? AS External_ID) AS source
            ON target.External_ID = source.External_ID AND target.Source_System = 'RIB_FM'
            WHEN MATCHED THEN
                UPDATE SET
                    Facility_ID = ?,
                    Defect_Description = ?,
                    Defect_Type = ?,
                    Priority = ?,
                    Status = ?,
                    Reported_Date = ?,
                    Resolved_Date = ?,
                    Reported_By_Person_ID = ?,
                    Assigned_To_Person_ID = ?
            WHEN NOT MATCHED THEN
                INSERT (Facility_ID, Defect_Description, Defect_Type, Priority, Status,
                        Reported_Date, Resolved_Date, Reported_By_Person_ID, Assigned_To_Person_ID,
                        Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'RIB_FM', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'),
                    record.get('Facility_ID'), record.get('Defect_Description'), record.get('Defect_Type'),
                    record.get('Priority'), record.get('Status'), record.get('Reported_Date'),
                    record.get('Resolved_Date'), record.get('Reported_By_Person_ID'), record.get('Assigned_To_Person_ID'),
                    # INSERT values
                    record.get('Facility_ID'), record.get('Defect_Description'), record.get('Defect_Type'),
                    record.get('Priority'), record.get('Status'), record.get('Reported_Date'),
                    record.get('Resolved_Date'), record.get('Reported_By_Person_ID'), record.get('Assigned_To_Person_ID'),
                    record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading facility defect record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
    
    def _load_craftsman_orders(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load craftsman orders into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Craftsman_Orders] AS target
            USING (SELECT ? AS External_ID) AS source
            ON target.External_ID = source.External_ID AND target.Source_System = 'RIB_FM'
            WHEN MATCHED THEN
                UPDATE SET
                    Defect_ID = ?,
                    Facility_ID = ?,
                    Order_Number = ?,
                    Order_Description = ?,
                    Craftsman_Name = ?,
                    Craftsman_Contact = ?,
                    Order_Date = ?,
                    Completion_Date = ?,
                    Status = ?,
                    Cost_Estimate = ?,
                    Actual_Cost = ?
            WHEN NOT MATCHED THEN
                INSERT (Defect_ID, Facility_ID, Order_Number, Order_Description, Craftsman_Name,
                        Craftsman_Contact, Order_Date, Completion_Date, Status, Cost_Estimate,
                        Actual_Cost, Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'RIB_FM', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'),
                    record.get('Defect_ID'), record.get('Facility_ID'), record.get('Order_Number'),
                    record.get('Order_Description'), record.get('Craftsman_Name'), record.get('Craftsman_Contact'),
                    record.get('Order_Date'), record.get('Completion_Date'), record.get('Status'),
                    record.get('Cost_Estimate'), record.get('Actual_Cost'),
                    # INSERT values
                    record.get('Defect_ID'), record.get('Facility_ID'), record.get('Order_Number'),
                    record.get('Order_Description'), record.get('Craftsman_Name'), record.get('Craftsman_Contact'),
                    record.get('Order_Date'), record.get('Completion_Date'), record.get('Status'),
                    record.get('Cost_Estimate'), record.get('Actual_Cost'), record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading craftsman order record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
