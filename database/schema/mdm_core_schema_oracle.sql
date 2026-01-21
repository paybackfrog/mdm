-- Master Data Management (MDM) Database Schema - Oracle Version
-- For Bavarian Diocese (Bistum Bayern)
-- Core Master Data Entities
-- Compatible with Oracle Database 12c and higher

-- =============================================
-- Sequences for IDENTITY columns
-- =============================================

CREATE SEQUENCE SEQ_Legal_Entity_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Person_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Contact_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Address_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Integration_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Log_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Mapping_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Facility_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Defect_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Order_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Invoice_ID START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE SEQ_Budget_ID START WITH 1 INCREMENT BY 1;

-- =============================================
-- Core Reference Tables
-- =============================================

-- BBO-ID Reference (Bavarian Diocese Organization Identifier)
CREATE TABLE BBO_Reference (
    BBO_ID VARCHAR2(50) PRIMARY KEY,
    Organization_Name VARCHAR2(255) NOT NULL,
    Organization_Type VARCHAR2(50), -- e.g., 'Pfarrei', 'Schule', 'Verwaltung'
    Parent_BBO_ID VARCHAR2(50),
    Is_Active NUMBER(1) DEFAULT 1,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Source_System VARCHAR2(50), -- Which system this came from
    External_ID VARCHAR2(100), -- External system reference
    CONSTRAINT FK_BBO_Reference_Parent FOREIGN KEY (Parent_BBO_ID) 
        REFERENCES BBO_Reference(BBO_ID)
);

CREATE INDEX IX_BBO_Reference_Parent ON BBO_Reference(Parent_BBO_ID);
CREATE INDEX IX_BBO_Reference_Source ON BBO_Reference(Source_System, External_ID);

-- =============================================
-- Legal Entities (Rechtsträger)
-- =============================================

CREATE TABLE Legal_Entities (
    Legal_Entity_ID NUMBER(19,0) PRIMARY KEY,
    BBO_ID VARCHAR2(50),
    Legal_Name VARCHAR2(255) NOT NULL,
    Legal_Form VARCHAR2(50), -- e.g., 'e.V.', 'GmbH', 'Stiftung'
    Tax_ID VARCHAR2(50),
    Registration_Number VARCHAR2(100),
    Registration_Court VARCHAR2(255),
    Is_Active NUMBER(1) DEFAULT 1,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100),
    CONSTRAINT FK_Legal_Entities_BBO FOREIGN KEY (BBO_ID) 
        REFERENCES BBO_Reference(BBO_ID)
);

CREATE INDEX IX_Legal_Entities_BBO ON Legal_Entities(BBO_ID);
CREATE INDEX IX_Legal_Entities_Source ON Legal_Entities(Source_System, External_ID);
CREATE INDEX IX_Legal_Entities_TaxID ON Legal_Entities(Tax_ID);

-- Trigger for Legal_Entity_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Legal_Entity_ID
    BEFORE INSERT ON Legal_Entities
    FOR EACH ROW
BEGIN
    IF :NEW.Legal_Entity_ID IS NULL THEN
        :NEW.Legal_Entity_ID := SEQ_Legal_Entity_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Persons (Personen)
-- =============================================

CREATE TABLE Persons (
    Person_ID NUMBER(19,0) PRIMARY KEY,
    BBO_ID VARCHAR2(50),
    Title VARCHAR2(50), -- e.g., 'Pfarrer', 'Dr.', 'Prof.'
    First_Name VARCHAR2(100) NOT NULL,
    Last_Name VARCHAR2(100) NOT NULL,
    Middle_Name VARCHAR2(100),
    Date_of_Birth DATE,
    Gender VARCHAR2(10),
    Nationality VARCHAR2(50),
    Employee_Number VARCHAR2(50),
    Role VARCHAR2(100), -- e.g., 'Priest', 'Administrator', 'Teacher'
    Is_Active NUMBER(1) DEFAULT 1,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100),
    CONSTRAINT FK_Persons_BBO FOREIGN KEY (BBO_ID) 
        REFERENCES BBO_Reference(BBO_ID)
);

CREATE INDEX IX_Persons_BBO ON Persons(BBO_ID);
CREATE INDEX IX_Persons_Source ON Persons(Source_System, External_ID);
CREATE INDEX IX_Persons_Name ON Persons(Last_Name, First_Name);
CREATE INDEX IX_Persons_Employee ON Persons(Employee_Number);

