-- A bus/train/plane ticket's ride, leg and buffer rows were stored with kind
-- 'appointment' while their block_class is travel; the travel-deriver's own legs are
-- kind 'task' + block_class 'travel'. Rows stored the old way are corrected in place,
-- once: only block_class travel rows whose derived_role is a ticket role and whose kind
-- is still 'appointment'. Nothing else about the row changes.
-- reversible: UPDATE block SET kind_token='appointment' for the same rows (derived_role ticket_*);
--   PRAGMA user_version=120;
.bail on
.timeout 5000
CREATE TEMP TABLE _guard_121(v);
CREATE TEMP TRIGGER _guard_121_refuse BEFORE INSERT ON _guard_121 BEGIN
 SELECT RAISE(FAIL, 'migration 121 requires user_version 120');
END;
INSERT INTO _guard_121 SELECT 1 WHERE (SELECT user_version FROM pragma_user_version)<>120;
BEGIN IMMEDIATE;
UPDATE block SET kind_token='task'
 WHERE kind_token='appointment'
   AND id IN (SELECT block_id FROM block_attr WHERE attr_token='derived_role'
                AND value IN ('ticket_ride','ticket_leg','ticket_buffer'))
   AND id IN (SELECT block_id FROM block_attr WHERE attr_token='block_class' AND value='travel');
PRAGMA user_version=121;
COMMIT;
DROP TABLE _guard_121;
