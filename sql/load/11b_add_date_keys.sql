SET QUOTED_IDENTIFIER ON;
SET ANSI_NULLS ON;
GO
USE CascadiaMES;
GO

-- ============================================================
-- Add date_key as a computed persisted column to each fact
-- table after bulk load. This is the standard pattern: load
-- raw data first, then add derived/surrogate key columns.
-- Requires QUOTED_IDENTIFIER ON (enforced above).
-- ============================================================

IF COL_LENGTH('dbo.fact_production_event','date_key') IS NULL
    ALTER TABLE dbo.fact_production_event
        ADD date_key AS CAST(YEAR(event_date)*10000
                           + MONTH(event_date)*100
                           + DAY(event_date) AS INT) PERSISTED;
PRINT 'fact_production_event.date_key: done';

IF COL_LENGTH('dbo.fact_downtime_event','date_key') IS NULL
    ALTER TABLE dbo.fact_downtime_event
        ADD date_key AS CAST(YEAR(event_date)*10000
                           + MONTH(event_date)*100
                           + DAY(event_date) AS INT) PERSISTED;
PRINT 'fact_downtime_event.date_key: done';

IF COL_LENGTH('dbo.fact_order_fulfillment','date_key') IS NULL
    ALTER TABLE dbo.fact_order_fulfillment
        ADD date_key AS CAST(YEAR(order_date)*10000
                           + MONTH(order_date)*100
                           + DAY(order_date) AS INT) PERSISTED;
PRINT 'fact_order_fulfillment.date_key: done';

IF COL_LENGTH('dbo.fact_quality_qn','date_key') IS NULL
    ALTER TABLE dbo.fact_quality_qn
        ADD date_key AS CAST(YEAR(event_date)*10000
                           + MONTH(event_date)*100
                           + DAY(event_date) AS INT) PERSISTED;
PRINT 'fact_quality_qn.date_key: done';

-- Non-clustered indexes on date_key for star-schema join performance
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.fact_production_event') AND name='IX_fpe_date_key')
    CREATE NONCLUSTERED INDEX IX_fpe_date_key ON dbo.fact_production_event (date_key);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.fact_downtime_event') AND name='IX_fde_date_key')
    CREATE NONCLUSTERED INDEX IX_fde_date_key ON dbo.fact_downtime_event (date_key);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.fact_order_fulfillment') AND name='IX_fof_date_key')
    CREATE NONCLUSTERED INDEX IX_fof_date_key ON dbo.fact_order_fulfillment (date_key);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.fact_quality_qn') AND name='IX_fqn_date_key')
    CREATE NONCLUSTERED INDEX IX_fqn_date_key ON dbo.fact_quality_qn (date_key);

PRINT 'date_key columns and indexes added to all fact tables.';
GO
