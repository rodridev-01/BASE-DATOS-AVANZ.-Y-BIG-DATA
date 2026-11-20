USE DataSalud_DIRESA;
GO

-- ============================================================================
-- 1. TABLA DE LOG DE AUDITORÍA
-- ============================================================================
IF OBJECT_ID('tb_log_auditoria', 'U') IS NOT NULL
    DROP TABLE tb_log_auditoria;
GO

CREATE TABLE tb_log_auditoria (
    id_log INT IDENTITY(1,1) PRIMARY KEY,
    tabla_afectada VARCHAR(100) NOT NULL,
    operacion VARCHAR(30) NOT NULL,
    usuario VARCHAR(100) NOT NULL,
    fecha_hora DATETIME DEFAULT GETDATE(),
    detalle_error VARCHAR(MAX) NULL
);
GO

-- ============================================================================
-- 2. PROCEDIMIENTOS ALMACENADOS CON TRY/CATCH, TRANSACCIONES Y SAVEPOINT
-- ============================================================================

-- SP 1: Limpieza y estandarización masiva en staging con punto de guardado
CREATE OR ALTER PROCEDURE sp_ProcesarLimpiezaDengue
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Estandarización de textos geográficos
        UPDATE stg_vigilancia_dengue
        SET departamento = UPPER(LTRIM(RTRIM(departamento))),
            provincia    = UPPER(LTRIM(RTRIM(provincia))),
            distrito     = UPPER(LTRIM(RTRIM(distrito)))
        WHERE departamento IS NOT NULL;

        -- Punto de guardado antes de depurar registros inválidos
        SAVE TRANSACTION PuntoPrevioDepuracion;

        DELETE FROM stg_vigilancia_dengue
        WHERE semana NOT BETWEEN 1 AND 53;

        INSERT INTO tb_log_auditoria (tabla_afectada, operacion, usuario, detalle_error)
        VALUES ('stg_vigilancia_dengue', 'CLEAN_INGEST', SYSTEM_USER, 'Limpieza y estandarización ejecutadas correctamente');

        COMMIT TRANSACTION;
        PRINT 'Limpieza de Dengue completada con éxito.';
    END TRY
    BEGIN CATCH
        -- Si hay transacción activa, revertir al savepoint o deshacer toda la transacción
        IF XACT_STATE() = -1
            ROLLBACK TRANSACTION;
        ELSE IF XACT_STATE() = 1
        BEGIN
            ROLLBACK TRANSACTION PuntoPrevioDepuracion;
            COMMIT TRANSACTION;
        END

        INSERT INTO tb_log_auditoria (tabla_afectada, operacion, usuario, detalle_error)
        VALUES ('stg_vigilancia_dengue', 'ERROR_CLEAN', SYSTEM_USER, ERROR_MESSAGE());

        THROW;
    END CATCH
END;
GO

-- SP 2: Registro controlado de atención/notificación sanitaria con validación de negocio
CREATE OR ALTER PROCEDURE sp_RegistrarAtencionSanitaria
    @departamento VARCHAR(100),
    @provincia VARCHAR(100),
    @distrito VARCHAR(100),
    @enfermedad VARCHAR(100),
    @ano INT,
    @semana INT,
    @ubigeo VARCHAR(10)
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Validaciones de integridad de dominio
        IF @semana < 1 OR @semana > 53
            THROW 50001, 'La semana epidemiológica debe estar entre 1 y 53.', 1;

        IF @ano < 2000 OR @ano > YEAR(GETDATE())
            THROW 50002, 'El año epidemiológico está fuera del rango permitido (2000 - actual).', 1;

        INSERT INTO stg_vigilancia_dengue (departamento, provincia, distrito, enfermedad, ano, semana, ubigeo)
        VALUES (UPPER(LTRIM(RTRIM(@departamento))), UPPER(LTRIM(RTRIM(@provincia))),
                UPPER(LTRIM(RTRIM(@distrito))), UPPER(LTRIM(RTRIM(@enfermedad))),
                @ano, @semana, LTRIM(RTRIM(@ubigeo)));

        INSERT INTO tb_log_auditoria (tabla_afectada, operacion, usuario, detalle_error)
        VALUES ('stg_vigilancia_dengue', 'INSERT_SP', SYSTEM_USER, CONCAT('Registro válido en semana ', @semana, ' - ', @distrito));

        COMMIT TRANSACTION;
        PRINT 'Atención registrada exitosamente.';
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;

        INSERT INTO tb_log_auditoria (tabla_afectada, operacion, usuario, detalle_error)
        VALUES ('stg_vigilancia_dengue', 'ERROR_INSERT_SP', SYSTEM_USER, ERROR_MESSAGE());

        THROW;
    END CATCH
