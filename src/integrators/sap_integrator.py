"""
SAP System Integrator
Handles data extraction and integration from SAP systems
"""

import logging
import requests
from typing import Dict, List, Any, Optional
from src.core.base_integrator import BaseIntegrator

logger = logging.getLogger(__name__)


class SAPIntegrator(BaseIntegrator):
    """Integrator for SAP systems"""
    
    def __init__(self, config: Dict[str, Any], db):
        super().__init__('SAP', config, db)
        self.base_url = config.get('base_url', '')
        self.api_version = config.get('api_version', '')
        self.auth_config = config.get('authentication', {})
        self.access_token: Optional[str] = None
    
    def authenticate(self) -> bool:
        """Authenticate with SAP using OAuth2"""
        try:
            if self.auth_config.get('type') != 'oauth2':
                logger.error("SAP authentication type must be oauth2")
                return False
            
            token_endpoint = self.auth_config.get('token_endpoint', '')
            client_id = self.auth_config.get('client_id', '')
            client_secret = self.auth_config.get('client_secret', '')
            
            if not all([token_endpoint, client_id, client_secret]):
                logger.error("Missing OAuth2 credentials for SAP")
                return False
            
            # Request access token
            response = requests.post(
                token_endpoint,
                data={
                    'grant_type': 'client_credentials',
                    'client_id': client_id,
                    'client_secret': client_secret
                },
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data.get('access_token')
                logger.info("SAP authentication successful")
                return True
            else:
                logger.error(f"SAP authentication failed: {response.status_code} - {response.text}")
                return False
        
        except Exception as e:
            logger.error(f"SAP authentication error: {e}", exc_info=True)
            return False
    
    def _make_api_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make authenticated API request to SAP"""
        if not self.access_token:
            if not self.authenticate():
                return None
        
        url = f"{self.base_url}/{endpoint}"
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Accept': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"SAP API request failed: {e}")
            return None
    
    def extract_data(self, entity_type: str, **kwargs) -> List[Dict[str, Any]]:
        """Extract data from SAP based on entity type"""
        endpoint_mapping = {
            'persons': '/api/persons',
            'legal_entities': '/api/legal-entities',
            'contact_data': '/api/contacts',
            'invoices': '/api/invoices',
            'budget': '/api/budget'
        }
        
        endpoint = endpoint_mapping.get(entity_type)
        if not endpoint:
            logger.error(f"Unknown entity type for SAP: {entity_type}")
            return []
        
        # Add query parameters from kwargs
        params = {}
        if 'modified_since' in kwargs:
            params['modified_since'] = kwargs['modified_since']
        if 'limit' in kwargs:
            params['limit'] = kwargs['limit']
        
        result = self._make_api_request(endpoint, params)
        if result and 'data' in result:
            return result['data']
        elif result and isinstance(result, list):
            return result
        else:
            return []
    
    def transform_data(self, raw_data: List[Dict[str, Any]], entity_type: str) -> List[Dict[str, Any]]:
        """Transform SAP data to MDM schema"""
        if not raw_data:
            return []
        
        transformer_map = {
            'persons': self._transform_persons,
            'legal_entities': self._transform_legal_entities,
            'contact_data': self._transform_contact_data,
            'invoices': self._transform_invoices,
            'budget': self._transform_budget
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
    
    def _transform_persons(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform SAP person record to MDM format"""
        return {
            'BBO_ID': record.get('bbo_id'),
            'Title': record.get('title'),
            'First_Name': record.get('first_name') or record.get('firstName'),
            'Last_Name': record.get('last_name') or record.get('lastName'),
            'Middle_Name': record.get('middle_name') or record.get('middleName'),
            'Date_of_Birth': record.get('date_of_birth') or record.get('dateOfBirth'),
            'Gender': record.get('gender'),
            'Nationality': record.get('nationality'),
            'Employee_Number': record.get('employee_number') or record.get('employeeNumber'),
            'Role': record.get('role'),
            'Is_Active': record.get('is_active', True),
            'Source_System': 'SAP',
            'External_ID': str(record.get('id') or record.get('person_id'))
        }
    
    def _transform_legal_entities(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform SAP legal entity record to MDM format"""
        return {
            'BBO_ID': record.get('bbo_id'),
            'Legal_Name': record.get('legal_name') or record.get('legalName'),
            'Legal_Form': record.get('legal_form') or record.get('legalForm'),
            'Tax_ID': record.get('tax_id') or record.get('taxId'),
            'Registration_Number': record.get('registration_number') or record.get('registrationNumber'),
            'Registration_Court': record.get('registration_court') or record.get('registrationCourt'),
            'Is_Active': record.get('is_active', True),
            'Source_System': 'SAP',
            'External_ID': str(record.get('id') or record.get('legal_entity_id'))
        }
    
    def _transform_contact_data(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform SAP contact data record to MDM format"""
        return {
            'Entity_Type': record.get('entity_type', 'Person'),
            'Entity_ID': record.get('entity_id'),
            'Contact_Type': record.get('contact_type') or record.get('type'),
            'Contact_Value': record.get('contact_value') or record.get('value'),
            'Is_Primary': record.get('is_primary', False),
            'Is_Active': record.get('is_active', True),
            'Source_System': 'SAP',
            'External_ID': str(record.get('id') or record.get('contact_id'))
        }
    
    def _transform_invoices(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform SAP invoice record to MDM format"""
        return {
            'Invoice_Number': record.get('invoice_number') or record.get('invoiceNumber'),
            'Legal_Entity_ID': record.get('legal_entity_id'),
            'BBO_ID': record.get('bbo_id'),
            'Invoice_Date': record.get('invoice_date') or record.get('invoiceDate'),
            'Due_Date': record.get('due_date') or record.get('dueDate'),
            'Amount': record.get('amount'),
            'Currency': record.get('currency', 'EUR'),
            'Status': record.get('status', 'Pending'),
            'Payment_Date': record.get('payment_date') or record.get('paymentDate'),
            'Payment_Reference': record.get('payment_reference') or record.get('paymentReference'),
            'Vendor_Name': record.get('vendor_name') or record.get('vendorName'),
            'Vendor_Tax_ID': record.get('vendor_tax_id') or record.get('vendorTaxId'),
            'Description': record.get('description'),
            'Budget_Category': record.get('budget_category') or record.get('budgetCategory'),
            'Is_Checked': record.get('is_checked', False),
            'Source_System': 'SAP',
            'External_ID': str(record.get('id') or record.get('invoice_id'))
        }
    
    def _transform_budget(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Transform SAP budget record to MDM format"""
        return {
            'BBO_ID': record.get('bbo_id'),
            'Legal_Entity_ID': record.get('legal_entity_id'),
            'Budget_Year': record.get('budget_year') or record.get('budgetYear'),
            'Budget_Category': record.get('budget_category') or record.get('budgetCategory'),
            'Budgeted_Amount': record.get('budgeted_amount') or record.get('budgetedAmount'),
            'Spent_Amount': record.get('spent_amount', 0) or record.get('spentAmount', 0),
            'Currency': record.get('currency', 'EUR'),
            'Source_System': 'SAP',
            'External_ID': str(record.get('id') or record.get('budget_id'))
        }
    
    # Load methods implementation
    def _load_persons(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load persons into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Persons] AS target
            USING (SELECT ? AS External_ID) AS source
            ON target.External_ID = source.External_ID AND target.Source_System = 'SAP'
            WHEN MATCHED THEN
                UPDATE SET
                    BBO_ID = ?,
                    Title = ?,
                    First_Name = ?,
                    Last_Name = ?,
                    Middle_Name = ?,
                    Date_of_Birth = ?,
                    Gender = ?,
                    Nationality = ?,
                    Employee_Number = ?,
                    Role = ?,
                    Is_Active = ?,
                    Modified_Date = GETDATE()
            WHEN NOT MATCHED THEN
                INSERT (BBO_ID, Title, First_Name, Last_Name, Middle_Name, Date_of_Birth,
                        Gender, Nationality, Employee_Number, Role, Is_Active, Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'SAP', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'),
                    record.get('BBO_ID'), record.get('Title'), record.get('First_Name'),
                    record.get('Last_Name'), record.get('Middle_Name'), record.get('Date_of_Birth'),
                    record.get('Gender'), record.get('Nationality'), record.get('Employee_Number'),
                    record.get('Role'), record.get('Is_Active'),
                    # INSERT values
                    record.get('BBO_ID'), record.get('Title'), record.get('First_Name'),
                    record.get('Last_Name'), record.get('Middle_Name'), record.get('Date_of_Birth'),
                    record.get('Gender'), record.get('Nationality'), record.get('Employee_Number'),
                    record.get('Role'), record.get('Is_Active'), record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading person record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
    
    def _load_legal_entities(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load legal entities into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Legal_Entities] AS target
            USING (SELECT ? AS External_ID) AS source
            ON target.External_ID = source.External_ID AND target.Source_System = 'SAP'
            WHEN MATCHED THEN
                UPDATE SET
                    BBO_ID = ?,
                    Legal_Name = ?,
                    Legal_Form = ?,
                    Tax_ID = ?,
                    Registration_Number = ?,
                    Registration_Court = ?,
                    Is_Active = ?,
                    Modified_Date = GETDATE()
            WHEN NOT MATCHED THEN
                INSERT (BBO_ID, Legal_Name, Legal_Form, Tax_ID, Registration_Number,
                        Registration_Court, Is_Active, Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'SAP', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'),
                    record.get('BBO_ID'), record.get('Legal_Name'), record.get('Legal_Form'),
                    record.get('Tax_ID'), record.get('Registration_Number'), record.get('Registration_Court'),
                    record.get('Is_Active'),
                    # INSERT values
                    record.get('BBO_ID'), record.get('Legal_Name'), record.get('Legal_Form'),
                    record.get('Tax_ID'), record.get('Registration_Number'), record.get('Registration_Court'),
                    record.get('Is_Active'), record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading legal entity record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
    
    def _load_contact_data(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load contact data into database"""
        # Implementation similar to persons/legal_entities
        # This would need to handle the Entity_Type and Entity_ID mapping
        successful = 0
        failed = 0
        
        # TODO: Implement full contact data loading with entity mapping
        logger.warning("Contact data loading not fully implemented yet")
        
        return {'successful': successful, 'failed': failed}
    
    def _load_invoices(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load invoices into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Invoices] AS target
            USING (SELECT ? AS External_ID) AS source
            ON target.External_ID = source.External_ID AND target.Source_System = 'SAP'
            WHEN MATCHED THEN
                UPDATE SET
                    Invoice_Number = ?,
                    Legal_Entity_ID = ?,
                    BBO_ID = ?,
                    Invoice_Date = ?,
                    Due_Date = ?,
                    Amount = ?,
                    Currency = ?,
                    Status = ?,
                    Payment_Date = ?,
                    Payment_Reference = ?,
                    Vendor_Name = ?,
                    Vendor_Tax_ID = ?,
                    Description = ?,
                    Budget_Category = ?,
                    Is_Checked = ?,
                    Modified_Date = GETDATE()
            WHEN NOT MATCHED THEN
                INSERT (Invoice_Number, Legal_Entity_ID, BBO_ID, Invoice_Date, Due_Date,
                        Amount, Currency, Status, Payment_Date, Payment_Reference,
                        Vendor_Name, Vendor_Tax_ID, Description, Budget_Category,
                        Is_Checked, Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'SAP', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'),
                    record.get('Invoice_Number'), record.get('Legal_Entity_ID'), record.get('BBO_ID'),
                    record.get('Invoice_Date'), record.get('Due_Date'), record.get('Amount'),
                    record.get('Currency'), record.get('Status'), record.get('Payment_Date'),
                    record.get('Payment_Reference'), record.get('Vendor_Name'), record.get('Vendor_Tax_ID'),
                    record.get('Description'), record.get('Budget_Category'), record.get('Is_Checked'),
                    # INSERT values
                    record.get('Invoice_Number'), record.get('Legal_Entity_ID'), record.get('BBO_ID'),
                    record.get('Invoice_Date'), record.get('Due_Date'), record.get('Amount'),
                    record.get('Currency'), record.get('Status'), record.get('Payment_Date'),
                    record.get('Payment_Reference'), record.get('Vendor_Name'), record.get('Vendor_Tax_ID'),
                    record.get('Description'), record.get('Budget_Category'), record.get('Is_Checked'),
                    record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading invoice record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
    
    def _load_budget(self, data: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load budget data into database"""
        successful = 0
        failed = 0
        
        query = """
            MERGE [dbo].[Budget] AS target
            USING (SELECT ? AS External_ID, ? AS Budget_Year, ? AS Budget_Category) AS source
            ON target.External_ID = source.External_ID 
               AND target.Budget_Year = source.Budget_Year
               AND target.Budget_Category = source.Budget_Category
               AND target.Source_System = 'SAP'
            WHEN MATCHED THEN
                UPDATE SET
                    BBO_ID = ?,
                    Legal_Entity_ID = ?,
                    Budgeted_Amount = ?,
                    Spent_Amount = ?,
                    Currency = ?,
                    Modified_Date = GETDATE()
            WHEN NOT MATCHED THEN
                INSERT (BBO_ID, Legal_Entity_ID, Budget_Year, Budget_Category,
                        Budgeted_Amount, Spent_Amount, Currency, Source_System, External_ID)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'SAP', ?);
        """
        
        for record in data:
            try:
                params = (
                    record.get('External_ID'), record.get('Budget_Year'), record.get('Budget_Category'),
                    record.get('BBO_ID'), record.get('Legal_Entity_ID'), record.get('Budgeted_Amount'),
                    record.get('Spent_Amount'), record.get('Currency'),
                    # INSERT values
                    record.get('BBO_ID'), record.get('Legal_Entity_ID'), record.get('Budget_Year'),
                    record.get('Budget_Category'), record.get('Budgeted_Amount'), record.get('Spent_Amount'),
                    record.get('Currency'), record.get('External_ID')
                )
                self.db.execute_non_query(query, params)
                successful += 1
            except Exception as e:
                logger.error(f"Error loading budget record: {e}")
                failed += 1
        
        return {'successful': successful, 'failed': failed}
