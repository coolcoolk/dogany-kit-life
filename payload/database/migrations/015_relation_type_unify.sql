-- 015_relation_type_unify.sql  (target user_version 15)
-- ASCII-only file: legacy owner-language values this migration matches or writes are
-- UTF-8 byte literals (CAST(x'..' AS TEXT)); the decoded set is pinned by
-- tests/test_seed_labels.py.
-- reversible: no
-- Source: life-agent 014_relation_type_unify (renumbered; file-number == target uv).
-- persons.relation ko -> en data UPDATE. v14 -> v15. Pure data UPDATE;
-- idempotent (re-running finds no ko rows). No-op on a fresh mint (0 persons).
-- reversible:no -- the ko originals are not preserved once rewritten to en.

UPDATE persons SET relation='close_friend'
  WHERE relation=(CAST(x'ECB99CEAB5AC' AS TEXT)) AND intimacy_id IN (3,4);
UPDATE persons SET relation='friend'
  WHERE relation=(CAST(x'ECB99CEAB5AC' AS TEXT)) AND intimacy_id IN (5,6);
UPDATE persons SET relation='acquaintance'
  WHERE relation=(CAST(x'ECB99CEAB5AC' AS TEXT)) AND intimacy_id=7;
UPDATE persons SET relation='friend'
  WHERE relation=(CAST(x'ECB99CEAB5AC' AS TEXT)) AND intimacy_id IS NULL;
UPDATE persons SET relation='business'
  WHERE relation=(CAST(x'EBB984ECA688EB8B88EC8AA4' AS TEXT));
UPDATE persons SET relation='partner'
  WHERE relation=(CAST(x'EC97B0EC9DB8' AS TEXT));
UPDATE persons SET relation='family'
  WHERE relation=(CAST(x'EAB080ECA1B1' AS TEXT) || '&' || CAST(x'ECB99CECB299' AS TEXT));

PRAGMA user_version = 15;
