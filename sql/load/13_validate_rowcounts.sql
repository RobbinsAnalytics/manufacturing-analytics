USE CascadiaMES;
GO

-- ============================================================
-- ROW-COUNT VALIDATION
-- Expected approximate totals (seed=42, full scale, 2024-01–2026-05):
--   fact_production_event  ~5.8M
--   fact_downtime_event    ~91K
--   fact_quality_qn        ~290K
--   fact_order_fulfillment ~28K
--   cmapss.engine_cycles   ~61K  (all four datasets, train+test)
--   cmapss.engine_rul      ~218  (total test units across FD001-004)
-- ============================================================

SELECT
    tbl,
    row_count,
    CASE
        WHEN tbl = 'dim_line'             AND row_count = 3    THEN 'OK'
        WHEN tbl = 'dim_station'          AND row_count = 18   THEN 'OK'
        WHEN tbl = 'dim_product'          AND row_count = 3    THEN 'OK'
        WHEN tbl = 'dim_defect_code'      AND row_count = 8    THEN 'OK'
        WHEN tbl = 'dim_downtime_reason'  AND row_count = 9    THEN 'OK'
        WHEN tbl = 'dim_customer'         AND row_count = 8    THEN 'OK'
        WHEN tbl = 'dim_shift'            AND row_count = 3    THEN 'OK'
        WHEN tbl = 'dim_date'             AND row_count = 1096 THEN 'OK'
        WHEN tbl = 'fact_production_event'  AND row_count > 5000000  THEN 'OK'
        WHEN tbl = 'fact_downtime_event'    AND row_count > 5000     THEN 'OK'
        WHEN tbl = 'fact_quality_qn'        AND row_count > 30000    THEN 'OK'
        WHEN tbl = 'fact_order_fulfillment' AND row_count > 2000     THEN 'OK'
        WHEN tbl = 'cmapss.engine_cycles'   AND row_count > 250000   THEN 'OK'
        WHEN tbl = 'cmapss.engine_rul'      AND row_count > 600      THEN 'OK'
        ELSE '*** CHECK ***'
    END AS status
FROM (
    SELECT 'dim_line'               AS tbl, COUNT_BIG(*) AS row_count FROM dbo.dim_line
    UNION ALL SELECT 'dim_station',             COUNT_BIG(*) FROM dbo.dim_station
    UNION ALL SELECT 'dim_product',             COUNT_BIG(*) FROM dbo.dim_product
    UNION ALL SELECT 'dim_defect_code',         COUNT_BIG(*) FROM dbo.dim_defect_code
    UNION ALL SELECT 'dim_downtime_reason',     COUNT_BIG(*) FROM dbo.dim_downtime_reason
    UNION ALL SELECT 'dim_customer',            COUNT_BIG(*) FROM dbo.dim_customer
    UNION ALL SELECT 'dim_shift',               COUNT_BIG(*) FROM dbo.dim_shift
    UNION ALL SELECT 'dim_date',                COUNT_BIG(*) FROM dbo.dim_date
    UNION ALL SELECT 'fact_production_event',   COUNT_BIG(*) FROM dbo.fact_production_event
    UNION ALL SELECT 'fact_downtime_event',     COUNT_BIG(*) FROM dbo.fact_downtime_event
    UNION ALL SELECT 'fact_quality_qn',         COUNT_BIG(*) FROM dbo.fact_quality_qn
    UNION ALL SELECT 'fact_order_fulfillment',  COUNT_BIG(*) FROM dbo.fact_order_fulfillment
    UNION ALL SELECT 'cmapss.engine_cycles',    COUNT_BIG(*) FROM cmapss.engine_cycles
    UNION ALL SELECT 'cmapss.engine_rul',       COUNT_BIG(*) FROM cmapss.engine_rul
) x
ORDER BY tbl;
GO
