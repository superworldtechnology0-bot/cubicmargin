"""The SQL schema and tenant-bound references for the managed service."""

from datetime import datetime, timezone
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, declared_attr


def now():
    return datetime.now(timezone.utc)


def ident():
    return str(uuid4())


UUID = sa.Uuid(as_uuid=False)


def col(t=sa.Text, **kw):
    return sa.Column(t, nullable=False, **kw)


def stamp():
    return col(sa.DateTime(timezone=True), default=now)


def optional(t=sa.Text):
    return sa.Column(t)


def flag():
    return col(sa.Boolean, default=False)


def obj():
    return col(sa.JSON, default=dict)


def choice(values):
    return col(
        sa.Enum(
            *values.split(),
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
        )
    )


def ref(name, table):
    return sa.ForeignKeyConstraint(
        ["organization_id", name], [table + ".organization_id", table + ".id"]
    )


def own():
    return sa.UniqueConstraint("organization_id", "id")


class Base(DeclarativeBase):
    __abstract__ = True
    id = sa.Column(UUID, primary_key=True, default=ident)


class Organization(Base):
    __tablename__ = "organizations"
    name = col()
    slug = col(unique=True)
    us_timezone = col()
    created_at = stamp()


class Tenant(Base):
    __abstract__ = True
    organization_id = sa.Column(
        UUID, sa.ForeignKey("organizations.id"), nullable=False, index=True
    )


class User(Tenant):
    __tablename__ = "users"
    __table_args__ = (own(),)
    email = col(unique=True)
    password_hash = col()
    full_name = col()
    role = choice("CLIENT_USER QA_ENGINEER ADMIN")
    is_active = col(sa.Boolean, default=True)
    created_at = stamp()


class Template(Tenant):
    __tablename__ = "client_templates"
    __table_args__ = (own(),)
    name = col()
    trade_code = col(default="DIV_03_CONCRETE")
    r2_file_key = col(unique=True)
    mapping_config_json = obj()
    created_at = stamp()


class Project(Tenant):
    __tablename__ = "projects"
    __table_args__ = (
        own(),
        ref("client_template_id", "client_templates"),
        ref("assigned_qa_user_id", "users"),
        ref("owner_id", "users"),
        sa.CheckConstraint("expected_files BETWEEN 2 AND 100"),
    )
    title = col()
    project_location = col()
    gc_name = col()
    trade_code = col(default="DIV_03_CONCRETE")
    bid_due_at = col(sa.DateTime(timezone=True), index=True)
    client_template_id = col(UUID)
    status = choice(
        "INTAKE PROCESSING_AI AI_READY_FOR_QA IN_QA_MEASUREMENT QA_VERIFICATION DELIVERED"
    )
    assigned_qa_user_id = optional(UUID)
    client_notes = col(default="")
    owner_id = col(UUID)
    created_at = stamp()
    updated_at = col(sa.DateTime(timezone=True), default=now, onupdate=now)
    zone = col()
    expected_files = col(sa.Integer)
    revision = col(sa.Integer, default=1)
    review_notes = col(default="")
    rollup_json = obj()
    shadow_intake = obj()
    executive_access = obj()
    quantity_history = obj()
    formula_verified = flag()
    progress = col(sa.Integer, default=0)
    error_message = optional()


class Child(Tenant):
    __abstract__ = True
    project_id = col(UUID, index=True)

    @declared_attr.directive
    def __table_args__(cls):
        return (
            ref("project_id", "projects"),
            sa.UniqueConstraint("organization_id", "project_id", "id"),
            *cls.extra(),
        )

    @classmethod
    def extra(cls):
        return ()


def linked(key, table="project_files"):
    return sa.ForeignKeyConstraint(
        ["organization_id", "project_id", key],
        [table + ".organization_id", table + ".project_id", table + ".id"],
    )


class ProjectFile(Child):
    __tablename__ = "project_files"

    @classmethod
    def extra(cls):
        return (
            ref("uploaded_by_user_id", "users"),
            sa.CheckConstraint("file_size_bytes > 0"),
            sa.CheckConstraint(
                "upload_status != 'UPLOADED' OR length(sha256_hash)=64 AND sha256_hash IS NOT NULL"
            ),
        )

    file_category = choice(
        "DRAWINGS SPEC_BOOK ADDENDUM QA_MARKED_PDF BLUEBEAM_CSV BLUEBEAM_XFDF FINAL_EXCEL FINAL_RISK_PDF FINAL_ZIP CLIENT_TEMPLATE"
    )
    upload_status = choice("PENDING_UPLOAD UPLOADED FAILED")
    revision_label = col(default="")
    original_filename = col()
    r2_key = col(unique=True)
    file_size_bytes = col(sa.BigInteger)
    page_count = optional(sa.Integer)
    sha256_hash = optional(sa.String(64))
    uploaded_by_user_id = col(UUID)
    created_at = stamp()
    current = flag()
    content_type = col()
    pages_key = optional()