END;
GO

-- ============================================================================
-- 3. TRIGGERS DE AUDITORÍA E INTEGRIDAD
-- ============================================================================

-- Trigger 1 (DML Auditoría): Registra INSERT, UPDATE y DELETE con conteo de filas
CREATE OR ALTER TRIGGER trg_Auditoria_Dengue
ON stg_vigilancia_dengue
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @operacion VARCHAR(20);
    DECLARE @filas INT = 0;

    IF EXISTS (SELECT 1 FROM inserted) AND EXISTS (SELECT 1 FROM deleted)
    BEGIN
        SET @operacion = 'UPDATE';
        SELECT @filas = COUNT(*) FROM inserted;
    END
    ELSE IF EXISTS (SELECT 1 FROM inserted)
    BEGIN
        SET @operacion = 'INSERT';
        SELECT @filas = COUNT(*) FROM inserted;
    END
    ELSE
    BEGIN
        SET @operacion = 'DELETE';
        SELECT @filas = COUNT(*) FROM deleted;
    END

    INSERT INTO tb_log_auditoria (tabla_afectada, operacion, usuario, detalle_error)
    VALUES ('stg_vigilancia_dengue', @operacion, SYSTEM_USER, CONCAT('Operación DML auditada. Filas afectadas: ', @filas));
END;
GO

-- Trigger 2 (Integridad): Filtra UBIGEO inválido y registra el rechazo en el log
CREATE OR ALTER TRIGGER trg_ValidarUbigeo_Dengue
ON stg_vigilancia_dengue
INSTEAD OF INSERT
AS
BEGIN
    SET NOCOUNT ON;

    -- 1. Registrar en auditoría los registros rechazados por UBIGEO inválido (< 5 caracteres o nulo)
    INSERT INTO tb_log_auditoria (tabla_afectada, operacion, usuario, detalle_error)
    SELECT
        'stg_vigilancia_dengue',
        'REJECT_UBIGEO',
        SYSTEM_USER,
        CONCAT('Registro bloqueado por UBIGEO inválido: ', ISNULL(CAST(ubigeo AS VARCHAR(20)), 'NULL'))
    FROM inserted
    WHERE ubigeo IS NULL OR LEN(LTRIM(RTRIM(CAST(ubigeo AS VARCHAR(20))))) < 5;

    -- 2. Permitir la inserción únicamente de registros con UBIGEO válido
    INSERT INTO stg_vigilancia_dengue (departamento, provincia, distrito, localidad, enfermedad, ano, semana, diagnostic, tipo_dx, diresa, ubigeo, edad, tipo_edad, sexo)
    SELECT departamento, provincia, distrito, localidad, enfermedad, ano, semana, diagnostic, tipo_dx, diresa, ubigeo, edad, tipo_edad, sexo
    FROM inserted
    WHERE ubigeo IS NOT NULL AND LEN(LTRIM(RTRIM(CAST(ubigeo AS VARCHAR(20))))) >= 5;
END;
GO

-- ============================================================================
-- 4. FUNCIÓN REUTILIZABLE (ESCALAR)
-- ============================================================================
CREATE OR ALTER FUNCTION fn_CalcularRiesgoEpidemico (@casos INT)
RETURNS VARCHAR(20)
AS
BEGIN
    DECLARE @nivel VARCHAR(20);
    IF @casos IS NULL OR @casos <= 0
        SET @nivel = 'BAJO';
    ELSE IF @casos BETWEEN 1 AND 50
        SET @nivel = 'MEDIO';
    ELSE
        SET @nivel = 'ALTO / BROTE';

    RETURN @nivel;
END;
GO