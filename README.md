# Master Data Management (MDM) System

## Overview

This Master Data Management system is designed for the Bavarian Diocese (Bistum Bayern) to centralize and manage master data from multiple integrated systems including:

- **SAP** - Enterprise resource planning
- **RIB FM** - Facility Management
- **RIB iTWO** - Construction/Tendering
- **HAG** - Administrative system
- **SD Work** (SD Wohnen) - Housing management
- **DATEV** - Accounting/Financial system
- **kCRM Eichstätt** - Customer/Contact Relationship Management (Eichstätt diocese)
- **Okaevo/AKDB** - Personnel data management (Bayern)
- **ewo** - Residents' registration office (Einwohnermeldeamt) data
- **5 Bavarian Registration Systems** (Meldewesen) - Various registration systems across Bavaria departments

## Architecture

### Core Components

1. **Database Schema** (`database/schema/mdm_core_schema_oracle.sql`)
   - Centralized Oracle Database
   - Master data entities: Legal Entities, Persons, Contact Data, BBO-IDs
   - Facility management entities: Facilities, Defects, Craftsman Orders
   - Financial entities: Invoices, Budget
   - Integration tracking: System Integrations, Data Sync Log, Data Mapping

2. **Integration Framework** (`src/core/`)
   - `database_connection.py` - SQL Server connection management
   - `base_integrator.py` - Abstract base class for all system integrators

3. **System Integrators** (`src/integrators/`)
   - `sap_integrator.py` - SAP system integration
   - `rib_fm_integrator.py` - RIB Facility Management integration
   - Additional integrators for RIB iTWO, HAG, SD Work, DATEV (to be implemented)

4. **Orchestrator** (`src/orchestrator/`)
   - `mdm_orchestrator.py` - Coordinates synchronization across all systems
   - Supports sequential and parallel sync operations
   - Scheduling capabilities for automated syncs

## Master Data Entities

### Core Entities

- **BBO_Reference** - Bavarian Diocese Organization identifiers
- **Legal_Entities** (Rechtsträger) - Legal entities with tax IDs, registration numbers
- **Persons** (Personen) - Individual persons with roles, employee numbers
- **Contact_Data** (Kontaktdaten) - Contact information (email, phone, addresses)
- **Addresses** - Detailed address information

### Critical: Data Relationships (Verknüpfungen)

**Extremely important**: Proper linking and relationships between all data entities is crucial for effective MDM. The system focuses on:
- Cross-referencing persons across different systems
- Linking legal entities to organizations and facilities
- Connecting contact data to persons and entities
- Maintaining referential integrity across all integrated systems

### Facility Management Entities

- **Facilities** - Buildings and properties
- **Facility_Defects** (Mangel Facility Mgmt) - Defect tracking
- **Craftsman_Orders** (Auftrag Handwerker) - Maintenance orders

### Financial Entities

- **Invoices** (Rechnungen) - Invoice management with approval workflow
- **Budget** - Budget tracking by organization and category

## Setup

### Prerequisites

- Python 3.8 or higher
- Oracle Database (12c or higher)
- Oracle ODBC Driver (Oracle Instant Client or Oracle Client)
- Access credentials for all integrated systems

### Installation

1. **Clone or download the project**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create the database and user in Oracle:**
   ```sql
   -- Connect as SYSDBA
   CREATE USER mdm_user IDENTIFIED BY your_password;
   GRANT CONNECT, RESOURCE, CREATE VIEW TO mdm_user;
   GRANT UNLIMITED TABLESPACE TO mdm_user;
   ```

4. **Run the schema script:**
   ```bash
   sqlplus mdm_user/your_password@localhost:1521/XE @database/schema/mdm_core_schema_oracle.sql
   ```
   Or using SQL Developer or another Oracle client tool.

5. **Configure the system:**
   - Edit `src/config/config.json`
   - Add database connection details
   - Configure API endpoints and authentication for each system

## Configuration

Edit `src/config/config.json` to configure:

### Database Connection
```json
{
  "database": {
    "server": "localhost",
    "port": "1521",
    "database": "XE",
    "username": "mdm_user",
    "password": "your_password",
    "driver": "Oracle in instantclient_21_3"
  }
}
```

**Note:** HeidiSQL primarily supports MySQL, MariaDB, PostgreSQL, and SQL Server. For Oracle Database, consider using:
- Oracle SQL Developer (free, official Oracle tool)
- DBeaver (free, supports Oracle)
- Oracle SQL*Plus (command-line)
- TOAD for Oracle (commercial)

### System Integration
Each system requires:
- `enabled`: Enable/disable the integration
- `base_url`: API base URL
- `authentication`: Authentication configuration (OAuth2, API Key, Basic, etc.)
- `sync_frequency`: How often to sync (hourly, daily, weekly)
- `entities`: Which entity types to sync

