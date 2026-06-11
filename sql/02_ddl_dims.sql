USE CascadiaMES;
GO

-- ============================================================
-- DIMENSION TABLES  (drop + recreate for idempotent runs)
-- ============================================================

IF OBJECT_ID('dbo.dim_line','U')            IS NOT NULL DROP TABLE dbo.dim_line;
IF OBJECT_ID('dbo.dim_station','U')         IS NOT NULL DROP TABLE dbo.dim_station;
IF OBJECT_ID('dbo.dim_product','U')         IS NOT NULL DROP TABLE dbo.dim_product;
IF OBJECT_ID('dbo.dim_defect_code','U')     IS NOT NULL DROP TABLE dbo.dim_defect_code;
IF OBJECT_ID('dbo.dim_downtime_reason','U') IS NOT NULL DROP TABLE dbo.dim_downtime_reason;
IF OBJECT_ID('dbo.dim_customer','U')        IS NOT NULL DROP TABLE dbo.dim_customer;
IF OBJECT_ID('dbo.dim_shift','U')           IS NOT NULL DROP TABLE dbo.dim_shift;
IF OBJECT_ID('dbo.dim_date','U')            IS NOT NULL DROP TABLE dbo.dim_date;
GO

-- CSV: line_id,line_code,line_name,product_code,shifts_per_day
CREATE TABLE dbo.dim_line (
    line_id        INT            NOT NULL,
    line_code      VARCHAR(5)     NOT NULL,
    line_name      NVARCHAR(100)  NOT NULL,
    product_code   VARCHAR(10)    NOT NULL,
    shifts_per_day TINYINT        NOT NULL,
    CONSTRAINT PK_dim_line PRIMARY KEY (line_id)
);

-- CSV: station_id,station_code,station_name,line_id,station_seq,ideal_cycle_time_s
CREATE TABLE dbo.dim_station (
    station_id         INT           NOT NULL,
    station_code       VARCHAR(10)   NOT NULL,
    station_name       NVARCHAR(100) NOT NULL,
    line_id            INT           NOT NULL,
    station_seq        TINYINT       NOT NULL,
    ideal_cycle_time_s DECIMAL(8,2)  NOT NULL,
    CONSTRAINT PK_dim_station PRIMARY KEY (station_id)
);

-- CSV: product_code,product_name,product_family,std_cost_usd
CREATE TABLE dbo.dim_product (
    product_code   VARCHAR(10)   NOT NULL,
    product_name   NVARCHAR(100) NOT NULL,
    product_family NVARCHAR(60)  NOT NULL,
    std_cost_usd   DECIMAL(10,2) NOT NULL,
    CONSTRAINT PK_dim_product PRIMARY KEY (product_code)
);

-- CSV: defect_code,defect_description,primary_station_seq
CREATE TABLE dbo.dim_defect_code (
    defect_code         VARCHAR(15)   NOT NULL,
    defect_description  NVARCHAR(100) NOT NULL,
    primary_station_seq TINYINT       NOT NULL,
    CONSTRAINT PK_dim_defect_code PRIMARY KEY (defect_code)
);

-- CSV: reason_code,reason_description,category
CREATE TABLE dbo.dim_downtime_reason (
    reason_code        VARCHAR(15)   NOT NULL,
    reason_description NVARCHAR(100) NOT NULL,
    category           VARCHAR(20)   NOT NULL,
    CONSTRAINT PK_dim_downtime_reason PRIMARY KEY (reason_code)
);

-- CSV: customer_id,customer_name,customer_type,region
CREATE TABLE dbo.dim_customer (
    customer_id   INT           NOT NULL,
    customer_name NVARCHAR(100) NOT NULL,
    customer_type VARCHAR(20)   NOT NULL,
    region        VARCHAR(20)   NOT NULL,
    CONSTRAINT PK_dim_customer PRIMARY KEY (customer_id)
);

-- CSV: shift_id,shift_name,start_hour,end_hour
CREATE TABLE dbo.dim_shift (
    shift_id   INT        NOT NULL,
    shift_name VARCHAR(30) NOT NULL,
    start_hour TINYINT    NOT NULL,
    end_hour   TINYINT    NOT NULL,
    CONSTRAINT PK_dim_shift PRIMARY KEY (shift_id)
);

-- ============================================================
-- DIM_DATE  (generated inline, covers 2024-01-01 to 2026-12-31)
-- ============================================================
CREATE TABLE dbo.dim_date (
    date_key        INT         NOT NULL,
    full_date       DATE        NOT NULL,
    year            SMALLINT    NOT NULL,
    quarter         TINYINT     NOT NULL,
    month           TINYINT     NOT NULL,
    month_name      VARCHAR(10) NOT NULL,
    week_of_year    TINYINT     NOT NULL,
    day_of_week     TINYINT     NOT NULL,   -- 1=Sunday (@@DATEFIRST=7 default)
    day_name        VARCHAR(10) NOT NULL,
    is_weekend      BIT         NOT NULL,
    is_business_day BIT         NOT NULL,
    CONSTRAINT PK_dim_date PRIMARY KEY (date_key)
);

DECLARE @d DATE = '2024-01-01';
WHILE @d <= '2026-12-31'
BEGIN
    INSERT INTO dbo.dim_date (date_key, full_date, year, quarter, month, month_name,
                               week_of_year, day_of_week, day_name, is_weekend, is_business_day)
    VALUES (
        CAST(CONVERT(VARCHAR(8), @d, 112) AS INT),
        @d,
        CAST(YEAR(@d)              AS SMALLINT),
        CAST(DATEPART(QUARTER,@d)  AS TINYINT),
        CAST(MONTH(@d)             AS TINYINT),
        DATENAME(MONTH, @d),
        CAST(DATEPART(WEEK, @d)    AS TINYINT),
        CAST(DATEPART(WEEKDAY, @d) AS TINYINT),
        DATENAME(WEEKDAY, @d),
        CASE WHEN DATEPART(WEEKDAY,@d) IN (1,7) THEN 1 ELSE 0 END,
        CASE WHEN DATEPART(WEEKDAY,@d) IN (1,7) THEN 0 ELSE 1 END
    );
    SET @d = DATEADD(DAY, 1, @d);
END;

DECLARE @cnt INT = (SELECT COUNT(*) FROM dbo.dim_date);
PRINT 'Dimension tables created. dim_date populated (' + CAST(@cnt AS VARCHAR) + ' rows).';
GO
