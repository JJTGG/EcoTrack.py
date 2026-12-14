"""Create immutable factor dataset and factor catalog tables.

Revision ID: 0001_factor_catalog
Revises:
Create Date: 2026-12-14
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0001_factor_catalog"
down_revision = None
branch_labels = None
depends_on = None


json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "factor_datasets",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("dataset_key", sa.String(length=120), nullable=False),
        sa.Column("version", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("publisher", sa.String(length=240), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("published_on", sa.Date(), nullable=True),
        sa.Column("retrieved_on", sa.Date(), nullable=False),
        sa.Column("license_id", sa.String(length=120), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("redistribution_approved", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("methodology", sa.Text(), nullable=False),
        sa.Column("notes", json_type, nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'reviewed', 'approved', 'retired')",
            name="ck_factor_dataset_status",
        ),
        sa.CheckConstraint(
            "status <> 'approved' OR redistribution_approved = true",
            name="ck_factor_dataset_approved_license",
        ),
        sa.CheckConstraint(
            "length(content_sha256) = 64",
            name="ck_factor_dataset_digest_length",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "dataset_key",
            "version",
            name="uq_factor_dataset_version",
        ),
    )

    op.create_table(
        "emission_factors",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("factor_id", sa.String(length=160), nullable=False),
        sa.Column("dataset_record_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("activity_key", sa.String(length=120), nullable=False),
        sa.Column("value", sa.Numeric(), nullable=False),
        sa.Column("input_unit", sa.String(length=80), nullable=False),
        sa.Column("output_unit", sa.String(length=80), nullable=False),
        sa.Column("geography", sa.String(length=120), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_until", sa.Date(), nullable=True),
        sa.Column("scope", sa.String(length=120), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("source_title", sa.String(length=240), nullable=False),
        sa.Column("source_publisher", sa.String(length=240), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_published_on", sa.Date(), nullable=True),
        sa.Column("retrieved_on", sa.Date(), nullable=False),
        sa.Column("license_id", sa.String(length=120), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("redistribution_approved", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("gwp_basis", sa.String(length=120), nullable=True),
        sa.Column("uncertainty_percent", sa.Numeric(), nullable=True),
        sa.Column("assumptions", json_type, nullable=False),
        sa.CheckConstraint(
            "value >= 0",
            name="ck_emission_factor_non_negative",
        ),
        sa.CheckConstraint(
            "uncertainty_percent IS NULL OR uncertainty_percent >= 0",
            name="ck_emission_factor_uncertainty_non_negative",
        ),
        sa.CheckConstraint(
            "effective_until IS NULL OR effective_until > effective_from",
            name="ck_emission_factor_effective_range",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'reviewed', 'approved', 'retired')",
            name="ck_emission_factor_status",
        ),
        sa.CheckConstraint(
            "status <> 'approved' OR redistribution_approved = true",
            name="ck_emission_factor_approved_license",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_record_id"],
            ["factor_datasets.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "dataset_record_id", "factor_id", name="uq_dataset_factor_key"
        ),
    )
    op.create_index(
        "ix_emission_factors_dataset_record_id",
        "emission_factors",
        ["dataset_record_id"],
    )
    op.create_index(
        "ix_emission_factor_lookup",
        "emission_factors",
        ["category", "activity_key", "geography", "status"],
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE FUNCTION ecotrack_reject_published_factor_mutation()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $$
            DECLARE parent_status text;
            BEGIN
                SELECT status INTO parent_status
                FROM factor_datasets
                WHERE id = OLD.dataset_record_id;
                IF OLD.status IN ('approved', 'retired')
                   OR parent_status IN ('approved', 'retired') THEN
                    RAISE EXCEPTION
                        'Published factor records are immutable; create a new dataset version';
                END IF;
                IF TG_OP = 'DELETE' THEN
                    RETURN OLD;
                END IF;
                RETURN NEW;
            END;
            $$;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_immutable_emission_factor
            BEFORE UPDATE OR DELETE ON emission_factors
            FOR EACH ROW
            EXECUTE FUNCTION ecotrack_reject_published_factor_mutation();
            """
        )
        op.execute(
            """
            CREATE FUNCTION ecotrack_validate_dataset_approval()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $
            BEGIN
                IF NEW.status = 'approved' AND OLD.status <> 'approved' THEN
                    IF NEW.redistribution_approved IS NOT TRUE THEN
                        RAISE EXCEPTION
                            'Dataset approval requires redistribution permission';
                    END IF;
                    IF NOT EXISTS (
                        SELECT 1 FROM emission_factors
                        WHERE dataset_record_id = NEW.id
                    ) THEN
                        RAISE EXCEPTION
                            'An approved dataset must contain at least one factor';
                    END IF;
                    IF EXISTS (
                        SELECT 1 FROM emission_factors
                        WHERE dataset_record_id = NEW.id
                          AND (status <> 'approved' OR redistribution_approved IS NOT TRUE)
                    ) THEN
                        RAISE EXCEPTION
                            'Every factor in an approved dataset must be approved and redistributable';
                    END IF;
                END IF;
                RETURN NEW;
            END;
            $;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_validate_factor_dataset_approval
            BEFORE UPDATE OF status ON factor_datasets
            FOR EACH ROW
            EXECUTE FUNCTION ecotrack_validate_dataset_approval();
            """
        )
        op.execute(
            """
            CREATE FUNCTION ecotrack_reject_published_dataset_mutation()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $$
            BEGIN
                IF OLD.status IN ('approved', 'retired') THEN
                    RAISE EXCEPTION
                        'Published dataset versions are immutable; create a new version';
                END IF;
                IF TG_OP = 'DELETE' THEN
                    RETURN OLD;
                END IF;
                RETURN NEW;
            END;
            $$;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_immutable_factor_dataset
            BEFORE UPDATE OR DELETE ON factor_datasets
            FOR EACH ROW
            EXECUTE FUNCTION ecotrack_reject_published_dataset_mutation();
            """
        )
        op.execute(
            """
            CREATE FUNCTION ecotrack_reject_factor_insert_into_published_dataset()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $$
            DECLARE dataset_status text;
            BEGIN
                SELECT status INTO dataset_status
                FROM factor_datasets
                WHERE id = NEW.dataset_record_id;
                IF dataset_status IN ('approved', 'retired') THEN
                    RAISE EXCEPTION
                        'Cannot add factors to a published dataset version';
                END IF;
                RETURN NEW;
            END;
            $$;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_no_factor_insert_into_published_dataset
            BEFORE INSERT ON emission_factors
            FOR EACH ROW
            EXECUTE FUNCTION ecotrack_reject_factor_insert_into_published_dataset();
            """
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS trg_validate_factor_dataset_approval "
            "ON factor_datasets"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS ecotrack_validate_dataset_approval()"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_no_factor_insert_into_published_dataset "
            "ON emission_factors"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS "
            "ecotrack_reject_factor_insert_into_published_dataset()"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_immutable_factor_dataset ON factor_datasets"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS ecotrack_reject_published_dataset_mutation()"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_immutable_emission_factor ON emission_factors"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS ecotrack_reject_published_factor_mutation()"
        )
    op.drop_index("ix_emission_factor_lookup", table_name="emission_factors")
    op.drop_index(
        "ix_emission_factors_dataset_record_id",
        table_name="emission_factors",
    )
    op.drop_table("emission_factors")
    op.drop_table("factor_datasets")
