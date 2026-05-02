create extension postgis ;

CREATE TABLE mypoints (
id SERIAL PRIMARY KEY,
name VARCHAR(15),
geom GEOMETRY(Point, 4326)
);

INSERT INTO mypoints(name, geom)
VALUES('TESTING', ST_GeomFromText('POINT(-71.060316 48.432044)', 4326));

commit ;


select * from mypoints ;

INSERT INTO mypoints (name, geom) VALUES
('Tehran Cafe',      ST_SetSRID(ST_MakePoint(51.4, 35.7), 4326)),
('Central Restau', ST_SetSRID(ST_MakePoint(51.6, 35.75), 4326)),
('City Library',     ST_SetSRID(ST_MakePoint(51.45, 35.65), 4326)),
('Public Park',      ST_SetSRID(ST_MakePoint(51.35, 35.72), 4326)),
('Far Mall',         ST_SetSRID(ST_MakePoint(51.9, 36.0), 4326));



SELECT *
FROM mypoints
WHERE geom && ST_MakeEnvelope(51.3, 35.6, 51.6, 35.8, 4326);