-- Trigger for Person_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Person_ID
    BEFORE INSERT ON Persons
    FOR EACH ROW
BEGIN
    IF :NEW.Person_ID IS NULL THEN
        :NEW.Person_ID := SEQ_Person_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Contact Data (Kontaktdaten)
-- =============================================

CREATE TABLE Contact_Data (
    Contact_ID NUMBER(19,0) PRIMARY KEY,
    Entity_Type VARCHAR2(50) NOT NULL, -- 'Person', 'Legal_Entity', 'BBO'
    Entity_ID NUMBER(19,0) NOT NULL, -- References Person_ID or Legal_Entity_ID
    Contact_Type VARCHAR2(50) NOT NULL, -- 'Email', 'Phone', 'Address', 'Fax', 'Mobile'
    Contact_Value VARCHAR2(500) NOT NULL,
    Is_Primary NUMBER(1) DEFAULT 0,
    Is_Active NUMBER(1) DEFAULT 1,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100)
);

CREATE INDEX IX_Contact_Data_Entity ON Contact_Data(Entity_Type, Entity_ID);
CREATE INDEX IX_Contact_Data_Type ON Contact_Data(Contact_Type);
CREATE INDEX IX_Contact_Data_Value ON Contact_Data(Contact_Value);

-- Trigger for Contact_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Contact_ID
    BEFORE INSERT ON Contact_Data
    FOR EACH ROW
BEGIN
    IF :NEW.Contact_ID IS NULL THEN
        :NEW.Contact_ID := SEQ_Contact_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Address Details (Extended Contact Data)
-- =============================================

CREATE TABLE Addresses (
    Address_ID NUMBER(19,0) PRIMARY KEY,
    Contact_ID NUMBER(19,0) NOT NULL,
    Street VARCHAR2(255),
    Street_Number VARCHAR2(20),
    Postal_Code VARCHAR2(20),
    City VARCHAR2(100),
    State VARCHAR2(100),
    Country VARCHAR2(100) DEFAULT 'Deutschland',
    Is_Primary NUMBER(1) DEFAULT 0,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    CONSTRAINT FK_Addresses_Contact FOREIGN KEY (Contact_ID) 
        REFERENCES Contact_Data(Contact_ID)
);

CREATE INDEX IX_Addresses_Contact ON Addresses(Contact_ID);
CREATE INDEX IX_Addresses_Postal ON Addresses(Postal_Code, City);

-- Trigger for Address_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Address_ID
    BEFORE INSERT ON Addresses
    FOR EACH ROW
BEGIN
    IF :NEW.Address_ID IS NULL THEN
        :NEW.Address_ID := SEQ_Address_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- System Integration Tracking
-- =============================================

CREATE TABLE System_Integrations (
    Integration_ID NUMBER(19,0) PRIMARY KEY,
    System_Name VARCHAR2(50) NOT NULL, -- 'SAP', 'RIB_FM', 'RIB_iTWO', 'HAG', 'SD_Work', 'DATEV'
    Integration_Type VARCHAR2(50) NOT NULL, -- 'API', 'Database', 'File'
    Connection_String VARCHAR2(500), -- Encrypted
    API_Endpoint VARCHAR2(500),
    API_Key VARCHAR2(500), -- Encrypted
    Is_Active NUMBER(1) DEFAULT 1,
    Last_Sync_Date TIMESTAMP,
    Sync_Frequency VARCHAR2(50), -- 'Daily', 'Hourly', 'Real-time'
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP
);

CREATE INDEX IX_System_Integrations_Name ON System_Integrations(System_Name);

-- Trigger for Integration_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Integration_ID
    BEFORE INSERT ON System_Integrations
    FOR EACH ROW
BEGIN
    IF :NEW.Integration_ID IS NULL THEN
        :NEW.Integration_ID := SEQ_Integration_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Data Sync Log
-- =============================================

