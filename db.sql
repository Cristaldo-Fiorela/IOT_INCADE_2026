-- Esquema del estacionamiento inteligente (PostgreSQL)
-- Se ejecuta solo la primera vez que arranca el contenedor de la base.

CREATE DATABASE estacionamiento;

CREATE TABLE garage (
  id        SERIAL PRIMARY KEY,
  nombre    VARCHAR(100) NOT NULL,
  direccion VARCHAR(150),
  capacidad INT NOT NULL            -- cantidad de lugares activos
);

CREATE TABLE lugar (
  id          SERIAL PRIMARY KEY,
  garage_id   INT NOT NULL REFERENCES garage(id),
  codigo      VARCHAR(10) NOT NULL,  -- mismo id que en lugares.json (A2, B3...)
  zona        CHAR(1) NOT NULL,      -- fila: A, B, C, D, E
  numero      INT NOT NULL,          -- posición dentro de la fila, de izquierda a derecha
  tipo        VARCHAR(30) NOT NULL DEFAULT 'normal',  -- normal, discapacitados, moto
  activo      BOOLEAN NOT NULL DEFAULT TRUE,          -- FALSE = todavía no se analiza
  ocupado     BOOLEAN NOT NULL DEFAULT FALSE,         -- estado actual
  actualizado TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (garage_id, codigo)
);

CREATE TABLE evento (
  id       SERIAL PRIMARY KEY,
  lugar_id INT NOT NULL REFERENCES lugar(id),
  tipo     VARCHAR(10) NOT NULL CHECK (tipo IN ('entrada', 'salida')),
  ts       TIMESTAMP NOT NULL     -- hora simulada del video
);
CREATE INDEX idx_evento_ts ON evento (ts);
CREATE INDEX idx_evento_lugar_ts ON evento (lugar_id, ts);

CREATE TABLE alerta (
  id        SERIAL PRIMARY KEY,
  garage_id INT NOT NULL REFERENCES garage(id),
  tipo      VARCHAR(20) NOT NULL CHECK (tipo IN ('lleno', 'liberado')),
  ts        TIMESTAMP NOT NULL
);

-- Valores de configuración (por ejemplo, la hora real a la que arranca el video).
CREATE TABLE config (
  clave VARCHAR(50) PRIMARY KEY,
  valor VARCHAR(200) NOT NULL
);

-- Libres y ocupados por estacionamiento, solo con lugares activos.
CREATE VIEW estado_garage AS
SELECT g.id AS garage_id,
       g.nombre,
       COUNT(*) FILTER (WHERE l.activo)                     AS total,
       COUNT(*) FILTER (WHERE l.activo AND l.ocupado)       AS ocupados,
       COUNT(*) FILTER (WHERE l.activo AND NOT l.ocupado)   AS libres
FROM garage g
JOIN lugar l ON l.garage_id = g.id
GROUP BY g.id, g.nombre;

-- ---------- Datos iniciales ----------

INSERT INTO garage (id, nombre, direccion, capacidad)
VALUES (1, 'Estacionamiento demo', NULL, 14);
SELECT setval(pg_get_serial_sequence('garage', 'id'), 1);

-- Activos: filas A y B. A1 queda inactivo hasta confirmar que es un lugar real.
-- Filas C, D y E inactivas: se prenden con UPDATE lugar SET activo = TRUE WHERE zona = 'C';
INSERT INTO lugar (garage_id, codigo, zona, numero, tipo, activo) VALUES
  (1, 'A1', 'A', 1, 'normal', FALSE),
  (1, 'A2', 'A', 2, 'normal', TRUE),
  (1, 'A3', 'A', 3, 'normal', TRUE),
  (1, 'A4', 'A', 4, 'normal', TRUE),
  (1, 'A5', 'A', 5, 'normal', TRUE),
  (1, 'A6', 'A', 6, 'normal', TRUE),
  (1, 'A7', 'A', 7, 'normal', TRUE),
  (1, 'A8', 'A', 8, 'normal', TRUE),
  (1, 'B1', 'B', 1, 'normal', TRUE),
  (1, 'B2', 'B', 2, 'normal', TRUE),
  (1, 'B3', 'B', 3, 'normal', TRUE),
  (1, 'B4', 'B', 4, 'normal', TRUE),
  (1, 'B5', 'B', 5, 'normal', TRUE),
  (1, 'B6', 'B', 6, 'normal', TRUE),
  (1, 'B7', 'B', 7, 'normal', TRUE),
  (1, 'C1', 'C', 1, 'normal', FALSE),
  (1, 'C2', 'C', 2, 'normal', FALSE),
  (1, 'C3', 'C', 3, 'normal', FALSE),
  (1, 'C4', 'C', 4, 'normal', FALSE),
  (1, 'C5', 'C', 5, 'normal', FALSE),
  (1, 'C6', 'C', 6, 'normal', FALSE),
  (1, 'C7', 'C', 7, 'normal', FALSE),
  (1, 'D1', 'D', 1, 'normal', FALSE),
  (1, 'D2', 'D', 2, 'normal', FALSE),
  (1, 'D3', 'D', 3, 'normal', FALSE),
  (1, 'D4', 'D', 4, 'normal', FALSE),
  (1, 'D5', 'D', 5, 'normal', FALSE),
  (1, 'D6', 'D', 6, 'normal', FALSE),
  (1, 'D7', 'D', 7, 'normal', FALSE),
  (1, 'D8', 'D', 8, 'normal', FALSE),
  (1, 'D9', 'D', 9, 'normal', FALSE),
  (1, 'E1', 'E', 1, 'normal', FALSE),
  (1, 'E2', 'E', 2, 'normal', FALSE);

-- Hora simulada a la que arranca el video (cambiala cuando tengas el dato real).
INSERT INTO config (clave, valor) VALUES ('video_inicio', '2026-01-01 08:00:00');
