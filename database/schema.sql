-- =====================================================================
-- Sistema web para la gestion y control de presupuesto mensual
-- de los estudiantes universitarios
--
-- Script de creacion de la base de datos  (Sprint 1 - HU-01)
-- Motor: MySQL 8.0+ (compatible con MariaDB 10.5+)
-- Codificacion: utf8mb4  |  Motor de tablas: InnoDB
--
-- Uso:  mysql -u root -p < database/schema.sql
--   o:  flask --app run init-db
--
-- El script es idempotente: puede ejecutarse varias veces sin error
-- y sin borrar datos existentes (usa IF NOT EXISTS).
-- =====================================================================

CREATE DATABASE IF NOT EXISTS presupuesto_mensual
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE presupuesto_mensual;

-- ---------------------------------------------------------------------
-- usuarios: estudiantes registrados en el sistema.
-- La contrasena NUNCA se guarda en texto plano: solo su hash.
-- El correo es unico (la coleccion _ci lo hace insensible a mayusculas).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id              INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nombre          VARCHAR(100)  NOT NULL,
    correo          VARCHAR(150)  NOT NULL,
    password_hash   VARCHAR(255)  NOT NULL,
    fecha_registro  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_usuarios        PRIMARY KEY (id),
    CONSTRAINT uq_usuarios_correo UNIQUE (correo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- ingresos: dinero que recibe el estudiante (mesada, monitoria, etc.).
-- Si se elimina el usuario, se eliminan sus ingresos (ON DELETE CASCADE).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ingresos (
    id              INT UNSIGNED   NOT NULL AUTO_INCREMENT,
    usuario_id      INT UNSIGNED   NOT NULL,
    monto           DECIMAL(12,2)  NOT NULL,
    fecha           DATE           NOT NULL,
    concepto        VARCHAR(150)   NOT NULL,
    fecha_creacion  DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_ingresos         PRIMARY KEY (id),
    CONSTRAINT fk_ingresos_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_ingresos_monto   CHECK (monto > 0),
    INDEX idx_ingresos_usuario_fecha (usuario_id, fecha)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- gastos: dinero que gasta el estudiante, clasificado por categoria.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS gastos (
    id              INT UNSIGNED   NOT NULL AUTO_INCREMENT,
    usuario_id      INT UNSIGNED   NOT NULL,
    monto           DECIMAL(12,2)  NOT NULL,
    fecha           DATE           NOT NULL,
    categoria       VARCHAR(60)    NOT NULL,
    descripcion     VARCHAR(150)   NULL,
    fecha_creacion  DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_gastos         PRIMARY KEY (id),
    CONSTRAINT fk_gastos_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_gastos_monto   CHECK (monto > 0),
    INDEX idx_gastos_usuario_fecha (usuario_id, fecha)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- presupuestos: monto maximo que el estudiante planea gastar en un mes.
-- Solo puede existir un presupuesto por usuario, anio y mes.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS presupuestos (
    id              INT UNSIGNED       NOT NULL AUTO_INCREMENT,
    usuario_id      INT UNSIGNED       NOT NULL,
    anio            SMALLINT UNSIGNED  NOT NULL,
    mes             TINYINT UNSIGNED   NOT NULL,
    monto           DECIMAL(12,2)      NOT NULL,
    fecha_creacion  DATETIME           NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_presupuestos         PRIMARY KEY (id),
    CONSTRAINT fk_presupuestos_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT uq_presupuestos_periodo UNIQUE (usuario_id, anio, mes),
    CONSTRAINT ck_presupuestos_monto   CHECK (monto > 0),
    CONSTRAINT ck_presupuestos_mes     CHECK (mes BETWEEN 1 AND 12),
    CONSTRAINT ck_presupuestos_anio    CHECK (anio BETWEEN 2000 AND 2100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- intentos_login: intentos fallidos consecutivos de inicio de sesion por
-- correo (Sprint 2 - HU-09). Tras 5 fallos seguidos se bloquea el correo
-- durante 10 minutos (bloqueado_hasta). Un inicio de sesion correcto borra
-- la fila. No lleva llave foranea a proposito: tambien se cuentan los
-- intentos con correos que no existen, para no revelar que cuentas hay.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS intentos_login (
    correo           VARCHAR(150)       NOT NULL,
    fallos           SMALLINT UNSIGNED  NOT NULL DEFAULT 0,
    ultimo_fallo     DATETIME           NOT NULL DEFAULT CURRENT_TIMESTAMP,
    bloqueado_hasta  DATETIME           NULL,
    CONSTRAINT pk_intentos_login PRIMARY KEY (correo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
