# Later

## Database
- Set up Alembic migrations, and commit `alembic.ini` and the `alembic/` folder.
- Index `Appointment.patient_id` and `appointment_time` through an Alembic migration.
- Alembic heads-up: the named Postgres enum (`status_enum`) is where autogenerate tends to need manual care. I believe that's true but haven't verified it for these versions.

## Scheduling rules
- Block double-booking for the same doctor and time, and reject past appointment times.
- Restrict status transitions (completed shouldn't go back to scheduled), and consider fixing status to scheduled on create.
- Test what happens when `appointment_time` arrives without a timezone. I don't know how the driver treats it.

## Validation
- Add upper bounds and non-empty checks in the schemas (age, diagnosis, reason).
- Reject negative `offset` and `limit` values.
- Reject explicit `null` for required fields in PATCH requests.

## Error handling
- Deleting a patient who has appointments: the foreign key should block it with an unhandled integrity error (500). Return 409, or use the `is_active` flag as a soft delete. A hard delete is also an option.
- Add a FastAPI exception handler for SQLAlchemy `IntegrityError`. Map by constraint type, not blanket 409: foreign key / unique -> 409, not null -> 422. Return a generic message to the client and log the database detail server-side. Unhandled errors stay 500.
- Verify how to read the SQLSTATE from the asyncpg-wrapped exception in the current SQLAlchemy/asyncpg versions before implementing.
- Test: deleting a patient that has appointments returns 409, not 500.

## Security (healthcare data)
- No per-user auth, audit trail or logging policy yet. These are covered in the authentication and logging topics.

## Cosmetic
- `delete_apppointment` (three p's), `get_a_appointment`, and the missing space in "identity{...}".