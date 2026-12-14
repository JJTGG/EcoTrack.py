# Factor catalog persistence

**Status:** Initial persistence layer and Alembic migration implemented. PostgreSQL runtime integration remains unverified in this environment.

## Scope

The first database slice persists only factor dataset manifests and factor records. It deliberately does not create users, workspaces, activities, or calculation snapshots before their ownership and authorization model is implemented.

## Technology

- SQLAlchemy 2.x synchronous ORM.
- Psycopg 3 for PostgreSQL.
- Alembic for explicit schema migrations.
- PostgreSQL JSONB for structured notes and assumptions.
- Native PostgreSQL NUMERIC for exact Decimal values.
- SQLite is supported only as an isolated test backend; a custom type stores Decimal strings there to avoid binary-float loss.

Install the optional database dependencies:

```bash
python -m pip install -e ".[database]"
```

Configure a PostgreSQL connection without committing credentials:

```bash
export ECOTRACK_DATABASE_URL='postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE'
```

Apply migrations from the repository root:

```bash
alembic upgrade head
```

The migration environment refuses to run unless `ECOTRACK_DATABASE_URL` is set. The database URL must use the Psycopg 3 driver for PostgreSQL.

## Schema

### factor_datasets

Stores one row per dataset key and version, including source, publication/retrieval dates, license, attribution, redistribution approval, review status, methodology notes, and canonical SHA-256 content digest.

A unique constraint prevents duplicate versions for the same dataset key.

### emission_factors

Stores immutable factor records belonging to a dataset-version row. Factor identifiers are unique within a dataset version, not globally, so the same logical factor key can be carried across new releases.

The schema includes exact units, geography, effective date range, scope, boundary, source, license, redistribution approval, review status, GWP basis, uncertainty, and assumptions.

### Integrity and immutability

- Foreign keys restrict deletion of a dataset while factors reference it.
- Check constraints reject negative values, invalid date ranges, unsupported statuses, and approved records without redistribution approval.
- PostgreSQL triggers prevent changes to approved/retired dataset versions and factor records.
- PostgreSQL triggers prevent adding factors to an approved/retired dataset.
- PostgreSQL approval validation requires an approved dataset to have at least one factor and requires every factor to be approved and redistributable.
- The repository inserts a dataset as draft, inserts its factor rows, and then transitions it to its requested status in the same caller-owned transaction.
- A new release is a new dataset version; existing published versions are not overwritten.

The SQLite test backend validates model/repository behavior and migration shape but does not execute the PostgreSQL-only trigger functions. Those triggers still require integration testing against a real PostgreSQL server before production use.

## Repository transaction contract

`save_factor_dataset(session, dataset)` inserts and flushes but does not commit. The caller owns commit/rollback. It never updates an existing dataset version.

`load_factor_dataset(session, dataset_id, version)` reconstructs the immutable domain object and recomputes its canonical digest. A mismatch raises `FactorDatasetIntegrityError`.

## Not yet implemented

- Production PostgreSQL connection testing and backup/restore procedures.
- Dataset approval workflow and reviewer identity/audit trail.
- User, workspace, activity, and calculation-snapshot tables.
- Persistence of calculation snapshots.
- Database-backed factor resolution service and API routes.
- Row-level security; authorization must be designed and tested before user data is persisted.
