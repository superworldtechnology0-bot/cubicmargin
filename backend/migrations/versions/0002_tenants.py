from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table(
        "organizations",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("us_timezone", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_table(
        "client_templates",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("trade_code", sa.Text(), nullable=False),
        sa.Column("r2_file_key", sa.Text(), nullable=False),
        sa.Column("mapping_config_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id"),
        sa.UniqueConstraint("r2_file_key"),
    )
    op.create_index(
        op.f("ix_client_templates_organization_id"),
        "client_templates",
        ["organization_id"],
        unique=False,
    )
    op.create_table(
        "notification_outbox",
        sa.Column("recipient", sa.Text(), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("link", sa.Text(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_notification_outbox_organization_id"),
        "notification_outbox",
        ["organization_id"],
        unique=False,
    )
    op.create_table(
        "users",
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "CLIENT_USER",
                "QA_ENGINEER",
                "ADMIN",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("organization_id", "id"),
    )
    op.create_index(
        op.f("ix_users_organization_id"), "users", ["organization_id"], unique=False
    )
    op.create_table(
        "projects",
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("project_location", sa.Text(), nullable=False),
        sa.Column("gc_name", sa.Text(), nullable=False),
        sa.Column("trade_code", sa.Text(), nullable=False),
        sa.Column("bid_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("client_template_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "INTAKE",
                "PROCESSING_AI",
                "AI_READY_FOR_QA",
                "IN_QA_MEASUREMENT",
                "QA_VERIFICATION",
                "DELIVERED",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("assigned_qa_user_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("client_notes", sa.Text(), nullable=False),
        sa.Column("owner_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("zone", sa.Text(), nullable=False),
        sa.Column("expected_files", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("review_notes", sa.Text(), nullable=False),
        sa.Column("rollup_json", sa.JSON(), nullable=False),
        sa.Column("formula_verified", sa.Boolean(), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.CheckConstraint("expected_files BETWEEN 2 AND 100"),
        sa.ForeignKeyConstraint(
            ["organization_id", "assigned_qa_user_id"],
            ["users.organization_id", "users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "client_template_id"],
            ["client_templates.organization_id", "client_templates.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "owner_id"],
            ["users.organization_id", "users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id"),
    )
    op.create_index(
        op.f("ix_projects_bid_due_at"), "projects", ["bid_due_at"], unique=False
    )
    op.create_index(
        op.f("ix_projects_organization_id"),
        "projects",
        ["organization_id"],
        unique=False,
    )
    op.create_table(
        "audit_events",
        sa.Column("actor_user_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["users.organization_id", "users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
    )
    op.create_index(
        op.f("ix_audit_events_organization_id"),
        "audit_events",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_project_id"), "audit_events", ["project_id"], unique=False
    )
    op.create_table(
        "processing_jobs",
        sa.Column(
            "job_type",
            sa.Enum(
                "SPLIT_INDEX",
                "SPEC_AUDIT",
                "ADDENDUM_DIFF",
                "SCHEDULE_EXTRACT",
                "COMPILE_DELIVERABLES",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "QUEUED",
                "RUNNING",
                "SUCCEEDED",
                "FAILED",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("progress_pct", sa.Integer(), nullable=False),
        sa.Column("metrics_json", sa.JSON(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
    )
    op.create_index(
        op.f("ix_processing_jobs_organization_id"),
        "processing_jobs",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_processing_jobs_project_id"),
        "processing_jobs",
        ["project_id"],
        unique=False,
    )
    op.create_table(
        "project_files",
        sa.Column(
            "file_category",
            sa.Enum(
                "DRAWINGS",
                "SPEC_BOOK",
                "ADDENDUM",
                "QA_MARKED_PDF",
                "BLUEBEAM_CSV",
                "BLUEBEAM_XFDF",
                "FINAL_EXCEL",
                "FINAL_RISK_PDF",
                "FINAL_ZIP",
                "CLIENT_TEMPLATE",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "upload_status",
            sa.Enum(
                "PENDING_UPLOAD",
                "UPLOADED",
                "FAILED",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("revision_label", sa.Text(), nullable=False),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("r2_key", sa.Text(), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("sha256_hash", sa.String(length=64), nullable=True),
        sa.Column("uploaded_by_user_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("current", sa.Boolean(), nullable=False),
        sa.Column("content_type", sa.Text(), nullable=False),
        sa.Column("pages_key", sa.Text(), nullable=True),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.CheckConstraint(
            "upload_status != 'UPLOADED' OR length(sha256_hash)=64 AND sha256_hash IS NOT NULL"
        ),
        sa.CheckConstraint("file_size_bytes > 0"),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "uploaded_by_user_id"],
            ["users.organization_id", "users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
        sa.UniqueConstraint("r2_key"),
    )
    op.create_index(
        op.f("ix_project_files_organization_id"),
        "project_files",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_project_files_project_id"),
        "project_files",
        ["project_id"],
        unique=False,
    )
    op.create_table(
        "qa_signoffs",
        sa.Column("qa_engineer_user_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("qa_engineer_name_snapshot", sa.Text(), nullable=False),
        sa.Column("calibration_reference_grid", sa.Text(), nullable=False),
        sa.Column("checklist_json", sa.JSON(), nullable=False),
        sa.Column("final_notes", sa.Text(), nullable=False),
        sa.Column("signed_off_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.CheckConstraint("length(trim(calibration_reference_grid))>0"),
        sa.CheckConstraint("length(trim(qa_engineer_name_snapshot))>0"),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "qa_engineer_user_id"],
            ["users.organization_id", "users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
        sa.UniqueConstraint("project_id"),
    )
    op.create_index(
        op.f("ix_qa_signoffs_organization_id"),
        "qa_signoffs",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_qa_signoffs_project_id"), "qa_signoffs", ["project_id"], unique=False
    )
    op.create_table(
        "drawing_sheets",
        sa.Column("source_file_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("r2_single_page_key", sa.Text(), nullable=False),
        sa.Column("r2_thumbnail_key", sa.Text(), nullable=False),
        sa.Column("r2_titleblock_crop_key", sa.Text(), nullable=False),
        sa.Column("vertical_crop_key", sa.Text(), nullable=True),
        sa.Column(
            "pdf_type",
            sa.Enum(
                "VECTOR", "RASTER", "HYBRID", native_enum=False, create_constraint=True
            ),
            nullable=False,
        ),
        sa.Column("sheet_number", sa.Text(), nullable=False),
        sa.Column("sheet_title", sa.Text(), nullable=False),
        sa.Column("discipline", sa.Text(), nullable=False),
        sa.Column("printed_scale", sa.Text(), nullable=False),
        sa.Column("revision_date", sa.Text(), nullable=True),
        sa.Column("is_relevant_to_trade", sa.Boolean(), nullable=False),
        sa.Column("scale_verified_by_qa", sa.Boolean(), nullable=False),
        sa.Column("qa_calibration_note", sa.Text(), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id", "source_file_id"],
            [
                "project_files.organization_id",
                "project_files.project_id",
                "project_files.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
        sa.UniqueConstraint("source_file_id", "page_number"),
    )
    op.create_index(
        op.f("ix_drawing_sheets_organization_id"),
        "drawing_sheets",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_drawing_sheets_project_id"),
        "drawing_sheets",
        ["project_id"],
        unique=False,
    )
    op.create_table(
        "risk_log_items",
        sa.Column(
            "item_type",
            sa.Enum(
                "SPEC_REQUIREMENT",
                "ADDENDUM_CHANGE",
                "SPEC_DRAWING_CONFLICT",
                "DIV01_TRAP",
                "SCOPE_GAP_EXCLUSION",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "severity",
            sa.Enum(
                "CRITICAL",
                "HIGH",
                "MEDIUM",
                "INFO",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("cost_impact_note", sa.Text(), nullable=False),
        sa.Column("suggested_rfi", sa.Text(), nullable=False),
        sa.Column("source_doc_name", sa.Text(), nullable=False),
        sa.Column("source_file_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("source_ref", sa.Text(), nullable=False),
        sa.Column("source_page_number", sa.Integer(), nullable=False),
        sa.Column("verbatim_quote", sa.Text(), nullable=False),
        sa.Column("citation_verified", sa.Boolean(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=False),
        sa.Column(
            "qa_status",
            sa.Enum(
                "PENDING",
                "APPROVED",
                "EDITED",
                "DISMISSED",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("qa_edited_by_user_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.CheckConstraint("qa_status != 'APPROVED' OR citation_verified"),
        sa.CheckConstraint("source_page_number > 0"),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id", "source_file_id"],
            [
                "project_files.organization_id",
                "project_files.project_id",
                "project_files.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "qa_edited_by_user_id"],
            ["users.organization_id", "users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
    )
    op.create_index(
        op.f("ix_risk_log_items_organization_id"),
        "risk_log_items",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_risk_log_items_project_id"),
        "risk_log_items",
        ["project_id"],
        unique=False,
    )
    op.create_table(
        "takeoff_line_items",
        sa.Column("source_import_file_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("sheet_number", sa.Text(), nullable=False),
        sa.Column("bluebeam_label", sa.Text(), nullable=False),
        sa.Column("canonical_code", sa.Text(), nullable=False),
        sa.Column("csi_division", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("element_type", sa.Text(), nullable=False),
        sa.Column("raw_imperial_inputs_json", sa.JSON(), nullable=False),
        sa.Column("computed_cy", sa.Numeric(), nullable=True),
        sa.Column("computed_sf", sa.Numeric(), nullable=True),
        sa.Column("computed_sfca", sa.Numeric(), nullable=True),
        sa.Column("computed_lf", sa.Numeric(), nullable=True),
        sa.Column("computed_rebar_lbs", sa.Numeric(), nullable=True),
        sa.Column("computed_count", sa.Integer(), nullable=True),
        sa.Column("waste_factor_pct", sa.Numeric(), nullable=False),
        sa.Column("anomaly_flags_json", sa.JSON(), nullable=False),
        sa.Column("qa_verified", sa.Boolean(), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id", "source_import_file_id"],
            [
                "project_files.organization_id",
                "project_files.project_id",
                "project_files.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
    )
    op.create_index(
        op.f("ix_takeoff_line_items_organization_id"),
        "takeoff_line_items",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_takeoff_line_items_project_id"),
        "takeoff_line_items",
        ["project_id"],
        unique=False,
    )
    op.create_table(
        "extracted_schedules",
        sa.Column("drawing_sheet_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column(
            "schedule_type",
            sa.Enum(
                "FOOTING",
                "PIER_COLUMN",
                "WALL",
                "SLAB",
                "GRADE_BEAM",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("r2_crop_key", sa.Text(), nullable=False),
        sa.Column("rows_json", sa.JSON(), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("qa_verified", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id", "drawing_sheet_id"],
            [
                "drawing_sheets.organization_id",
                "drawing_sheets.project_id",
                "drawing_sheets.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
    )
    op.create_index(
        op.f("ix_extracted_schedules_organization_id"),
        "extracted_schedules",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_extracted_schedules_project_id"),
        "extracted_schedules",
        ["project_id"],
        unique=False,
    )
    op.create_table(
        "spec_parameters",
        sa.Column("risk_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("source_file_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("csi_section", sa.Text(), nullable=False),
        sa.Column("parameter_key", sa.Text(), nullable=False),
        sa.Column("extracted_value", sa.Text(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("verbatim_quote", sa.Text(), nullable=False),
        sa.Column("citation_verified", sa.Boolean(), nullable=False),
        sa.Column(
            "qa_status",
            sa.Enum(
                "PENDING",
                "APPROVED",
                "EDITED",
                "DISMISSED",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("project_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id", "risk_id"],
            [
                "risk_log_items.organization_id",
                "risk_log_items.project_id",
                "risk_log_items.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id", "source_file_id"],
            [
                "project_files.organization_id",
                "project_files.project_id",
                "project_files.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "project_id", "id"),
    )
    op.create_index(
        op.f("ix_spec_parameters_organization_id"),
        "spec_parameters",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_spec_parameters_project_id"),
        "spec_parameters",
        ["project_id"],
        unique=False,
    )
    for table in [
        "users",
        "client_templates",
        "projects",
        "project_files",
        "processing_jobs",
        "drawing_sheets",
        "spec_parameters",
        "risk_log_items",
        "extracted_schedules",
        "takeoff_line_items",
        "qa_signoffs",
        "audit_events",
        "notification_outbox",
    ]:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant ON {table} USING (organization_id = nullif(current_setting('cm.organization', true),'')::uuid)"
        )
    op.execute(
        "ALTER TABLE qa_signoffs ADD CONSTRAINT all_eight CHECK (checklist_json::jsonb = '[true,true,true,true,true,true,true,true]'::jsonb)"
    )


def downgrade():
    op.drop_index(op.f("ix_spec_parameters_project_id"), table_name="spec_parameters")
    op.drop_index(
        op.f("ix_spec_parameters_organization_id"), table_name="spec_parameters"
    )
    op.drop_table("spec_parameters")
    op.drop_index(
        op.f("ix_extracted_schedules_project_id"), table_name="extracted_schedules"
    )
    op.drop_index(
        op.f("ix_extracted_schedules_organization_id"), table_name="extracted_schedules"
    )
    op.drop_table("extracted_schedules")
    op.drop_index(
        op.f("ix_takeoff_line_items_project_id"), table_name="takeoff_line_items"
    )
    op.drop_index(
        op.f("ix_takeoff_line_items_organization_id"), table_name="takeoff_line_items"
    )
    op.drop_table("takeoff_line_items")
    op.drop_index(op.f("ix_risk_log_items_project_id"), table_name="risk_log_items")
    op.drop_index(
        op.f("ix_risk_log_items_organization_id"), table_name="risk_log_items"
    )
    op.drop_table("risk_log_items")
    op.drop_index(op.f("ix_drawing_sheets_project_id"), table_name="drawing_sheets")
    op.drop_index(
        op.f("ix_drawing_sheets_organization_id"), table_name="drawing_sheets"
    )
    op.drop_table("drawing_sheets")
    op.drop_index(op.f("ix_qa_signoffs_project_id"), table_name="qa_signoffs")
    op.drop_index(op.f("ix_qa_signoffs_organization_id"), table_name="qa_signoffs")
    op.drop_table("qa_signoffs")
    op.drop_index(op.f("ix_project_files_project_id"), table_name="project_files")
    op.drop_index(op.f("ix_project_files_organization_id"), table_name="project_files")
    op.drop_table("project_files")
    op.drop_index(op.f("ix_processing_jobs_project_id"), table_name="processing_jobs")
    op.drop_index(
        op.f("ix_processing_jobs_organization_id"), table_name="processing_jobs"
    )
    op.drop_table("processing_jobs")
    op.drop_index(op.f("ix_audit_events_project_id"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_organization_id"), table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index(op.f("ix_projects_organization_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_bid_due_at"), table_name="projects")
    op.drop_table("projects")
    op.drop_index(op.f("ix_users_organization_id"), table_name="users")
    op.drop_table("users")
    op.drop_index(
        op.f("ix_notification_outbox_organization_id"), table_name="notification_outbox"
    )
    op.drop_table("notification_outbox")
    op.drop_index(
        op.f("ix_client_templates_organization_id"), table_name="client_templates"
    )
    op.drop_table("client_templates")
    op.drop_table("organizations")
