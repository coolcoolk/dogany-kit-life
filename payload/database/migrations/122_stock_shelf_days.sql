-- Storage deadline: the shelf life the agent judged for a home food item is stock data and lives on the
-- stock row (owned_stock.shelf_days), not in config. Moves the round-1 config keys stock_shelf_<owned_id>.
-- reversible: run tools/rollback-stock-shelf-122.sql (copies the days back to config, back to 121; the column is dropped, 122 re-applies).
.bail on
.timeout 5000
CREATE TEMP TABLE _guard_122(v);
CREATE TEMP TRIGGER _guard_122_refuse BEFORE INSERT ON _guard_122 BEGIN
 SELECT RAISE(FAIL, 'migration 122 requires user_version 121');
END;
INSERT INTO _guard_122 SELECT 1 WHERE (SELECT user_version FROM pragma_user_version)<>121;
BEGIN IMMEDIATE;
ALTER TABLE owned_stock ADD COLUMN shelf_days INTEGER CHECK(shelf_days IS NULL OR shelf_days >= 1);
UPDATE owned_stock SET shelf_days=(SELECT CAST(c.value AS INTEGER) FROM config c WHERE c.key='stock_shelf_'||owned_stock.owned_id)
 WHERE EXISTS(SELECT 1 FROM config c WHERE c.key='stock_shelf_'||owned_stock.owned_id AND CAST(c.value AS INTEGER)>=1);
DELETE FROM config WHERE key LIKE 'stock\_shelf\_%' ESCAPE '\';
PRAGMA user_version=122;
COMMIT;