Example for SAP:
```json
{
  "SAP": {
    "enabled": true,
    "type": "api",
    "base_url": "https://sap-api.example.com",
    "authentication": {
      "type": "oauth2",
      "client_id": "your_client_id",
      "client_secret": "your_client_secret",
      "token_endpoint": "https://sap-api.example.com/oauth/token"
    },
    "sync_frequency": "daily",
    "entities": ["persons", "legal_entities", "contact_data", "invoices", "budget"]
  }
}
```

## Usage

### Command Line Interface

**Sync all systems:**
```bash
python main.py --all
```

**Sync specific system:**
```bash
python main.py --system SAP
```

**Sync specific entities:**
```bash
python main.py --system SAP --entity persons legal_entities
```

**Sync in parallel:**
```bash
python main.py --all --parallel
```

**Check sync status:**
```bash
python main.py --status
python main.py --status SAP
```

**Run scheduler (continuous):**
```bash
python main.py --schedule
```

### Programmatic Usage

```python
from src.orchestrator.mdm_orchestrator import MDMOrchestrator

# Initialize orchestrator
orchestrator = MDMOrchestrator('src/config/config.json')

# Sync all systems
results = orchestrator.sync_all_systems()

# Sync specific system
result = orchestrator.sync_system('SAP', ['persons', 'legal_entities'])

# Get sync status
status = orchestrator.get_sync_status('SAP')
```

## Data Flow

1. **Extract** - Data is extracted from external systems via APIs
2. **Transform** - Raw data is transformed to match MDM schema
3. **Load** - Transformed data is loaded into the MDM database using MERGE operations (upsert)
4. **Log** - All sync operations are logged to `Data_Sync_Log` table

## Integration Patterns

### Authentication Methods Supported

- **OAuth2** - For SAP, DATEV
- **API Key** - For RIB FM, RIB iTWO
- **Basic Authentication** - For HAG
- **Bearer Token** - For SD Work

### Data Transformation

Each integrator implements:
- `extract_data()` - Fetches data from external system
- `transform_data()` - Converts to MDM schema format
- `load_data()` - Inserts/updates in database

### Upsert Strategy

All data loading uses SQL MERGE statements to:
- Update existing records (matched by External_ID + Source_System)
- Insert new records
- Preserve audit fields (Created_Date, Modified_Date)

## Monitoring

### Sync Logs

All sync operations are logged in the `Data_Sync_Log` table with:
- System name and entity type
- Records processed, successful, failed
- Status and error messages
- Timing information

### Views

Pre-built views for common queries:
- `vw_Persons_Complete` - Persons with BBO organization info
- `vw_Legal_Entities_Complete` - Legal entities with BBO info
- `vw_Invoices_Summary` - Invoice summary with status

## Extending the System

### Adding a New Integrator

1. Create a new file in `src/integrators/` (e.g., `datev_integrator.py`)
2. Inherit from `BaseIntegrator`
3. Implement required methods:
   - `authenticate()`
   - `extract_data()`
   - `transform_data()`
   - Entity-specific `_load_*()` methods
4. Register in `MDMOrchestrator._initialize_integrators()`

### Adding a New Entity Type

1. Add table to database schema
2. Add entity to integrator's `entities` list in config
3. Implement transformer method in integrator
4. Implement load method in integrator

## Security Considerations

- Store sensitive credentials securely (consider using environment variables or encrypted config)
- Use encrypted database connections
- Implement proper access controls on the MDM database
- Regularly rotate API keys and tokens
- Audit sync logs for anomalies

## Troubleshooting

### Database Connection Issues

- Verify SQL Server is running
- Check ODBC Driver 17 is installed
- Verify connection string in config
- Test connection: `python -c "from src.core.database_connection import DatabaseConnection; db = DatabaseConnection(); print(db.test_connection())"`

### API Authentication Failures

- Verify credentials in config
- Check API endpoints are accessible
- Review authentication method requirements
- Check token expiration for OAuth2

### Data Sync Failures

- Check sync logs in `Data_Sync_Log` table
- Review application logs in `logs/mdm_integration.log`
- Verify data mapping transformations
- Check for data type mismatches

## Future Enhancements

- [ ] Complete integrators for RIB iTWO, HAG, SD Work, DATEV
- [ ] Real-time sync capabilities (webhooks)
- [ ] Data quality validation and cleansing
- [ ] Conflict resolution for duplicate records
- [ ] REST API for MDM data access
- [ ] Web dashboard for monitoring and management
- [ ] Data export capabilities
- [ ] Advanced reporting and analytics

## License

[Specify your license here]

## Contact

[Your contact information]
