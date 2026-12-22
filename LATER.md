# Later

This file tracks work that is still outstanding. Items already implemented in the current codebase have been removed from the todo list.

## Database
- Add indexes for `Appointment.patient_id` and `appointment_time` through an Alembic migration.
- Review PostgreSQL enum migration behaviour when changing `status_enum`; verify the behaviour against the project's pinned SQLAlchemy, SQLModel, Alembic, and asyncpg versions before relying on assumptions.

## Scheduling rules
- Prevent double-booking for the same doctor and time, and reject past appointment times.
- Restrict status transitions (for example, prevent a completed appointment from returning to scheduled); consider setting status to scheduled on creation rather than accepting arbitrary initial states.
- Test how the database driver handles `appointment_time` values that do not include a timezone.

## Validation
- Add upper bounds and non-empty checks in the schemas where appropriate (age, diagnosis, and reason).
- Reject negative `offset` and `limit` values.
- Reject explicit `null` for required fields in PATCH requests.

## Error handling
- Deleting a patient who has appointments currently risks an unhandled database integrity error. Decide whether to return `409 Conflict` or use `is_active` as a soft-delete mechanism.
- If adding a SQLAlchemy `IntegrityError` handler, map errors by constraint type rather than returning `409` for every integrity error: foreign-key / unique conflicts may map to `409`, while not-null violations may map to `422`.
- Verify how to read SQLSTATE from the asyncpg-wrapped exception using the installed SQLAlchemy and asyncpg versions.
- Add a test confirming that deleting a patient with appointments returns the intended response rather than an unhandled `500`.

## Security and healthcare data
- Add an appropriate per-user authentication and authorization model if the API is used by multiple clinics or users. The current API-key mechanism is service-level authentication, not user identity or role-based access control.
- Define a healthcare data handling and retention policy, including access controls and operational log retention.
- Design and implement a proper audit trail for access to and changes in patient/appointment records. The current request and business-event logs are operational logs, not a substitute for a healthcare audit trail.

## Testing and quality
- Add automated tests for authentication, patient and appointment CRUD, validation, database constraints, and request/business logging.
- Add integration tests that exercise the API against PostgreSQL and verify that sensitive request data is not written to logs.

## Cosmetic
- Review endpoint/function naming for consistency (including `get_a_appointment`) and fix remaining wording or formatting issues when touching the relevant code.
