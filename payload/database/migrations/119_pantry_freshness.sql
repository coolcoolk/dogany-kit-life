-- Shelf life: how a home food item is stored and since when. Additive columns on
-- owned_stock only; the deadline itself is computed (pantry_freshness.py), never stored.
-- reversible: run tools/rollback-pantry-freshness-119.sql (clears the facts, back to 118; columns stay, 118 code ignores them).
.bail on
.timeout 5000
CREATE TEMP TABLE _guard_119(v);
CREATE TEMP TRIGGER _guard_119_refuse BEFORE INSERT ON _guard_119 BEGIN
 SELECT RAISE(FAIL, 'migration 119 requires user_version 118');
END;
INSERT INTO _guard_119 SELECT 1 WHERE (SELECT user_version FROM pragma_user_version)<>118;
BEGIN IMMEDIATE;
ALTER TABLE owned_stock ADD COLUMN storage TEXT CHECK(storage IS NULL OR storage IN ('fridge','freezer','room'));
ALTER TABLE owned_stock ADD COLUMN stored_on TEXT;
ALTER TABLE owned_stock ADD COLUMN opened_on TEXT;
ALTER TABLE owned_stock ADD COLUMN thawed_on TEXT;
ALTER TABLE owned_stock ADD COLUMN expires_on TEXT;
PRAGMA user_version=119;
COMMIT;
