import pytest
from pydantic import ValidationError

from app.modules.clients.schemas import ClientCreate


@pytest.mark.parametrize(
    ("document_type", "document_number"),
    [
        (None, None),
        ("cedula", "0912345678"),
        ("ruc", "1791234567001"),
        ("passport", "AB-123456"),
        ("other", "ID-789"),
    ],
)
def test_supported_client_identifications(document_type, document_number) -> None:
    record = ClientCreate.model_validate(
        {
            "full_name": "Cliente Ejemplo",
            "document_type": document_type,
            "document_number": document_number,
        }
    )
    assert record.document_type == document_type
    assert record.document_number == document_number


@pytest.mark.parametrize(
    ("document_type", "document_number"),
    [
        (None, "0912345678"),
        ("passport", None),
        ("cedula", "AB123"),
        ("ruc", "0912345678"),
        ("unknown", "123"),
    ],
)
def test_incomplete_or_invalid_client_identification_is_rejected(
    document_type, document_number
) -> None:
    with pytest.raises(ValidationError):
        ClientCreate.model_validate(
            {
                "full_name": "Cliente Ejemplo",
                "document_type": document_type,
                "document_number": document_number,
            }
        )
