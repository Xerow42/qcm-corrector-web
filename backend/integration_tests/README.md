# PostgreSQL Security Integration Tests

These tests verify:
- Teachers cannot overwrite QCMs owned by another teacher.
- Teachers cannot take ownership of another teacher's subject.
- Failed PostgreSQL transactions are rolled back.

## Requirements

- Python with fastapi and psycopg installed
- Docker

## Start the isolated test database

From the repository root:

docker run -d --name qcm-security-postgres -e POSTGRES_USER=qcm_test -e POSTGRES_PASSWORD=qcm_local_test_only_2026 -e POSTGRES_DB=qcm_security_test -p 127.0.0.1:55432:5432 postgres:16

## Initialize a fresh database

Run these commands from PowerShell:

Get-Content .\backend\integration_tests\security_test_schema.sql -Raw | docker exec -i qcm-security-postgres psql -v ON_ERROR_STOP=1 -U qcm_test -d qcm_security_test

Get-Content .\backend\integration_tests\seed_security_tests.sql -Raw | docker exec -i qcm-security-postgres psql -v ON_ERROR_STOP=1 -U qcm_test -d qcm_security_test

Only initialize a fresh database. The seed script is not idempotent.

## Run tests

$env:QCM_TEST_DB_PASSWORD = "qcm_local_test_only_2026"

python -m unittest discover -s .\backend\integration_tests -p "test_qcm_postgres_ownership.py" -v

Expected: 3 tests passing.

## Safety

The test connection verifies the database name and user before executing operations.

Never run these SQL files against a production database.