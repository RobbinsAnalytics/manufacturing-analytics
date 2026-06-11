USE master;
GO

IF DB_ID('CascadiaMES') IS NULL
    CREATE DATABASE CascadiaMES;
GO

ALTER DATABASE CascadiaMES SET RECOVERY SIMPLE;
GO

PRINT 'CascadiaMES database ready.';
GO