CREATE TABLE Data_Sync_Log (
    Log_ID NUMBER(19,0) PRIMARY KEY,
    System_Name VARCHAR2(50) NOT NULL,
    Entity_Type VARCHAR2(50) NOT NULL, -- 'Person', 'Legal_Entity', 'Contact', 'BBO'
    Operation VARCHAR2(50) NOT NULL, -- 'INSERT', 'UPDATE', 'DELETE', 'SYNC'
    Records_Processed NUMBER(10,0) DEFAULT 0,
    Records_Successful NUMBER(10,0) DEFAULT 0,
    Records_Failed NUMBER(10,0) DEFAULT 0,
    Status VARCHAR2(50) NOT NULL, -- 'Success', 'Failed', 'Partial'
    Error_Message CLOB,
    Start_Time TIMESTAMP NOT NULL,
    End_Time TIMESTAMP,
    Duration_Seconds NUMBER(10,0) GENERATED ALWAYS AS (
        EXTRACT(DAY FROM (End_Time - Start_Time)) * 86400 +
        EXTRACT(HOUR FROM (End_Time - Start_Time)) * 3600 +
        EXTRACT(MINUTE FROM (End_Time - Start_Time)) * 60 +
        EXTRACT(SECOND FROM (End_Time - Start_Time))
    ) VIRTUAL
);

CREATE INDEX IX_Data_Sync_Log_System ON Data_Sync_Log(System_Name, Start_Time);
CREATE INDEX IX_Data_Sync_Log_Status ON Data_Sync_Log(Status, Start_Time);

-- Trigger for Log_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Log_ID
    BEFORE INSERT ON Data_Sync_Log
    FOR EACH ROW
BEGIN
    IF :NEW.Log_ID IS NULL THEN
        :NEW.Log_ID := SEQ_Log_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Data Mapping Configuration
-- =============================================

CREATE TABLE Data_Mapping (
    Mapping_ID NUMBER(19,0) PRIMARY KEY,
    System_Name VARCHAR2(50) NOT NULL,
    Source_Field VARCHAR2(100) NOT NULL,
    Target_Table VARCHAR2(100) NOT NULL,
    Target_Field VARCHAR2(100) NOT NULL,
    Transformation_Rule VARCHAR2(500), -- JSON or SQL expression
    Is_Active NUMBER(1) DEFAULT 1,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP
);

CREATE INDEX IX_Data_Mapping_System ON Data_Mapping(System_Name, Is_Active);

-- Trigger for Mapping_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Mapping_ID
    BEFORE INSERT ON Data_Mapping
    FOR EACH ROW
BEGIN
    IF :NEW.Mapping_ID IS NULL THEN
        :NEW.Mapping_ID := SEQ_Mapping_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Facility Management Entities (from RIB FM)
-- =============================================

CREATE TABLE Facilities (
    Facility_ID NUMBER(19,0) PRIMARY KEY,
    BBO_ID VARCHAR2(50),
    Facility_Name VARCHAR2(255) NOT NULL,
    Facility_Type VARCHAR2(100), -- 'Church', 'School', 'Office', 'Residence'
    Legal_Entity_ID NUMBER(19,0),
    Is_Active NUMBER(1) DEFAULT 1,
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100),
    CONSTRAINT FK_Facilities_BBO FOREIGN KEY (BBO_ID) 
        REFERENCES BBO_Reference(BBO_ID),
    CONSTRAINT FK_Facilities_Legal FOREIGN KEY (Legal_Entity_ID) 
        REFERENCES Legal_Entities(Legal_Entity_ID)
);

CREATE INDEX IX_Facilities_BBO ON Facilities(BBO_ID);
CREATE INDEX IX_Facilities_Source ON Facilities(Source_System, External_ID);

-- Trigger for Facility_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Facility_ID
    BEFORE INSERT ON Facilities
    FOR EACH ROW
BEGIN
    IF :NEW.Facility_ID IS NULL THEN
        :NEW.Facility_ID := SEQ_Facility_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Facility Defects (Mangel Facility Mgmt)
-- =============================================

CREATE TABLE Facility_Defects (
    Defect_ID NUMBER(19,0) PRIMARY KEY,
    Facility_ID NUMBER(19,0) NOT NULL,
    Defect_Description CLOB NOT NULL,
    Defect_Type VARCHAR2(100),
    Priority VARCHAR2(50), -- 'Low', 'Medium', 'High', 'Critical'
    Status VARCHAR2(50) DEFAULT 'Open', -- 'Open', 'In Progress', 'Resolved', 'Closed'
    Reported_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Resolved_Date TIMESTAMP,
    Reported_By_Person_ID NUMBER(19,0),
    Assigned_To_Person_ID NUMBER(19,0),
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100),
    CONSTRAINT FK_Facility_Defects_Facility FOREIGN KEY (Facility_ID) 
        REFERENCES Facilities(Facility_ID),
    CONSTRAINT FK_Facility_Defects_Reported FOREIGN KEY (Reported_By_Person_ID) 
        REFERENCES Persons(Person_ID),
    CONSTRAINT FK_Facility_Defects_Assigned FOREIGN KEY (Assigned_To_Person_ID) 
        REFERENCES Persons(Person_ID)
);

