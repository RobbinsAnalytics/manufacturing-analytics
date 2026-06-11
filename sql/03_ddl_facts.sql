USE CascadiaMES;
GO
SET QUOTED_IDENTIFIER ON;
GO
SET ANSI_NULLS ON;
GO

-- ============================================================
-- FACT TABLES  (star-schema-ready; date_key is a computed
-- persisted column derived from the date in the CSV so no
-- ETL lookup step is needed and BULK INSERT skips it)
-- ============================================================

IF OBJECT_ID('dbo.fact_production_event','U')  IS NOT NULL DROP TABLE dbo.fact_production_event;
IF OBJECT_ID('dbo.fact_downtime_event','U')    IS NOT NULL DROP TABLE dbo.fact_downtime_event;
IF OBJECT_ID('dbo.fact_order_fulfillment','U') IS NOT NULL DROP TABLE dbo.fact_order_fulfillment;
IF OBJECT_ID('dbo.fact_quality_qn','U')        IS NOT NULL DROP TABLE dbo.fact_quality_qn;
GO

-- CSV: event_id,serial_number,line_id,station_id,product_code,shift_id,
--       event_start,event_end,cycle_time_s,pass_flag,is_rework,event_date
-- event_id is per-month sequential (resets each file); no PK — heap is
-- correct for this large analytic fact table.
-- date_key added post-load by 11b_add_date_keys.sql.
CREATE TABLE dbo.fact_production_event (
    event_id      INT           NOT NULL,
    serial_number VARCHAR(35)   NOT NULL,
    line_id       INT           NOT NULL,
    station_id    INT           NOT NULL,
    product_code  VARCHAR(10)   NOT NULL,
    shift_id      INT           NOT NULL,
    event_start   DATETIME2(3)  NOT NULL,
    event_end     DATETIME2(3)  NOT NULL,
    cycle_time_s  DECIMAL(8,1)  NOT NULL,
    pass_flag     BIT           NOT NULL,
    is_rework     BIT           NOT NULL,
    event_date    DATE          NOT NULL
);

-- CSV: downtime_id,line_id,station_id,reason_code,shift_id,
--       downtime_start,downtime_end,duration_min,event_date
CREATE TABLE dbo.fact_downtime_event (
    downtime_id    INT          NOT NULL,
    line_id        INT          NOT NULL,
    station_id     INT          NOT NULL,
    reason_code    VARCHAR(15)  NOT NULL,
    shift_id       INT          NOT NULL,
    downtime_start DATETIME2(3) NOT NULL,
    downtime_end   DATETIME2(3) NOT NULL,
    duration_min   DECIMAL(8,1) NOT NULL,
    event_date     DATE         NOT NULL,
    CONSTRAINT PK_fact_downtime_event PRIMARY KEY (downtime_id)
);

-- CSV: order_id,customer_id,product_code,order_date,order_qty,
--       promised_date,actual_ship_date,shipped_qty,otif_flag
CREATE TABLE dbo.fact_order_fulfillment (
    order_id         INT         NOT NULL,
    customer_id      INT         NOT NULL,
    product_code     VARCHAR(10) NOT NULL,
    order_date       DATE        NOT NULL,
    order_qty        INT         NOT NULL,
    promised_date    DATE        NOT NULL,
    actual_ship_date DATE        NOT NULL,
    shipped_qty      INT         NOT NULL,
    otif_flag        BIT         NOT NULL,
    CONSTRAINT PK_fact_order_fulfillment PRIMARY KEY (order_id)
);

-- CSV: qn_id,serial_number,line_id,station_id,defect_code,
--       qn_open_ts,qn_close_ts,disposition,event_date
CREATE TABLE dbo.fact_quality_qn (
    qn_id         INT          NOT NULL,
    serial_number VARCHAR(35)  NOT NULL,
    line_id       INT          NOT NULL,
    station_id    INT          NOT NULL,
    defect_code   VARCHAR(15)  NOT NULL,
    qn_open_ts    DATETIME2(3) NOT NULL,
    qn_close_ts   DATETIME2(3) NOT NULL,
    disposition   VARCHAR(10)  NOT NULL,
    event_date    DATE         NOT NULL,
    CONSTRAINT PK_fact_quality_qn PRIMARY KEY (qn_id)
);

PRINT 'Fact tables created.';
GO
