from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

# Keep API quantities numeric for existing clients; all calculations use Decimal in Python/SQL.
Quantity = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
