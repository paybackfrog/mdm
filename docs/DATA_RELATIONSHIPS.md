# Data Relationships (Datenverknüpfungen)
## Kritischer Aspekt des MDM Systems

## Übersicht

**Die Verknüpfung der Daten ist extrem wichtig!** Dieses Dokument beschreibt alle kritischen Datenbeziehungen im MDM System.

## Core Relationships

### Personen (Persons)

#### Personen ↔ Organisationen (BBO)
- Jede Person kann einer Organisation (BBO_ID) zugeordnet sein
- Verknüpfung über `Persons.BBO_ID → BBO_Reference.BBO_ID`
- Ermöglicht Zuordnung zu Pfarreien, Schulen, Verwaltungen

#### Personen ↔ Kontaktdaten
- Verknüpfung über `Contact_Data.Entity_Type = 'Person'` und `Contact_Data.Entity_ID = Persons.Person_ID`
- Eine Person kann mehrere Kontaktdaten haben (Email, Telefon, Adressen)
- Primäre Kontakte können markiert werden (`Is_Primary = 1`)

#### Personen ↔ Rechtsträger
- Indirekte Verknüpfung über BBO_ID
- Personen arbeiten für Rechtsträger über ihre Organisation

#### Personen ↔ Personalwesen (Okaevo/AKDB)
- Personalnummer-Verbindung über `Persons.Employee_Number`
- Verknüpfung über `External_ID` mit Source_System = 'Okaevo_AKDB'

#### Personen ↔ Meldedaten (ewo)
- Verknüpfung über persönliche Daten (Name, Geburtsdatum)
- Meldedaten können Kontaktdaten und Adressen ergänzen
- Source_System = 'ewo' identifiziert ewo-Daten

### Rechtsträger (Legal Entities)

#### Rechtsträger ↔ Organisationen (BBO)
- Verknüpfung über `Legal_Entities.BBO_ID → BBO_Reference.BBO_ID`
- Ein Rechtsträger kann mehreren Organisationen zugeordnet sein (über Parent-Child BBO Struktur)

#### Rechtsträger ↔ Kontaktdaten
- Verknüpfung über `Contact_Data.Entity_Type = 'Legal_Entity'` und `Contact_Data.Entity_ID = Legal_Entities.Legal_Entity_ID`
- Geschäftsadressen, Kontaktpersonen

#### Rechtsträger ↔ Einrichtungen (Facilities)
- Verknüpfung über `Facilities.Legal_Entity_ID → Legal_Entities.Legal_Entity_ID`
- Welche Einrichtungen gehören zu welchem Rechtsträger

### Einrichtungen (Facilities)

#### Einrichtungen ↔ Organisationen (BBO)
- Verknüpfung über `Facilities.BBO_ID → BBO_Reference.BBO_ID`
- Welche Einrichtungen gehören zu welcher Organisation

#### Einrichtungen ↔ Mängel (Defects)
- Verknüpfung über `Facility_Defects.Facility_ID → Facilities.Facility_ID`
- Ein Einrichtung kann mehrere Mängel haben

#### Einrichtungen ↔ Handwerkeraufträge
- Verknüpfung über `Craftsman_Orders.Facility_ID → Facilities.Facility_ID`
- Aufträge können zu Mängeln gehören: `Craftsman_Orders.Defect_ID → Facility_Defects.Defect_ID`

### Finanzdaten

#### Rechnungen ↔ Rechtsträger
- Verknüpfung über `Invoices.Legal_Entity_ID → Legal_Entities.Legal_Entity_ID`
- Rechnungen werden für bestimmte Rechtsträger ausgestellt

#### Rechnungen ↔ Organisationen (BBO)
- Verknüpfung über `Invoices.BBO_ID → BBO_Reference.BBO_ID`
- Budgetzuordnung auf Organisationsebene

#### Rechnungen ↔ Handwerkeraufträge
- Verknüpfung über `Invoices.Craftsman_Order_ID → Craftsman_Orders.Order_ID`
- Rechnungen können zu Aufträgen gehören

#### Budget ↔ Organisationen
- Verknüpfung über `Budget.BBO_ID → BBO_Reference.BBO_ID`
- Budget wird pro Organisation und Kategorie geführt

### Systemübergreifende Verknüpfungen

#### External_ID Mapping
Alle Entitäten haben:
- `Source_System` - Welches System die Daten liefert
- `External_ID` - Original-ID im Quellsystem

Dies ermöglicht:
- Verknüpfung von Daten aus verschiedenen Systemen
- Identifikation derselben Person/Entität in mehreren Systemen
- Duplikatserkennung

#### Beispiel: Person in mehreren Systemen
- SAP liefert Person mit External_ID = "SAP123"
- Okaevo liefert Person mit External_ID = "OKA456"
- Beide können über Employee_Number oder andere Identifikatoren verknüpft werden

## kCRM Eichstätt Integration

### kCRM ↔ Personen
- Matrikeldaten (Registerdaten) werden Personen zugeordnet
- Verknüpfung über kCRM-spezifische IDs

### kCRM ↔ Organisationen
- Kundenbeziehungen zu Organisationen
- Verknüpfung über BBO_ID oder kCRM-spezifische Organisationen

## Meldewesen (5 verschiedene Systeme)

### Meldedaten ↔ Personen
- Personen können in verschiedenen Meldewesen-Systemen erfasst sein
- Verknüpfung über:
  - Name + Geburtsdatum
  - Melde-ID (wenn verfügbar)
  - Adressdaten

### Meldedaten ↔ Adressen
- Aktuelle und historische Meldeadressen
- Wohnsitzverfolgung

## Best Practices für Datenverknüpfungen

1. **Primärschlüssel verwenden**
   - Immer über ID-Felder verknüpfen, nicht über Namensfelder

2. **External_ID Mapping**
   - Immer Source_System + External_ID kombinieren für eindeutige Identifikation

3. **Soft Matching**
   - Bei fehlenden IDs: Matching über Name + Geburtsdatum + weitere Attribute

4. **Referentielle Integrität**
   - Foreign Keys in der Datenbank sicherstellen Referenzen

5. **Audit-Trail**
   - Änderungen an Verknüpfungen protokollieren
   - Created_Date und Modified_Date nutzen

## Technische Umsetzung

### Datenbank-Constraints
```sql
-- Beispiel Foreign Key Constraints
ALTER TABLE Persons ADD CONSTRAINT FK_Persons_BBO 
    FOREIGN KEY (BBO_ID) REFERENCES BBO_Reference(BBO_ID);

ALTER TABLE Contact_Data ADD CONSTRAINT FK_Contact_Data_Entity
    FOREIGN KEY (Entity_Type, Entity_ID) -- Je nach Entity_Type unterschiedliche Tabellen
```

### Matching-Algorithmen
- Exakte Matches über External_ID
- Fuzzy Matching für Namensvarianten
- Temporal Matching für historische Daten

## Offene Fragen / TODO

- [ ] Welche spezifischen Identifikatoren verwenden kCRM, Okaevo, ewo?
- [ ] Wie werden Personen über Systeme hinweg eindeutig identifiziert?
- [ ] Welche Matrikeldaten aus kCRM sind verfügbar?
- [ ] Wie werden die 5 Meldewesen-Systeme unterschieden?
- [ ] Priorisierung der Verknüpfungslogik?
