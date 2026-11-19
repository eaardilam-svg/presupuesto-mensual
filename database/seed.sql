-- =====================================================================
-- Datos de ejemplo SIMULADOS (Sprint 1 - HU-01)
-- No contienen informacion financiera real: son solo para pruebas y
-- demostraciones, tal como lo establece la viabilidad del proyecto.
--
-- Usuarios de prueba:
--   demo@example.com  /  Demo12345
--   ana@example.com   /  Prueba12345
--
-- El script es idempotente: borra primero a los usuarios de ejemplo
-- (sus ingresos, gastos y presupuestos se eliminan en cascada) y los
-- vuelve a crear.
-- =====================================================================

USE presupuesto_mensual;

DELETE FROM usuarios WHERE correo IN ('demo@example.com', 'ana@example.com');

INSERT INTO usuarios (nombre, correo, password_hash)
VALUES ('Usuario Demo', 'demo@example.com', 'scrypt:32768:8:1$DbGQc8mESa0Ddb14$43e949894608ec30240b87b9f312e686be982b0f2abaa62d31ea5a49090304fb649616b75746214fcd01673cd21e9b4bf5bd938a461c356c8759a71751c34e45');
SET @demo_id = LAST_INSERT_ID();

INSERT INTO usuarios (nombre, correo, password_hash)
VALUES ('Ana Prueba', 'ana@example.com', 'scrypt:32768:8:1$lkGbHZV7x7GRjeGI$73d29e89f401538da7b14deeea6148f7a459adcd8d8b9e624b0056380bfea0555d48916debf66a5c68fdf6a325dfe905ae416c42cfcf3a65097c10df85ea08e2');
SET @ana_id = LAST_INSERT_ID();

INSERT INTO ingresos (usuario_id, monto, fecha, concepto) VALUES
    (@demo_id, 800000.00, '2026-10-01', 'Mesada familiar'),
    (@demo_id, 350000.00, '2026-10-05', 'Monitoria academica'),
    (@ana_id,  600000.00, '2026-10-01', 'Apoyo familiar');

INSERT INTO gastos (usuario_id, monto, fecha, categoria, descripcion) VALUES
    (@demo_id, 120000.00, '2026-10-02', 'Transporte',          'Recarga de tarjeta de transporte'),
    (@demo_id, 310000.00, '2026-10-03', 'Alimentacion',        'Almuerzos del mes'),
    (@demo_id,  85000.00, '2026-10-08', 'Materiales de estudio', 'Fotocopias y libro'),
    (@demo_id,  60000.00, '2026-10-12', 'Entretenimiento',     'Cine con amigos'),
    (@ana_id,  150000.00, '2026-10-04', 'Alimentacion',        'Mercado');

INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES
    (@demo_id, 2026, 10, 1000000.00),
    (@ana_id,  2026, 10,  500000.00);
