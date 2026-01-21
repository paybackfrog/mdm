-- Master Data Management (MDM) Database Schema
-- For Bavarian Diocese (Bistum Bayern)
-- Core Master Data Entities

USE [MDM_Database]
GO

-- =============================================
-- Core Reference Tables
-- =============================================

-- BBO-ID Reference (Bavarian Diocese Organization Identifier)
CREATE TABLE [dbo].[BBO_Reference] (
    [BBO_ID] NVARCHAR(50) PRIMARY KEY,
    [Organization_Name] NVARCHAR(255) NOT NULL,
    [Organization_Type] NVARCHAR(50) NULL, -- e.g., 'Pfarrei', 'Schule', 'Verwaltung'
    [Parent_BBO_ID] NVARCHAR(50) NULL,
    [Is_Active] BIT DEFAULT 1,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    [Source_System] NVARCHAR(50) NULL, -- Which system this came from
    [External_ID] NVARCHAR(100) NULL, -- External system reference
    CONSTRAINT [FK_BBO_Reference_Parent] FOREIGN KEY ([Parent_BBO_ID]) 
        REFERENCES [dbo].[BBO_Reference]([BBO_ID])
);
GO

CREATE INDEX [IX_BBO_Reference_Parent] ON [dbo].[BBO_Reference]([Parent_BBO_ID]);
CREATE INDEX [IX_BBO_Reference_Source] ON [dbo].[BBO_Reference]([Source_System], [External_ID]);
GO

-- =============================================
-- Legal Entities (Rechtsträger)
-- =============================================

