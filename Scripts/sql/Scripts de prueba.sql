-- Prueba 1: Inserción válida mediante SP
EXEC sp_RegistrarAtencionSanitaria 'LA LIBERTAD', 'TRUJILLO', 'TRUJILLO', 'DENGUE SIN SIGNOS DE ALARMA', 2025, 12, '130101';

-- Prueba 2: Inserción inválida por semana
BEGIN TRY
    EXEC sp_RegistrarAtencionSanitaria 'LA LIBERTAD', 'TRUJILLO', 'VICTOR LARCO', 'DENGUE', 2025, 60, '130111';
END TRY
BEGIN CATCH
    PRINT 'Error controlado capturado correctamente.';
END CATCH;


-- Prueba 3: Uso de la función escalar
SELECT departamento, provincia, COUNT(*) AS total_casos, dbo.fn_CalcularRiesgoEpidemico(COUNT(*)) AS nivel_riesgo
FROM stg_vigilancia_dengue
WHERE departamento = 'LA LIBERTAD'
GROUP BY departamento, provincia;

-- Evidencia final de auditoría
SELECT * FROM tb_log_auditoria ORDER BY id_log DESC;