CREATE INDEX IX_Facility_Defects_Facility ON Facility_Defects(Facility_ID, Status);
CREATE INDEX IX_Facility_Defects_Status ON Facility_Defects(Status, Reported_Date);

-- Trigger for Defect_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Defect_ID
    BEFORE INSERT ON Facility_Defects
    FOR EACH ROW
BEGIN
    IF :NEW.Defect_ID IS NULL THEN
        :NEW.Defect_ID := SEQ_Defect_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Craftsman Orders (Auftrag Handwerker)
-- =============================================

CREATE TABLE Craftsman_Orders (
    Order_ID NUMBER(19,0) PRIMARY KEY,
    Defect_ID NUMBER(19,0),
    Facility_ID NUMBER(19,0) NOT NULL,
    Order_Number VARCHAR2(100),
    Order_Description CLOB,
    Craftsman_Name VARCHAR2(255),
    Craftsman_Contact VARCHAR2(500),
    Order_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Completion_Date TIMESTAMP,
    Status VARCHAR2(50) DEFAULT 'Pending', -- 'Pending', 'In Progress', 'Completed', 'Cancelled'
    Cost_Estimate NUMBER(18,2),
    Actual_Cost NUMBER(18,2),
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100),
    CONSTRAINT FK_Craftsman_Orders_Defect FOREIGN KEY (Defect_ID) 
        REFERENCES Facility_Defects(Defect_ID),
    CONSTRAINT FK_Craftsman_Orders_Facility FOREIGN KEY (Facility_ID) 
        REFERENCES Facilities(Facility_ID)
);

CREATE INDEX IX_Craftsman_Orders_Defect ON Craftsman_Orders(Defect_ID);
CREATE INDEX IX_Craftsman_Orders_Facility ON Craftsman_Orders(Facility_ID, Status);
CREATE INDEX IX_Craftsman_Orders_Status ON Craftsman_Orders(Status, Order_Date);

-- Trigger for Order_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Order_ID
    BEFORE INSERT ON Craftsman_Orders
    FOR EACH ROW
BEGIN
    IF :NEW.Order_ID IS NULL THEN
        :NEW.Order_ID := SEQ_Order_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Invoices (Rechnungen)
-- =============================================

CREATE TABLE Invoices (
    Invoice_ID NUMBER(19,0) PRIMARY KEY,
    Invoice_Number VARCHAR2(100) NOT NULL,
    Legal_Entity_ID NUMBER(19,0),
    BBO_ID VARCHAR2(50),
    Invoice_Date DATE NOT NULL,
    Due_Date DATE,
    Amount NUMBER(18,2) NOT NULL,
    Currency VARCHAR2(10) DEFAULT 'EUR',
    Status VARCHAR2(50) DEFAULT 'Pending', -- 'Pending', 'Approved', 'Paid', 'Rejected'
    Payment_Date TIMESTAMP,
    Payment_Reference VARCHAR2(100),
    Vendor_Name VARCHAR2(255),
    Vendor_Tax_ID VARCHAR2(50),
    Description CLOB,
    Craftsman_Order_ID NUMBER(19,0),
    Budget_Category VARCHAR2(100),
    Is_Checked NUMBER(1) DEFAULT 0, -- Re -> prüfen
    Checked_By_Person_ID NUMBER(19,0),
    Checked_Date TIMESTAMP,
    Source_System VARCHAR2(50),
    External_ID VARCHAR2(100),
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    CONSTRAINT FK_Invoices_Legal FOREIGN KEY (Legal_Entity_ID) 
        REFERENCES Legal_Entities(Legal_Entity_ID),
    CONSTRAINT FK_Invoices_BBO FOREIGN KEY (BBO_ID) 
        REFERENCES BBO_Reference(BBO_ID),
    CONSTRAINT FK_Invoices_Craftsman FOREIGN KEY (Craftsman_Order_ID) 
        REFERENCES Craftsman_Orders(Order_ID),
    CONSTRAINT FK_Invoices_Checked FOREIGN KEY (Checked_By_Person_ID) 
        REFERENCES Persons(Person_ID)
);

