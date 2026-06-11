USE CascadiaMES;
GO

-- ============================================================
-- BULK INSERT — dimension tables
-- Source: C:\PortfolioData\mes\dims\
-- FIRSTROW=2 skips the CSV header row
-- FORMAT='CSV' handles the RFC-4180 dialect
-- ============================================================

BULK INSERT dbo.dim_line
FROM 'C:\PortfolioData\mes\dims\dim_line.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_line loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

BULK INSERT dbo.dim_station
FROM 'C:\PortfolioData\mes\dims\dim_station.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_station loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

BULK INSERT dbo.dim_product
FROM 'C:\PortfolioData\mes\dims\dim_product.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_product loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

BULK INSERT dbo.dim_defect_code
FROM 'C:\PortfolioData\mes\dims\dim_defect_code.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_defect_code loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

BULK INSERT dbo.dim_downtime_reason
FROM 'C:\PortfolioData\mes\dims\dim_downtime_reason.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_downtime_reason loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

BULK INSERT dbo.dim_customer
FROM 'C:\PortfolioData\mes\dims\dim_customer.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_customer loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

BULK INSERT dbo.dim_shift
FROM 'C:\PortfolioData\mes\dims\dim_shift.csv'
WITH (FORMAT='CSV', FIRSTROW=2, TABLOCK);
PRINT 'dim_shift loaded: ' + CAST(@@ROWCOUNT AS VARCHAR) + ' rows';

GO
