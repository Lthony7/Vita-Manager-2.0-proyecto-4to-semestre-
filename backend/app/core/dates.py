from datetime import UTC, datetime

from fastapi import HTTPException


def utc_date_range(
    start: datetime | None, end: datetime | None
) -> tuple[datetime | None, datetime | None]:
    if any(value is not None and value.utcoffset() is None for value in (start, end)):
        raise HTTPException(
            422,
            detail={
                "code": "timezone_required",
                "message": "Indica la zona horaria en las fechas.",
            },
        )
    start = start.astimezone(UTC) if start else None
    end = end.astimezone(UTC) if end else None
    if start and end and start > end:
        raise HTTPException(
            422, detail={"code": "invalid_dates", "message": "Revisa el intervalo de fechas."}
        )
    return start, end
