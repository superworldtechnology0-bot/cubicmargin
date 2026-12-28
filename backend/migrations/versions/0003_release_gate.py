"""Defend the final transition even when it is attempted outside FastAPI."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("""
 CREATE FUNCTION cm_verify_release() RETURNS trigger LANGUAGE plpgsql AS $$
 BEGIN
 IF NEW.status <> 'DELIVERED' THEN RETURN NEW; END IF;
 IF NOT NEW.formula_verified OR
 NOT EXISTS (SELECT FROM qa_signoffs q JOIN users u ON u.id=q.qa_engineer_user_id AND u.organization_id=q.organization_id
 WHERE q.project_id=NEW.id AND q.organization_id=NEW.organization_id AND u.role='QA_ENGINEER' AND u.is_active
 AND q.qa_engineer_name_snapshot=u.full_name AND q.qa_engineer_user_id=NEW.assigned_qa_user_id)
 OR 4 <> (SELECT count(DISTINCT file_category) FROM project_files WHERE project_id=NEW.id
 AND organization_id=NEW.organization_id AND current AND upload_status='UPLOADED'
 AND file_category IN ('FINAL_EXCEL','FINAL_ZIP','FINAL_RISK_PDF','QA_MARKED_PDF'))
 OR NOT EXISTS (SELECT FROM drawing_sheets WHERE project_id=NEW.id AND organization_id=NEW.organization_id AND is_relevant_to_trade)
 OR EXISTS (SELECT FROM drawing_sheets WHERE project_id=NEW.id AND organization_id=NEW.organization_id AND is_relevant_to_trade AND NOT scale_verified_by_qa)
 OR EXISTS (SELECT FROM risk_log_items WHERE project_id=NEW.id AND organization_id=NEW.organization_id AND qa_status <> 'DISMISSED' AND (qa_status <> 'APPROVED' OR NOT citation_verified))
 OR EXISTS (SELECT FROM extracted_schedules WHERE project_id=NEW.id AND organization_id=NEW.organization_id AND NOT qa_verified)
 OR NOT EXISTS (SELECT FROM takeoff_line_items WHERE project_id=NEW.id AND organization_id=NEW.organization_id)
 OR EXISTS (SELECT FROM takeoff_line_items WHERE project_id=NEW.id AND organization_id=NEW.organization_id AND (NOT qa_verified OR json_array_length(anomaly_flags_json)>0))
 THEN RAISE EXCEPTION 'Incomplete concrete QA sign-off' USING ERRCODE='23514'; END IF;
 RETURN NEW;
 END $$""")
    op.execute("""CREATE CONSTRAINT TRIGGER cm_release AFTER INSERT OR UPDATE OF status ON projects
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION cm_verify_release()""")
    op.execute("""CREATE UNIQUE INDEX one_current_output ON project_files(organization_id, project_id, file_category)
 WHERE current AND file_category IN ('FINAL_EXCEL','FINAL_ZIP','FINAL_RISK_PDF','QA_MARKED_PDF','BLUEBEAM_CSV','BLUEBEAM_XFDF')""")


def downgrade():
    op.execute("DROP INDEX one_current_output")
    op.execute("DROP TRIGGER cm_release ON projects")
    op.execute("DROP FUNCTION cm_verify_release()")
