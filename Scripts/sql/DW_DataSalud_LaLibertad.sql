IF DB_ID('DW_DataSalud_LaLibertad') IS NULL
    CREATE DATABASE DW_DataSalud_LaLibertad;
GO
USE DW_DataSalud_LaLibertad;
GO

CREATE TABLE Dim_Tiempo (
    sk_tiempo INT IDENTITY(1,1) PRIMARY KEY,
    anio INT NOT NULL,
    semana_epidemiologica INT NOT NULL,
    CONSTRAINT UQ_Dim_Tiempo UNIQUE (anio, semana_epidemiologica)
);

CREATE TABLE Dim_Ubicacion (
    sk_ubicacion INT IDENTITY(1,1) PRIMARY KEY,
    ubigeo CHAR(6) NOT NULL,
    departamento VARCHAR(100) NOT NULL,
    provincia VARCHAR(100) NOT NULL,
    distrito VARCHAR(100) NOT NULL,
    localidad VARCHAR(150) NOT NULL,
    diresa_subreg VARCHAR(100) NOT NULL,
    CONSTRAINT UQ_Dim_Ubicacion UNIQUE (ubigeo, distrito, localidad, diresa_subreg)
);

CREATE TABLE Dim_Enfermedad (
    sk_enfermedad INT IDENTITY(1,1) PRIMARY KEY,
    codigo_cie10 VARCHAR(20) NOT NULL,
    enfermedad VARCHAR(150) NOT NULL,
    grupo_epidemiologico VARCHAR(30) NOT NULL, -- 'DENGUE' | 'IRA'
    tipo_diagnostico VARCHAR(30) NOT NULL,
    CONSTRAINT UQ_Dim_Enfermedad UNIQUE (codigo_cie10, enfermedad, grupo_epidemiologico, tipo_diagnostico)
);

CREATE TABLE Dim_Paciente_Perfil (
    sk_perfil INT IDENTITY(1,1) PRIMARY KEY,
    sexo VARCHAR(20) NOT NULL,
    edad_anios DECIMAL(6,2) NULL,
    grupo_etario VARCHAR(35) NOT NULL,
    nivel_riesgo VARCHAR(25) NOT NULL,
    CONSTRAINT UQ_Dim_Perfil UNIQUE (sexo, edad_anios, grupo_etario, nivel_riesgo)
);

CREATE TABLE Fact_Vigilancia_Epidemiologica (
    sk_hecho BIGINT IDENTITY(1,1) PRIMARY KEY,
    sk_tiempo INT NOT NULL REFERENCES Dim_Tiempo(sk_tiempo),
    sk_ubicacion INT NOT NULL REFERENCES Dim_Ubicacion(sk_ubicacion),
    sk_enfermedad INT NOT NULL REFERENCES Dim_Enfermedad(sk_enfermedad),
    sk_perfil INT NOT NULL REFERENCES Dim_Paciente_Perfil(sk_perfil),
    casos_reportados INT NOT NULL DEFAULT 1,
    hospitalizados INT NOT NULL DEFAULT 0,
    defunciones INT NOT NULL DEFAULT 0
);

CREATE TABLE Etl_Execution_Log (
    id_log INT IDENTITY(1,1) PRIMARY KEY,
    fuente VARCHAR(80) NOT NULL,
    paso_etl VARCHAR(50) NOT NULL,
    registros INT NOT NULL,
    estado VARCHAR(20) NOT NULL,
    detalle VARCHAR(500) NULL,
    fecha_ejecucion DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);


USE DW_DataSalud_LaLibertad;
GO

IF OBJECT_ID('Fact_Vigilancia_Epidemiologica', 'U') IS NOT NULL
    DROP TABLE Fact_Vigilancia_Epidemiologica;
GO

IF OBJECT_ID('Dim_Enfermedad', 'U') IS NOT NULL
    DROP TABLE Dim_Enfermedad;
GO

CREATE TABLE Dim_Enfermedad (
    sk_enfermedad INT IDENTITY(1,1) PRIMARY KEY,
    codigo_cie10 VARCHAR(20) NOT NULL,
    enfermedad VARCHAR(150) NOT NULL,
    grupo_epidemiologico VARCHAR(30) NOT NULL,
    tipo_diagnostico VARCHAR(30) NOT NULL,
    CONSTRAINT UQ_Dim_Enfermedad UNIQUE (codigo_cie10, enfermedad, grupo_epidemiologico, tipo_diagnostico)
);
GO

CREATE TABLE Fact_Vigilancia_Epidemiologica (
    sk_hecho BIGINT IDENTITY(1,1) PRIMARY KEY,
    sk_tiempo INT NOT NULL REFERENCES Dim_Tiempo(sk_tiempo),
    sk_ubicacion INT NOT NULL REFERENCES Dim_Ubicacion(sk_ubicacion),
    sk_enfermedad INT NOT NULL REFERENCES Dim_Enfermedad(sk_enfermedad),
    sk_perfil INT NOT NULL REFERENCES Dim_Paciente_Perfil(sk_perfil),
    casos_reportados INT NOT NULL DEFAULT 1,
    hospitalizados INT NOT NULL DEFAULT 0,
    defunciones INT NOT NULL DEFAULT 0
);
GO


SELECT DB_NAME() AS base_actual;

SELECT COLUMN_NAME, DATA_TYPE
FROM DW_DataSalud_LaLibertad.INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'Dim_Enfermedad';


SELECT*FROM Dim_Tiempo
SELECT*FROM Fact_Vigilancia_Epidemiologica

USE DW_DataSalud_LaLibertad;

SELECT 'Dim_Tiempo' AS tabla, COUNT(*) AS filas FROM Dim_Tiempo
UNION ALL SELECT 'Dim_Ubicacion', COUNT(*) FROM Dim_Ubicacion
UNION ALL SELECT 'Dim_Enfermedad', COUNT(*) FROM Dim_Enfermedad
UNION ALL SELECT 'Dim_Paciente_Perfil', COUNT(*) FROM Dim_Paciente_Perfil
UNION ALL SELECT 'Fact_Vigilancia_Epidemiologica', COUNT(*) FROM Fact_Vigilancia_Epidemiologica;

SELECT TOP 10 * FROM Etl_Execution_Log ORDER BY id_log DESC;