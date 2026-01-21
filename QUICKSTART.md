# MDM System Quick Start Guide

## Prerequisites Checklist

- [ ] Python 3.8+ installed
- [ ] Microsoft SQL Server installed and running
- [ ] ODBC Driver 17 for SQL Server installed
- [ ] Access credentials for integrated systems (SAP, RIB FM, etc.)

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Create Database

Using SQL Server Management Studio or `sqlcmd`:

```sql
CREATE DATABASE MDM_Database;
GO
```

## Step 3: Run Database Schema

```bash
sqlcmd -S localhost -d MDM_Database -i database/schema/mdm_core_schema.sql
```

Or using SQL Server Management Studio:
1. Open `database/schema/mdm_core_schema.sql`
2. Connect to your SQL Server
3. Execute the script

## Step 4: Configure System

1. Copy the example config:
   ```bash
   cp src/config/config.json.example src/config/config.json
   ```

2. Edit `src/config/config.json`:
   - Update database connection details
   - Configure each system's API endpoints and credentials
   - Enable systems you want to use (`"enabled": true`)

## Step 5: Test Database Connection

```bash
python -c "from src.core.database_connection import DatabaseConnection; db = DatabaseConnection(); print('Connection OK!' if db.test_connection() else 'Connection Failed!')"
```

## Step 6: Run Your First Sync

### Sync all enabled systems:
```bash
python main.py --all
```

### Sync specific system:
```bash
python main.py --system SAP
```

### Sync specific entities:
```bash
python main.py --system SAP --entity persons legal_entities
```

## Step 7: Check Sync Status

```bash
python main.py --status
```

## Step 8: Set Up Scheduled Syncs (Optional)

For continuous operation, run the scheduler:

```bash
python main.py --schedule
```

Or set up as a Windows service / scheduled task.

## Common Issues

### "ODBC Driver 17 for SQL Server not found"

Download and install from: https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server

### "Database connection failed"

- Verify SQL Server is running
- Check server name and database name in config
- Verify Windows Authentication or SQL Authentication credentials

### "Authentication failed for [System]"

- Verify API credentials in config
- Check API endpoints are accessible
- Review system-specific authentication requirements

## Next Steps

1. Review the full [README.md](README.md) for detailed documentation
2. Customize data transformations in integrator classes
3. Add additional integrators for remaining systems
4. Set up monitoring and alerting for sync operations

## Getting Help

- Check logs in `logs/mdm_integration.log`
- Review sync status in database: `SELECT * FROM [dbo].[Data_Sync_Log] ORDER BY Start_Time DESC`
- Verify system configurations match API documentation