CREATE TABLE [dbo].[Legal_Entities] (
    [Legal_Entity_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [BBO_ID] NVARCHAR(50) NULL,
    [Legal_Name] NVARCHAR(255) NOT NULL,
    [Legal_Form] NVARCHAR(50) NULL, -- e.g., 'e.V.', 'GmbH', 'Stiftung'
    [Tax_ID] NVARCHAR(50) NULL,
    [Registration_Number] NVARCHAR(100) NULL,
    [Registration_Court] NVARCHAR(255) NULL,
    [Is_Active] BIT DEFAULT 1,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL,
    CONSTRAINT [FK_Legal_Entities_BBO] FOREIGN KEY ([BBO_ID]) 
        REFERENCES [dbo].[BBO_Reference]([BBO_ID])
);
GO

CREATE INDEX [IX_Legal_Entities_BBO] ON [dbo].[Legal_Entities]([BBO_ID]);
CREATE INDEX [IX_Legal_Entities_Source] ON [dbo].[Legal_Entities]([Source_System], [External_ID]);
CREATE INDEX [IX_Legal_Entities_TaxID] ON [dbo].[Legal_Entities]([Tax_ID]);
GO

-- =============================================
-- Persons (Personen)
-- =============================================

CREATE TABLE [dbo].[Persons] (
    [Person_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [BBO_ID] NVARCHAR(50) NULL,
    [Title] NVARCHAR(50) NULL, -- e.g., 'Pfarrer', 'Dr.', 'Prof.'
    [First_Name] NVARCHAR(100) NOT NULL,
    [Last_Name] NVARCHAR(100) NOT NULL,
    [Middle_Name] NVARCHAR(100) NULL,
    [Date_of_Birth] DATE NULL,
    [Gender] NVARCHAR(10) NULL,
    [Nationality] NVARCHAR(50) NULL,
    [Employee_Number] NVARCHAR(50) NULL,
    [Role] NVARCHAR(100) NULL, -- e.g., 'Priest', 'Administrator', 'Teacher'
    [Is_Active] BIT DEFAULT 1,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL,
    CONSTRAINT [FK_Persons_BBO] FOREIGN KEY ([BBO_ID]) 
        REFERENCES [dbo].[BBO_Reference]([BBO_ID])
);
GO

CREATE INDEX [IX_Persons_BBO] ON [dbo].[Persons]([BBO_ID]);
CREATE INDEX [IX_Persons_Source] ON [dbo].[Persons]([Source_System], [External_ID]);
CREATE INDEX [IX_Persons_Name] ON [dbo].[Persons]([Last_Name], [First_Name]);
CREATE INDEX [IX_Persons_Employee] ON [dbo].[Persons]([Employee_Number]);
GO

-- =============================================
-- Contact Data (Kontaktdaten)
-- =============================================

CREATE TABLE [dbo].[Contact_Data] (
    [Contact_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [Entity_Type] NVARCHAR(50) NOT NULL, -- 'Person', 'Legal_Entity', 'BBO'
    [Entity_ID] BIGINT NOT NULL, -- References Person_ID or Legal_Entity_ID
    [Contact_Type] NVARCHAR(50) NOT NULL, -- 'Email', 'Phone', 'Address', 'Fax', 'Mobile'
    [Contact_Value] NVARCHAR(500) NOT NULL,
    [Is_Primary] BIT DEFAULT 0,
    [Is_Active] BIT DEFAULT 1,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL
);
GO

CREATE INDEX [IX_Contact_Data_Entity] ON [dbo].[Contact_Data]([Entity_Type], [Entity_ID]);
CREATE INDEX [IX_Contact_Data_Type] ON [dbo].[Contact_Data]([Contact_Type]);
CREATE INDEX [IX_Contact_Data_Value] ON [dbo].[Contact_Data]([Contact_Value]);
GO

-- =============================================
-- Address Details (Extended Contact Data)
-- =============================================

CREATE TABLE [dbo].[Addresses] (
    [Address_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [Contact_ID] BIGINT NOT NULL,
    [Street] NVARCHAR(255) NULL,
    [Street_Number] NVARCHAR(20) NULL,
    [Postal_Code] NVARCHAR(20) NULL,
    [City] NVARCHAR(100) NULL,
    [State] NVARCHAR(100) NULL,
    [Country] NVARCHAR(100) DEFAULT 'Deutschland',
    [Is_Primary] BIT DEFAULT 0,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT [FK_Addresses_Contact] FOREIGN KEY ([Contact_ID]) 
        REFERENCES [dbo].[Contact_Data]([Contact_ID])
);
GO

CREATE INDEX [IX_Addresses_Contact] ON [dbo].[Addresses]([Contact_ID]);
CREATE INDEX [IX_Addresses_Postal] ON [dbo].[Addresses]([Postal_Code], [City]);
GO

-- =============================================
-- System Integration Tracking
-- =============================================

CREATE TABLE [dbo].[System_Integrations] (
    [Integration_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [System_Name] NVARCHAR(50) NOT NULL, -- 'SAP', 'RIB_FM', 'RIB_iTWO', 'HAG', 'SD_Work', 'DATEV'
    [Integration_Type] NVARCHAR(50) NOT NULL, -- 'API', 'Database', 'File'
    [Connection_String] NVARCHAR(500) NULL, -- Encrypted
    [API_Endpoint] NVARCHAR(500) NULL,
    [API_Key] NVARCHAR(500) NULL, -- Encrypted
    [Is_Active] BIT DEFAULT 1,
    [Last_Sync_Date] DATETIME2 NULL,
    [Sync_Frequency] NVARCHAR(50) NULL, -- 'Daily', 'Hourly', 'Real-time'
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE()
);
GO

CREATE INDEX [IX_System_Integrations_Name] ON [dbo].[System_Integrations]([System_Name]);
GO

-- =============================================
-- Data Sync Log
-- =============================================

CREATE TABLE [dbo].[Data_Sync_Log] (
    [Log_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [System_Name] NVARCHAR(50) NOT NULL,
    [Entity_Type] NVARCHAR(50) NOT NULL, -- 'Person', 'Legal_Entity', 'Contact', 'BBO'
    [Operation] NVARCHAR(50) NOT NULL, -- 'INSERT', 'UPDATE', 'DELETE', 'SYNC'
    [Records_Processed] INT DEFAULT 0,
    [Records_Successful] INT DEFAULT 0,
    [Records_Failed] INT DEFAULT 0,
    [Status] NVARCHAR(50) NOT NULL, -- 'Success', 'Failed', 'Partial'
    [Error_Message] NVARCHAR(MAX) NULL,
    [Start_Time] DATETIME2 NOT NULL,
    [End_Time] DATETIME2 NULL,
    [Duration_Seconds] AS DATEDIFF(SECOND, [Start_Time], [End_Time])
);
GO

CREATE INDEX [IX_Data_Sync_Log_System] ON [dbo].[Data_Sync_Log]([System_Name], [Start_Time]);
CREATE INDEX [IX_Data_Sync_Log_Status] ON [dbo].[Data_Sync_Log]([Status], [Start_Time]);
GO

-- =============================================
-- Data Mapping Configuration
-- =============================================

CREATE TABLE [dbo].[Data_Mapping] (
    [Mapping_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [System_Name] NVARCHAR(50) NOT NULL,
    [Source_Field] NVARCHAR(100) NOT NULL,
    [Target_Table] NVARCHAR(100) NOT NULL,
    [Target_Field] NVARCHAR(100) NOT NULL,
    [Transformation_Rule] NVARCHAR(500) NULL, -- JSON or SQL expression
    [Is_Active] BIT DEFAULT 1,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE()
);
GO

CREATE INDEX [IX_Data_Mapping_System] ON [dbo].[Data_Mapping]([System_Name], [Is_Active]);
GO

-- =============================================
-- Facility Management Entities (from RIB FM)
-- =============================================

CREATE TABLE [dbo].[Facilities] (
    [Facility_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [BBO_ID] NVARCHAR(50) NULL,
    [Facility_Name] NVARCHAR(255) NOT NULL,
    [Facility_Type] NVARCHAR(100) NULL, -- 'Church', 'School', 'Office', 'Residence'
    [Legal_Entity_ID] BIGINT NULL,
    [Is_Active] BIT DEFAULT 1,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL,
    CONSTRAINT [FK_Facilities_BBO] FOREIGN KEY ([BBO_ID]) 
        REFERENCES [dbo].[BBO_Reference]([BBO_ID]),
    CONSTRAINT [FK_Facilities_Legal] FOREIGN KEY ([Legal_Entity_ID]) 
        REFERENCES [dbo].[Legal_Entities]([Legal_Entity_ID])
);
GO

CREATE INDEX [IX_Facilities_BBO] ON [dbo].[Facilities]([BBO_ID]);
CREATE INDEX [IX_Facilities_Source] ON [dbo].[Facilities]([Source_System], [External_ID]);
GO

-- =============================================
-- Facility Defects (Mangel Facility Mgmt)
-- =============================================

CREATE TABLE [dbo].[Facility_Defects] (
    [Defect_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [Facility_ID] BIGINT NOT NULL,
    [Defect_Description] NVARCHAR(MAX) NOT NULL,
    [Defect_Type] NVARCHAR(100) NULL,
    [Priority] NVARCHAR(50) NULL, -- 'Low', 'Medium', 'High', 'Critical'
    [Status] NVARCHAR(50) DEFAULT 'Open', -- 'Open', 'In Progress', 'Resolved', 'Closed'
    [Reported_Date] DATETIME2 DEFAULT GETDATE(),
    [Resolved_Date] DATETIME2 NULL,
    [Reported_By_Person_ID] BIGINT NULL,
    [Assigned_To_Person_ID] BIGINT NULL,
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL,
    CONSTRAINT [FK_Facility_Defects_Facility] FOREIGN KEY ([Facility_ID]) 
        REFERENCES [dbo].[Facilities]([Facility_ID]),
    CONSTRAINT [FK_Facility_Defects_Reported] FOREIGN KEY ([Reported_By_Person_ID]) 
        REFERENCES [dbo].[Persons]([Person_ID]),
    CONSTRAINT [FK_Facility_Defects_Assigned] FOREIGN KEY ([Assigned_To_Person_ID]) 
        REFERENCES [dbo].[Persons]([Person_ID])
);
GO

CREATE INDEX [IX_Facility_Defects_Facility] ON [dbo].[Facility_Defects]([Facility_ID], [Status]);
CREATE INDEX [IX_Facility_Defects_Status] ON [dbo].[Facility_Defects]([Status], [Reported_Date]);
GO

-- =============================================
-- Craftsman Orders (Auftrag Handwerker)
-- =============================================

CREATE TABLE [dbo].[Craftsman_Orders] (
    [Order_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [Defect_ID] BIGINT NULL,
    [Facility_ID] BIGINT NOT NULL,
    [Order_Number] NVARCHAR(100) NULL,
    [Order_Description] NVARCHAR(MAX) NULL,
    [Craftsman_Name] NVARCHAR(255) NULL,
    [Craftsman_Contact] NVARCHAR(500) NULL,
    [Order_Date] DATETIME2 DEFAULT GETDATE(),
    [Completion_Date] DATETIME2 NULL,
    [Status] NVARCHAR(50) DEFAULT 'Pending', -- 'Pending', 'In Progress', 'Completed', 'Cancelled'
    [Cost_Estimate] DECIMAL(18,2) NULL,
    [Actual_Cost] DECIMAL(18,2) NULL,
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL,
    CONSTRAINT [FK_Craftsman_Orders_Defect] FOREIGN KEY ([Defect_ID]) 
        REFERENCES [dbo].[Facility_Defects]([Defect_ID]),
    CONSTRAINT [FK_Craftsman_Orders_Facility] FOREIGN KEY ([Facility_ID]) 
        REFERENCES [dbo].[Facilities]([Facility_ID])
);
GO

CREATE INDEX [IX_Craftsman_Orders_Defect] ON [dbo].[Craftsman_Orders]([Defect_ID]);
CREATE INDEX [IX_Craftsman_Orders_Facility] ON [dbo].[Craftsman_Orders]([Facility_ID], [Status]);
CREATE INDEX [IX_Craftsman_Orders_Status] ON [dbo].[Craftsman_Orders]([Status], [Order_Date]);
GO

-- =============================================
-- Invoices (Rechnungen)
-- =============================================

CREATE TABLE [dbo].[Invoices] (
    [Invoice_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [Invoice_Number] NVARCHAR(100) NOT NULL,
    [Legal_Entity_ID] BIGINT NULL,
    [BBO_ID] NVARCHAR(50) NULL,
    [Invoice_Date] DATE NOT NULL,
    [Due_Date] DATE NULL,
    [Amount] DECIMAL(18,2) NOT NULL,
    [Currency] NVARCHAR(10) DEFAULT 'EUR',
    [Status] NVARCHAR(50) DEFAULT 'Pending', -- 'Pending', 'Approved', 'Paid', 'Rejected'
    [Payment_Date] DATETIME2 NULL,
    [Payment_Reference] NVARCHAR(100) NULL,
    [Vendor_Name] NVARCHAR(255) NULL,
    [Vendor_Tax_ID] NVARCHAR(50) NULL,
    [Description] NVARCHAR(MAX) NULL,
    [Craftsman_Order_ID] BIGINT NULL,
    [Budget_Category] NVARCHAR(100) NULL,
    [Is_Checked] BIT DEFAULT 0, -- Re -> prüfen
    [Checked_By_Person_ID] BIGINT NULL,
    [Checked_Date] DATETIME2 NULL,
    [Source_System] NVARCHAR(50) NULL,
    [External_ID] NVARCHAR(100) NULL,
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT [FK_Invoices_Legal] FOREIGN KEY ([Legal_Entity_ID]) 
        REFERENCES [dbo].[Legal_Entities]([Legal_Entity_ID]),
    CONSTRAINT [FK_Invoices_BBO] FOREIGN KEY ([BBO_ID]) 
        REFERENCES [dbo].[BBO_Reference]([BBO_ID]),
    CONSTRAINT [FK_Invoices_Craftsman] FOREIGN KEY ([Craftsman_Order_ID]) 
        REFERENCES [dbo].[Craftsman_Orders]([Order_ID]),
    CONSTRAINT [FK_Invoices_Checked] FOREIGN KEY ([Checked_By_Person_ID]) 
        REFERENCES [dbo].[Persons]([Person_ID])
);
GO

CREATE INDEX [IX_Invoices_Number] ON [dbo].[Invoices]([Invoice_Number]);
CREATE INDEX [IX_Invoices_Status] ON [dbo].[Invoices]([Status], [Invoice_Date]);
CREATE INDEX [IX_Invoices_BBO] ON [dbo].[Invoices]([BBO_ID]);
CREATE INDEX [IX_Invoices_Checked] ON [dbo].[Invoices]([Is_Checked], [Checked_Date]);
GO

-- =============================================
-- Budget
-- =============================================

CREATE TABLE [dbo].[Budget] (
    [Budget_ID] BIGINT IDENTITY(1,1) PRIMARY KEY,
    [BBO_ID] NVARCHAR(50) NOT NULL,
    [Legal_Entity_ID] BIGINT NULL,
    [Budget_Year] INT NOT NULL,
    [Budget_Category] NVARCHAR(100) NOT NULL,
    [Budgeted_Amount] DECIMAL(18,2) NOT NULL,
    [Spent_Amount] DECIMAL(18,2) DEFAULT 0,
    [Remaining_Amount] AS ([Budgeted_Amount] - [Spent_Amount]),
    [Currency] NVARCHAR(10) DEFAULT 'EUR',
    [Created_Date] DATETIME2 DEFAULT GETDATE(),
    [Modified_Date] DATETIME2 DEFAULT GETDATE(),
    [Source_System] NVARCHAR(50) NULL,
    CONSTRAINT [FK_Budget_BBO] FOREIGN KEY ([BBO_ID]) 
        REFERENCES [dbo].[BBO_Reference]([BBO_ID]),
    CONSTRAINT [FK_Budget_Legal] FOREIGN KEY ([Legal_Entity_ID]) 
        REFERENCES [dbo].[Legal_Entities]([Legal_Entity_ID])
);
GO

CREATE INDEX [IX_Budget_BBO] ON [dbo].[Budget]([BBO_ID], [Budget_Year]);
CREATE INDEX [IX_Budget_Category] ON [dbo].[Budget]([Budget_Category], [Budget_Year]);
GO

-- =============================================
-- Views for Common Queries
-- =============================================

-- View: Complete Person Information
CREATE VIEW [dbo].[vw_Persons_Complete] AS
SELECT 
    p.[Person_ID],
    p.[BBO_ID],
    b.[Organization_Name] AS [BBO_Organization],
    p.[Title],
    p.[First_Name],
    p.[Last_Name],
    p.[Middle_Name],
    p.[Full_Name] = CONCAT(p.[Title] + ' ', p.[First_Name], ' ', p.[Middle_Name] + ' ', p.[Last_Name]),
    p.[Date_of_Birth],
    p.[Role],
    p.[Employee_Number],
    p.[Is_Active],
    p.[Source_System]
FROM [dbo].[Persons] p
LEFT JOIN [dbo].[BBO_Reference] b ON p.[BBO_ID] = b.[BBO_ID];
GO

-- View: Legal Entities with Contact Information
CREATE VIEW [dbo].[vw_Legal_Entities_Complete] AS
SELECT 
    le.[Legal_Entity_ID],
    le.[BBO_ID],
    b.[Organization_Name] AS [BBO_Organization],
    le.[Legal_Name],
    le.[Legal_Form],
    le.[Tax_ID],
    le.[Is_Active],
    le.[Source_System]
FROM [dbo].[Legal_Entities] le
LEFT JOIN [dbo].[BBO_Reference] b ON le.[BBO_ID] = b.[BBO_ID];
GO

-- View: Invoice Summary with Status
CREATE VIEW [dbo].[vw_Invoices_Summary] AS
SELECT 
    i.[Invoice_ID],
    i.[Invoice_Number],
    i.[BBO_ID],
    b.[Organization_Name] AS [BBO_Organization],
    i.[Invoice_Date],
    i.[Amount],
    i.[Status],
    i.[Is_Checked],
    i.[Checked_Date],
    p.[First_Name] + ' ' + p.[Last_Name] AS [Checked_By],
    i.[Source_System]
FROM [dbo].[Invoices] i
LEFT JOIN [dbo].[BBO_Reference] b ON i.[BBO_ID] = b.[BBO_ID]
LEFT JOIN [dbo].[Persons] p ON i.[Checked_By_Person_ID] = p.[Person_ID];
GO
