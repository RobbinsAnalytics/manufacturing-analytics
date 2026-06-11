USE CascadiaMES;
GO

-- ============================================================
-- BULK INSERT — fact tables (monthly partitioned files)
-- Data range: 2024-01 through 2026-05  (29 months)
--
-- Tables must not have computed columns at load time;
-- date_key is added post-load by 11b_add_date_keys.sql.
-- ============================================================

DECLARE @yr  INT = 2024;
DECLARE @mo  INT = 1;
DECLARE @tag VARCHAR(7);
DECLARE @sql NVARCHAR(1000);

-- ---- fact_production_event ----
SET @yr = 2024; SET @mo = 1;
WHILE (@yr < 2026 OR (@yr = 2026 AND @mo <= 5))
BEGIN
    SET @tag = CONCAT(RIGHT('0000'+CAST(@yr AS VARCHAR),4),'_',RIGHT('00'+CAST(@mo AS VARCHAR),2));
    SET @sql = N'BULK INSERT dbo.fact_production_event
FROM ''C:\PortfolioData\mes\facts\fact_production_event_' + @tag + N'.csv''
WITH (FORMAT=''CSV'', FIRSTROW=2, TABLOCK);';
    RAISERROR('  pe %s', 0, 1, @tag) WITH NOWAIT;
    EXEC sp_executesql @sql;
    SET @mo += 1;
    IF @mo > 12 BEGIN SET @mo = 1; SET @yr += 1; END;
END;
PRINT 'fact_production_event fully loaded';

-- ---- fact_downtime_event ----
SET @yr = 2024; SET @mo = 1;
WHILE (@yr < 2026 OR (@yr = 2026 AND @mo <= 5))
BEGIN
    SET @tag = CONCAT(RIGHT('0000'+CAST(@yr AS VARCHAR),4),'_',RIGHT('00'+CAST(@mo AS VARCHAR),2));
    SET @sql = N'BULK INSERT dbo.fact_downtime_event
FROM ''C:\PortfolioData\mes\facts\fact_downtime_event_' + @tag + N'.csv''
WITH (FORMAT=''CSV'', FIRSTROW=2, TABLOCK);';
    RAISERROR('  dt %s', 0, 1, @tag) WITH NOWAIT;
    EXEC sp_executesql @sql;
    SET @mo += 1;
    IF @mo > 12 BEGIN SET @mo = 1; SET @yr += 1; END;
END;
PRINT 'fact_downtime_event fully loaded';

-- ---- fact_quality_qn ----
SET @yr = 2024; SET @mo = 1;
WHILE (@yr < 2026 OR (@yr = 2026 AND @mo <= 5))
BEGIN
    SET @tag = CONCAT(RIGHT('0000'+CAST(@yr AS VARCHAR),4),'_',RIGHT('00'+CAST(@mo AS VARCHAR),2));
    SET @sql = N'BULK INSERT dbo.fact_quality_qn
FROM ''C:\PortfolioData\mes\facts\fact_quality_qn_' + @tag + N'.csv''
WITH (FORMAT=''CSV'', FIRSTROW=2, TABLOCK);';
    RAISERROR('  qn %s', 0, 1, @tag) WITH NOWAIT;
    EXEC sp_executesql @sql;
    SET @mo += 1;
    IF @mo > 12 BEGIN SET @mo = 1; SET @yr += 1; END;
END;
PRINT 'fact_quality_qn fully loaded';

-- ---- fact_order_fulfillment ----
SET @yr = 2024; SET @mo = 1;
WHILE (@yr < 2026 OR (@yr = 2026 AND @mo <= 5))
BEGIN
    SET @tag = CONCAT(RIGHT('0000'+CAST(@yr AS VARCHAR),4),'_',RIGHT('00'+CAST(@mo AS VARCHAR),2));
    SET @sql = N'BULK INSERT dbo.fact_order_fulfillment
FROM ''C:\PortfolioData\mes\facts\fact_order_fulfillment_' + @tag + N'.csv''
WITH (FORMAT=''CSV'', FIRSTROW=2, TABLOCK);';
    RAISERROR('  of %s', 0, 1, @tag) WITH NOWAIT;
    EXEC sp_executesql @sql;
    SET @mo += 1;
    IF @mo > 12 BEGIN SET @mo = 1; SET @yr += 1; END;
END;
PRINT 'fact_order_fulfillment fully loaded';

GO
