-- Legacy cache expiry (KLF-100 d1, owner-confirmed 2026-11-24): a food cache row
-- with no value_source token (cached before sources existed) drops out of food lookup.
-- The row is archived, not deleted (meal_food_archive_124); when the food comes up again
-- the agent looks it up fresh and caches it with its source. Past meal rows keep their
-- numbers (they live on the meal row) and grade as before: the frozen pre-upgrade grader
-- reads the archived row first (meal_legacy_grade). Rows that carry a token are untouched.
-- reversible: run tools/rollback-meal-food-expiry-124.sql (back to 123; a key cached
-- fresh since keeps its new row, the archived copy is restored for every other key).
.bail on
.timeout 5000
CREATE TEMP TABLE _guard_124(v);
CREATE TEMP TRIGGER _guard_124_refuse BEFORE INSERT ON _guard_124 BEGIN
 SELECT RAISE(FAIL, 'migration 124 requires user_version 123');
END;
INSERT INTO _guard_124 SELECT 1 WHERE (SELECT user_version FROM pragma_user_version)<>123;
BEGIN IMMEDIATE;
CREATE TABLE meal_food_archive_124 (
    key TEXT PRIMARY KEY, name TEXT NOT NULL, grams REAL, kcal REAL,
    carb REAL NOT NULL DEFAULT 0, protein REAL NOT NULL DEFAULT 0, fat REAL NOT NULL DEFAULT 0,
    fiber REAL NOT NULL DEFAULT 0, sugar REAL NOT NULL DEFAULT 0, sodium_mg REAL NOT NULL DEFAULT 0,
    source TEXT, estimated INTEGER NOT NULL DEFAULT 0, updated_by TEXT, updated_at TEXT NOT NULL,
    caffeine_mg REAL, caffeine_origin TEXT, caffeine_source TEXT, value_source TEXT,
    archived_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
INSERT INTO meal_food_archive_124(key, name, grams, kcal, carb, protein, fat, fiber, sugar,
    sodium_mg, source, estimated, updated_by, updated_at, caffeine_mg, caffeine_origin,
    caffeine_source, value_source)
 SELECT key, name, grams, kcal, carb, protein, fat, fiber, sugar, sodium_mg, source,
        estimated, updated_by, updated_at, caffeine_mg, caffeine_origin, caffeine_source,
        value_source
 FROM meal_food WHERE value_source IS NULL OR trim(value_source)='';
DELETE FROM meal_food WHERE key IN (SELECT key FROM meal_food_archive_124);
PRAGMA user_version=124;
COMMIT;
