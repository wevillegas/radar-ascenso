-- Funciona igual en PostgreSQL y en SQLite.
DROP VIEW IF EXISTS v_jugador_temporada;
DROP VIEW IF EXISTS v_club_temporada;
DROP TABLE IF EXISTS fichaje;
DROP TABLE IF EXISTS nota;
DROP TABLE IF EXISTS comparacion;
DROP TABLE IF EXISTS pase;
DROP TABLE IF EXISTS partido;
DROP TABLE IF EXISTS actuacion;
DROP TABLE IF EXISTS jugador;
DROP TABLE IF EXISTS club;

CREATE TABLE club (
    club_id INTEGER PRIMARY KEY,
    nombre  TEXT NOT NULL
);

CREATE TABLE jugador (
    jugador_id       INTEGER PRIMARY KEY,
    nombre           TEXT NOT NULL,
    fecha_nacimiento DATE,
    nacionalidad     TEXT
);

-- Lo que hizo un jugador en un club durante una temporada de liga
CREATE TABLE actuacion (
    jugador_id INTEGER NOT NULL REFERENCES jugador (jugador_id),
    club_id    INTEGER NOT NULL REFERENCES club (club_id),
    temporada  INTEGER NOT NULL,
    posicion   TEXT NOT NULL,
    partidos   INTEGER NOT NULL,
    titular    INTEGER NOT NULL,
    minutos    INTEGER NOT NULL,
    goles      INTEGER NOT NULL,
    amarillas  INTEGER NOT NULL,
    rojas      INTEGER NOT NULL,
    PRIMARY KEY (jugador_id, club_id, temporada)
);

CREATE TABLE partido (
    partido_id      INTEGER PRIMARY KEY,
    temporada       INTEGER NOT NULL,
    local_id        INTEGER NOT NULL,
    visitante_id    INTEGER NOT NULL,
    goles_local     INTEGER NOT NULL,
    goles_visitante INTEGER NOT NULL
);

CREATE TABLE pase (
    pase_id      INTEGER PRIMARY KEY,
    jugador_id   INTEGER NOT NULL,
    fecha        DATE NOT NULL,
    tipo         TEXT,
    club_sale_id INTEGER,
    club_sale    TEXT,
    club_llega_id INTEGER,
    club_llega   TEXT
);
CREATE INDEX ix_pase_jugador ON pase (jugador_id, fecha);

-- Cada jugador comparado con los de su puesto y temporada (la escribe radar/comparacion.py)
CREATE TABLE comparacion (
    jugador_id   INTEGER NOT NULL REFERENCES jugador (jugador_id),
    temporada    INTEGER NOT NULL,
    p_goles      REAL,               -- 0 a 1: a qué parte de los de su puesto supera en goles cada 90
    p_continuidad REAL NOT NULL,     -- en minutos y partidos de titular
    p_disciplina REAL NOT NULL,      -- en tarjetas (más alto = menos tarjetas)
    dudoso       INTEGER NOT NULL,   -- 1 = dato de la API con un error conocido
    PRIMARY KEY (jugador_id, temporada)
);

-- Refuerzos de cada mercado de verano y cómo les fue (la escribe radar/fichajes.py)
CREATE TABLE fichaje (
    temporada     INTEGER NOT NULL,
    jugador_id    INTEGER NOT NULL,
    nombre        TEXT NOT NULL,
    club_id       INTEGER NOT NULL REFERENCES club (club_id),
    club_origen   TEXT,
    origen        TEXT,              -- categoría en la que estaba el club de origen; vacío si no hay categorías de ese año
    a_prestamo    INTEGER NOT NULL,
    edad          REAL,
    posicion      TEXT,
    participacion REAL,              -- vacío = la API no tiene sus minutos en el club (no se estiman)
    partidos      INTEGER,
    goles         INTEGER,
    minutos_anterior REAL,           -- participación del año anterior en la categoría; vacío si no jugó o el dato es dudoso
    etiqueta      TEXT NOT NULL,     -- Se afianzó, Alternó, Jugó poco, Sin minutos o Sin datos
    PRIMARY KEY (temporada, jugador_id, club_id)
);

-- Partidos, goles y goles recibidos de cada club. Cada partido cuenta dos veces: local y visitante.
CREATE VIEW v_club_temporada AS
WITH lados AS (
    SELECT temporada, local_id AS club_id, goles_local AS gf, goles_visitante AS gc FROM partido
    UNION ALL
    SELECT temporada, visitante_id, goles_visitante, goles_local FROM partido
),
resultados AS (
    SELECT temporada, club_id, COUNT(*) AS partidos, SUM(gf) AS goles_favor, SUM(gc) AS goles_contra
    FROM lados GROUP BY temporada, club_id
),
titulares AS (
    SELECT temporada, club_id, SUM(titular) AS titularidades FROM actuacion GROUP BY temporada, club_id
)
SELECT r.temporada, r.club_id, c.nombre AS club, r.partidos, r.goles_favor, r.goles_contra,
       -- 1.0 = la API tiene cargados los 11 titulares de todos los partidos
       t.titularidades * 1.0 / (r.partidos * 11) AS cobertura
FROM resultados r
JOIN titulares t ON t.temporada = r.temporada AND t.club_id = r.club_id
JOIN club c ON c.club_id = r.club_id;

-- Una fila por jugador y temporada. Si jugó en dos clubes se suman, y queda el club donde jugó más.
CREATE VIEW v_jugador_temporada AS
WITH por_club AS (
    SELECT a.*, v.club, v.cobertura, v.goles_favor AS goles_equipo, v.goles_contra * 1.0 / v.partidos AS gc_por_partido,
           CASE WHEN a.minutos > v.partidos * 90 THEN 1.0
                ELSE a.minutos * 1.0 / (v.partidos * 90) END AS participacion,
           ROW_NUMBER() OVER (PARTITION BY a.jugador_id, a.temporada ORDER BY a.minutos DESC, a.club_id) AS orden
    FROM actuacion a
    JOIN v_club_temporada v ON v.temporada = a.temporada AND v.club_id = a.club_id
),
sumas AS (
    SELECT jugador_id, temporada, SUM(partidos) AS partidos, SUM(titular) AS titular, SUM(minutos) AS minutos,
           SUM(goles) AS goles, SUM(amarillas) AS amarillas, SUM(rojas) AS rojas,
           CASE WHEN SUM(participacion) > 1 THEN 1.0 ELSE SUM(participacion) END AS participacion
    FROM por_club GROUP BY jugador_id, temporada
)
SELECT s.jugador_id, s.temporada, j.nombre, j.fecha_nacimiento, j.nacionalidad,
       p.posicion, p.club_id, p.club, p.cobertura, p.gc_por_partido, p.goles AS goles_club, p.goles_equipo,
       s.partidos, s.titular, s.minutos, s.goles, s.amarillas, s.rojas, s.participacion,
       s.goles * 90.0 / s.minutos AS goles_90,
       (s.amarillas + 3 * s.rojas) * 90.0 / s.minutos AS tarjetas_90
FROM sumas s
JOIN por_club p ON p.jugador_id = s.jugador_id AND p.temporada = s.temporada AND p.orden = 1
JOIN jugador j ON j.jugador_id = s.jugador_id;
