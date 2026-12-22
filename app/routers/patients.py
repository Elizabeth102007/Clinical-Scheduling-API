
"""Patient endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.database import get_db
from app.middleware.request_logging import get_request_id
from app.models import Patient
from app.schemas import PatientCreate, PatientRead, PatientUpdate


logger = logging.getLogger(__name__)

router = APIRouter()

AsyncSessionDep = Annotated[AsyncSession, Depends(get_db)]


@router.post(
    "/",
    response_model=PatientRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_patient(
    session: AsyncSessionDep,
    patientcreate: PatientCreate,
):
    """Create a patient record."""

    db_patient = Patient.model_validate(patientcreate)

    session.add(db_patient)
    await session.commit()
    await session.refresh(db_patient)

    # Log the successful operation without recording patient details.
    logger.info(
        "Patient created",
        extra={
            "event": "patient_created",
            "request_id": get_request_id(),
        },
    )

    return db_patient


@router.get(
    "/",
    response_model=list[PatientRead],
    status_code=status.HTTP_200_OK,
)
async def get_patients(
    session: AsyncSessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
):
    """Retrieve a paginated list of patients."""

    statement = (
        select(Patient)
        .order_by(Patient.id)
        .offset(offset)
        .limit(limit)
    )

    result = await session.exec(statement)
    patients = result.all()

    return patients


@router.get(
    "/{patient_id}",
    response_model=PatientRead,
    status_code=status.HTTP_200_OK,
)
async def get_a_patient(
    session: AsyncSessionDep,
    patient_id: int,
):
    """Retrieve a patient by ID."""

    patient = await session.get(Patient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    return patient


@router.patch(
    "/{patient_id}",
    response_model=PatientRead,
    status_code=status.HTTP_200_OK,
)
async def update_patient(
    session: AsyncSessionDep,
    patient_update: PatientUpdate,
    patient_id: int,
):
    """Update an existing patient record."""

    db_patient = await session.get(Patient, patient_id)

    if not db_patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    update_data = patient_update.model_dump(exclude_unset=True)

    db_patient.sqlmodel_update(update_data)

    session.add(db_patient)
    await session.commit()
    await session.refresh(db_patient)

    # Record the successful update, not the submitted field values.
    logger.info(
        "Patient updated",
        extra={
            "event": "patient_updated",
            "request_id": get_request_id(),
        },
    )

    return db_patient


@router.delete(
    "/{patient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_patient(
    patient_id: int,
    session: AsyncSessionDep,
):
    """Delete an existing patient record."""

    patient = await session.get(Patient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    await session.delete(patient)
    await session.commit()

    logger.info(
        "Patient deleted",
        extra={
            "event": "patient_deleted",
            "request_id": get_request_id(),
        },
    )

    return None
