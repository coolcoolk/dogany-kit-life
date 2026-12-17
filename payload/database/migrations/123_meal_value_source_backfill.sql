-- Value source: every meal row now carries the source its numbers came from (block_attr
-- meal_value_source); kit_life.meal_row_grade reads that token alone. Rows written
-- before sources existed must read exactly as they did (ruling KLF-100 r18): they get
-- the marker 'legacy_m1' and the kit grades them with the frozen pre-upgrade grader
-- (meal_legacy_grade: receipt, cache and portion declaration read at view time, as the
-- owner saw them). Nothing is mapped or guessed here, so no row can change.
-- A row that already names a source is untouched. Marked rows carry
-- source='migration:123' so the rollback removes exactly them.
-- meal_food.value_source: the declared source token has its own field; meal_food.source keeps the
-- free text / URL as written (legacy grading reads that text exactly as before).
-- v_daily_energy no longer carries intake_kcal (the one kcal rule is kit_life.MEALS_V32.kcal; no reader of the view used the column).
-- reversible: run tools/rollback-meal-value-source-123.sql (back to 122; 123 re-applies).
.bail on
.timeout 5000
CREATE TEMP TABLE _guard_123(v);
CREATE TEMP TRIGGER _guard_123_refuse BEFORE INSERT ON _guard_123 BEGIN
 SELECT RAISE(FAIL, 'migration 123 requires user_version 122');
END;
INSERT INTO _guard_123 SELECT 1 WHERE (SELECT user_version FROM pragma_user_version)<>122;
BEGIN IMMEDIATE;
ALTER TABLE meal_food ADD COLUMN value_source TEXT;
DROP VIEW v_daily_energy;
CREATE VIEW v_daily_energy AS
SELECT
  d.date,
  COALESCE(m.protein_g,  0)   AS protein_g,
  COALESCE(m.carb_g,     0)   AS carb_g,
  COALESCE(m.fat_g,      0)   AS fat_g,
  COALESCE(w.burn_kcal,  0)   AS burn_kcal,
  COALESCE(w.workout_min,0)   AS workout_min
FROM
  (SELECT date FROM block WHERE settled_by = 'meal-record'
   UNION SELECT date FROM workouts) d
  LEFT JOIN (
    SELECT b.date AS date,
           SUM(COALESCE((SELECT m.value FROM measure m WHERE m.block_id = b.id AND m.metric = 'protein' LIMIT 1),0)) AS protein_g,
           SUM(COALESCE((SELECT m.value FROM measure m WHERE m.block_id = b.id AND m.metric = 'carb' LIMIT 1),0))    AS carb_g,
           SUM(COALESCE((SELECT m.value FROM measure m WHERE m.block_id = b.id AND m.metric = 'fat' LIMIT 1),0))     AS fat_g
    FROM block b WHERE b.settled_by = 'meal-record' GROUP BY b.date
  ) m ON m.date = d.date
  LEFT JOIN (
    SELECT date, SUM(kcal) burn_kcal, SUM(minutes) workout_min
    FROM workouts GROUP BY date
  ) w ON w.date = d.date;
INSERT INTO block_attr(block_id, attr_token, value, source)
 SELECT b.id, 'meal_value_source', 'legacy_m1', 'migration:123'
 FROM block b
 WHERE b.settled_by='meal-record'
   AND NOT EXISTS(SELECT 1 FROM block_attr a WHERE a.block_id=b.id AND a.attr_token='meal_value_source');
PRAGMA user_version=123;
COMMIT;