CREATE INDEX IX_Invoices_Number ON Invoices(Invoice_Number);
CREATE INDEX IX_Invoices_Status ON Invoices(Status, Invoice_Date);
CREATE INDEX IX_Invoices_BBO ON Invoices(BBO_ID);
CREATE INDEX IX_Invoices_Checked ON Invoices(Is_Checked, Checked_Date);

-- Trigger for Invoice_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Invoice_ID
    BEFORE INSERT ON Invoices
    FOR EACH ROW
BEGIN
    IF :NEW.Invoice_ID IS NULL THEN
        :NEW.Invoice_ID := SEQ_Invoice_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Budget
-- =============================================

CREATE TABLE Budget (
    Budget_ID NUMBER(19,0) PRIMARY KEY,
    BBO_ID VARCHAR2(50) NOT NULL,
    Legal_Entity_ID NUMBER(19,0),
    Budget_Year NUMBER(10,0) NOT NULL,
    Budget_Category VARCHAR2(100) NOT NULL,
    Budgeted_Amount NUMBER(18,2) NOT NULL,
    Spent_Amount NUMBER(18,2) DEFAULT 0,
    Remaining_Amount NUMBER(18,2) GENERATED ALWAYS AS (Budgeted_Amount - Spent_Amount) VIRTUAL,
    Currency VARCHAR2(10) DEFAULT 'EUR',
    Created_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Modified_Date TIMESTAMP DEFAULT SYSTIMESTAMP,
    Source_System VARCHAR2(50),
    CONSTRAINT FK_Budget_BBO FOREIGN KEY (BBO_ID) 
        REFERENCES BBO_Reference(BBO_ID),
    CONSTRAINT FK_Budget_Legal FOREIGN KEY (Legal_Entity_ID) 
        REFERENCES Legal_Entities(Legal_Entity_ID)
);

CREATE INDEX IX_Budget_BBO ON Budget(BBO_ID, Budget_Year);
CREATE INDEX IX_Budget_Category ON Budget(Budget_Category, Budget_Year);

-- Trigger for Budget_ID auto-increment
CREATE OR REPLACE TRIGGER TRG_Budget_ID
    BEFORE INSERT ON Budget
    FOR EACH ROW
BEGIN
    IF :NEW.Budget_ID IS NULL THEN
        :NEW.Budget_ID := SEQ_Budget_ID.NEXTVAL;
    END IF;
END;
/

-- =============================================
-- Views for Common Queries
-- =============================================

-- View: Complete Person Information
CREATE OR REPLACE VIEW vw_Persons_Complete AS
SELECT 
    p.Person_ID,
    p.BBO_ID,
    b.Organization_Name AS BBO_Organization,
    p.Title,
    p.First_Name,
    p.Last_Name,
    p.Middle_Name,
    TRIM(p.Title || ' ' || p.First_Name || ' ' || NVL(p.Middle_Name, '') || ' ' || p.Last_Name) AS Full_Name,
    p.Date_of_Birth,
    p.Role,
    p.Employee_Number,
    p.Is_Active,
    p.Source_System
FROM Persons p
LEFT JOIN BBO_Reference b ON p.BBO_ID = b.BBO_ID;

-- View: Legal Entities with Contact Information
CREATE OR REPLACE VIEW vw_Legal_Entities_Complete AS
SELECT 
    le.Legal_Entity_ID,
    le.BBO_ID,
    b.Organization_Name AS BBO_Organization,
    le.Legal_Name,
    le.Legal_Form,
    le.Tax_ID,
    le.Is_Active,
    le.Source_System
FROM Legal_Entities le
LEFT JOIN BBO_Reference b ON le.BBO_ID = b.BBO_ID;

-- View: Invoice Summary with Status
CREATE OR REPLACE VIEW vw_Invoices_Summary AS
SELECT 
    i.Invoice_ID,
    i.Invoice_Number,
    i.BBO_ID,
    b.Organization_Name AS BBO_Organization,
    i.Invoice_Date,
    i.Amount,
    i.Status,
    i.Is_Checked,
    i.Checked_Date,
    p.First_Name || ' ' || p.Last_Name AS Checked_By,
    i.Source_System
FROM Invoices i
LEFT JOIN BBO_Reference b ON i.BBO_ID = b.BBO_ID
LEFT JOIN Persons p ON i.Checked_By_Person_ID = p.Person_ID;
