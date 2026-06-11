USE CascadiaMES;
GO

-- ============================================================
-- C-MAPSS SCHEMA  (NASA Turbofan Engine Degradation Simulation)
-- Loaded by sql/load/12_load_cmapss.py (space-delimited, no header)
-- 26 cols per row: unit, cycle, 3 op_settings, 21 sensors
-- ============================================================

IF SCHEMA_ID('cmapss') IS NULL
    EXEC('CREATE SCHEMA cmapss');
GO

IF OBJECT_ID('cmapss.engine_cycles','U') IS NOT NULL DROP TABLE cmapss.engine_cycles;
CREATE TABLE cmapss.engine_cycles (
    row_id       BIGINT IDENTITY(1,1) NOT NULL,
    dataset_id   CHAR(5)   NOT NULL,   -- FD001 / FD002 / FD003 / FD004
    split        VARCHAR(5) NOT NULL,  -- train  / test
    unit_id      INT        NOT NULL,
    cycle        INT        NOT NULL,
    op_setting_1 FLOAT      NOT NULL,
    op_setting_2 FLOAT      NOT NULL,
    op_setting_3 FLOAT      NOT NULL,
    sensor_1     FLOAT      NOT NULL,
    sensor_2     FLOAT      NOT NULL,
    sensor_3     FLOAT      NOT NULL,
    sensor_4     FLOAT      NOT NULL,
    sensor_5     FLOAT      NOT NULL,
    sensor_6     FLOAT      NOT NULL,
    sensor_7     FLOAT      NOT NULL,
    sensor_8     FLOAT      NOT NULL,
    sensor_9     FLOAT      NOT NULL,
    sensor_10    FLOAT      NOT NULL,
    sensor_11    FLOAT      NOT NULL,
    sensor_12    FLOAT      NOT NULL,
    sensor_13    FLOAT      NOT NULL,
    sensor_14    FLOAT      NOT NULL,
    sensor_15    FLOAT      NOT NULL,
    sensor_16    FLOAT      NOT NULL,
    sensor_17    FLOAT      NOT NULL,
    sensor_18    FLOAT      NOT NULL,
    sensor_19    FLOAT      NOT NULL,
    sensor_20    FLOAT      NOT NULL,
    sensor_21    FLOAT      NOT NULL,
    CONSTRAINT PK_cmapss_engine_cycles PRIMARY KEY (row_id)
);

CREATE INDEX IX_cmapss_ec_dataset_unit ON cmapss.engine_cycles (dataset_id, split, unit_id, cycle);

IF OBJECT_ID('cmapss.engine_rul','U') IS NOT NULL DROP TABLE cmapss.engine_rul;
CREATE TABLE cmapss.engine_rul (
    dataset_id CHAR(5) NOT NULL,
    unit_id    INT     NOT NULL,
    rul_cycles INT     NOT NULL,
    CONSTRAINT PK_cmapss_engine_rul PRIMARY KEY (dataset_id, unit_id)
);

PRINT 'cmapss schema and tables created.';
GO