class Job(Child):
    __tablename__ = "processing_jobs"
    job_type = choice(
        "SPLIT_INDEX SPEC_AUDIT ADDENDUM_DIFF SCHEDULE_EXTRACT COMPILE_DELIVERABLES"
    )
    status = choice("QUEUED RUNNING SUCCEEDED FAILED")
    progress_pct = col(sa.Integer, default=0)
    metrics_json = obj()
    error_message = optional()
    started_at = optional(sa.DateTime(timezone=True))
    completed_at = optional(sa.DateTime(timezone=True))
    created_at = stamp()


class Sheet(Child):
    __tablename__ = "drawing_sheets"

    @classmethod
    def extra(cls):
        return (
            linked("source_file_id"),
            sa.UniqueConstraint("source_file_id", "page_number"),
        )

    source_file_id = col(UUID)
    page_number = col(sa.Integer)
    r2_single_page_key = col()
    r2_thumbnail_key = col()
    r2_titleblock_crop_key = col()
    vertical_crop_key = optional()
    pdf_type = choice("VECTOR RASTER HYBRID")
    sheet_number = col()
    sheet_title = col()
    discipline = col()
    printed_scale = col()
    revision_date = optional()
    is_relevant_to_trade = col(sa.Boolean, default=True)
    scale_verified_by_qa = flag()
    qa_calibration_note = col(default="")
    confidence_score = col(sa.Numeric(5, 4))


class Parameter(Child):
    __tablename__ = "spec_parameters"

    @classmethod
    def extra(cls):
        return (linked("source_file_id"), linked("risk_id", "risk_log_items"))

    risk_id = col(UUID)
    source_file_id = col(UUID)
    csi_section = col()
    parameter_key = col()
    extracted_value = col()
    page_number = col(sa.Integer)
    verbatim_quote = col()
    citation_verified = flag()
    qa_status = choice("PENDING APPROVED EDITED DISMISSED")


class RiskItem(Child):
    __tablename__ = "risk_log_items"

    @classmethod
    def extra(cls):
        return (
            linked("source_file_id"),
            ref("qa_edited_by_user_id", "users"),
            sa.CheckConstraint("qa_status != 'APPROVED' OR citation_verified"),
            sa.CheckConstraint("source_page_number > 0"),
        )

    item_type = choice(
        "SPEC_REQUIREMENT ADDENDUM_CHANGE SPEC_DRAWING_CONFLICT DIV01_TRAP SCOPE_GAP_EXCLUSION"
    )
    severity = choice("CRITICAL HIGH MEDIUM INFO")
    title = col()
    description = col()
    cost_impact_note = col()
    qualification = col(default="")
    suggested_rfi = col()
    source_doc_name = col()
    source_file_id = col(UUID)
    source_ref = col()
    source_page_number = col(sa.Integer)
    verbatim_quote = col()
    citation_verified = flag()
    citations = col(sa.JSON)
    qa_status = choice("PENDING APPROVED EDITED DISMISSED")
    qa_edited_by_user_id = optional(UUID)
    created_at = stamp()


class Schedule(Child):
    __tablename__ = "extracted_schedules"

    @classmethod
    def extra(cls):
        return (linked("drawing_sheet_id", "drawing_sheets"),)

    drawing_sheet_id = col(UUID)
    schedule_type = choice("FOOTING PIER_COLUMN WALL SLAB GRADE_BEAM")
    r2_crop_key = col()
    rows_json = col(sa.JSON)
    confidence_score = col(sa.Numeric(5, 4))
    qa_verified = flag()
    created_at = stamp()


class Line(Child):
    __tablename__ = "takeoff_line_items"

    @classmethod
    def extra(cls):
        return (linked("source_import_file_id"),)

    source_import_file_id = col(UUID)
    sheet_number = col()
    bluebeam_label = col()
    canonical_code = col()
    csi_division = col()
    description = col()
    element_type = col()
    raw_imperial_inputs_json = obj()
    computed_cy = optional(sa.Numeric)
    computed_sf = optional(sa.Numeric)
    computed_sfca = optional(sa.Numeric)
    computed_lf = optional(sa.Numeric)
    computed_rebar_lbs = optional(sa.Numeric)
    computed_count = optional(sa.Integer)
    waste_factor_pct = col(sa.Numeric)
    anomaly_flags_json = col(sa.JSON, default=list)
    qa_verified = flag()


class Signoff(Child):
    __tablename__ = "qa_signoffs"

    @classmethod
    def extra(cls):
        return (
            sa.UniqueConstraint("project_id"),
            ref("qa_engineer_user_id", "users"),
            sa.CheckConstraint("length(trim(calibration_reference_grid))>0"),
            sa.CheckConstraint("length(trim(qa_engineer_name_snapshot))>0"),
        )

    qa_engineer_user_id = col(UUID)
    qa_engineer_name_snapshot = col()
    calibration_reference_grid = col()
    checklist_json = col(sa.JSON)
    final_notes = col(default="")
    signed_off_at = stamp()


class Event(Child):
    __tablename__ = "audit_events"

    @classmethod
    def extra(cls):
        return (ref("actor_user_id", "users"),)

    actor_user_id = optional(UUID)
    action = col()
    metadata_json = obj()
    created_at = stamp()


class Mail(Tenant):
    __tablename__ = "notification_outbox"
    recipient = col()
    subject = col()
    body = col()
    link = col()
    attempts = col(sa.Integer, default=0)
    created_at = stamp()
    sent_at = optional(sa.DateTime(timezone=True))
