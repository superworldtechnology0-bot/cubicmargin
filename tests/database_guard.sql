-- Disposable integration database only. DDL and the simulated edit roll back.
\set ON_ERROR_STOP on
BEGIN;
CREATE ROLE cm_policy_check NOLOGIN;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO cm_policy_check;
GRANT UPDATE(status) ON projects TO cm_policy_check;
SET LOCAL ROLE cm_policy_check;
DO $$
DECLARE current_org uuid; n int;
BEGIN
 IF EXISTS (SELECT FROM projects) THEN RAISE EXCEPTION 'unscoped read'; END IF;
 SELECT id INTO current_org FROM organizations WHERE slug LIKE 'trial-%' AND slug NOT LIKE '%-other' LIMIT 1;
 IF current_org IS NULL THEN RAISE EXCEPTION 'run tests/system.py first'; END IF;
 PERFORM set_config('cm.organization',current_org::text,true);
 SELECT count(*) INTO n FROM projects WHERE organization_id=current_org;
 IF n=0 OR EXISTS (SELECT FROM users WHERE organization_id<>current_org)
 THEN RAISE EXCEPTION 'unexpected tenant visibility'; END IF;
 RAISE NOTICE 'Tenant policy passed';
END $$;
RESET ROLE;
DO $$
DECLARE target uuid; tenant uuid;
BEGIN
 SELECT id,organization_id INTO target,tenant FROM projects WHERE status='DELIVERED' LIMIT 1;
 IF target IS NULL THEN RAISE EXCEPTION 'run tests/system.py first'; END IF;
 PERFORM set_config('cm.organization',tenant::text,true);
 BEGIN
  UPDATE projects SET formula_verified=false, status='DELIVERED' WHERE id=target;
  SET CONSTRAINTS cm_release IMMEDIATE;
  RAISE EXCEPTION 'guard failed';
 EXCEPTION WHEN check_violation THEN RAISE NOTICE 'Release guard passed'; END;
END $$;
ROLLBACK;
