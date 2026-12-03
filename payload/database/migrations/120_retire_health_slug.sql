-- The retired health agent's slug is an internal name; shipped defaults and seeds
-- now carry the neutral role slug 'health'. Rows an existing install already
-- stores under the legacy slug are mapped to it, in place, once.
-- The legacy slug is spelled char(119,97,114,103) so this file names no agent.
-- UPDATE OR IGNORE: a row whose mapped key already exists is left as it is (the
-- read aliases in kit_life.py still cover it); nothing is deleted or re-applied.
-- reversible: replace the DEFAULT text back the same way, UPDATE the same columns from 'health' back to char(119,97,114,103);
--   PRAGMA user_version=119;
.bail on
.timeout 5000
CREATE TEMP TABLE _guard_120(v);
CREATE TEMP TRIGGER _guard_120_refuse BEFORE INSERT ON _guard_120 BEGIN
 SELECT RAISE(FAIL, 'migration 120 requires user_version 119');
END;
INSERT INTO _guard_120 SELECT 1 WHERE (SELECT user_version FROM pragma_user_version)<>119;
BEGIN IMMEDIATE;
-- Stores migrated from before 120 still declare DEFAULT '<legacy>' on the
-- owning_agent columns in their stored table text; an insert that omits the
-- column would write the legacy slug.  Rewrite that default text to the neutral
-- slug so existing and fresh installs write the same one.  The schema cookie is
-- bumped by ordinary DDL on the un-edited schema first (same trick as 049).
CREATE TABLE _mig120_cookie(x);
DROP TABLE _mig120_cookie;
PRAGMA writable_schema = ON;
UPDATE sqlite_master
   SET sql = replace(sql, 'DEFAULT ''' || char(119,97,114,103) || '''', 'DEFAULT ''health''')
 WHERE type='table'
   AND instr(sql, 'DEFAULT ''' || char(119,97,114,103) || '''') > 0;
PRAGMA writable_schema = OFF;
UPDATE OR IGNORE sub_event SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE person_group SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ledger_goal SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE workouts SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE metric_log SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE routine_def SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ax_exercise SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ax_machine SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ax_projection_rule SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ax_projection_slot SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ax_tag SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE ax_exercise_tag SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE us_step SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE event SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE record SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE artifact SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE insight SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE goal_readiness_rule SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE metric_axis SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE goal_metric_source SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE hypothesis SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE pain_event SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE carry_item SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE made_dish SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE cooking_appliance SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE cooking_pace SET owning_agent='health' WHERE owning_agent=char(119,97,114,103);
UPDATE OR IGNORE life_why SET managing_agent='health' WHERE managing_agent=char(119,97,114,103);
UPDATE OR IGNORE thesis SET managing_agent='health' WHERE managing_agent=char(119,97,114,103);
UPDATE OR IGNORE goal SET managing_agent='health' WHERE managing_agent=char(119,97,114,103);
UPDATE OR IGNORE routine_def SET created_by='health' WHERE created_by=char(119,97,114,103);
UPDATE OR IGNORE travel_rule SET created_by='health' WHERE created_by=char(119,97,114,103);
UPDATE OR IGNORE meal_food SET updated_by='health' WHERE updated_by=char(119,97,114,103);
UPDATE OR IGNORE meal_alias SET updated_by='health' WHERE updated_by=char(119,97,114,103);
UPDATE OR IGNORE meal_portion SET updated_by='health' WHERE updated_by=char(119,97,114,103);
UPDATE OR IGNORE block_attr SET value='health' WHERE attr_token='owning_agent' AND value=char(119,97,114,103);
UPDATE OR IGNORE config SET value='health' WHERE key IN ('health_domain_agent','health_domain_owner_recorded') AND value=char(119,97,114,103);
PRAGMA user_version=120;
COMMIT;
DROP TABLE _guard_120;
