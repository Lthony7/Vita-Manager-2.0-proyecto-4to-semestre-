"""Probar schemas de finance arreglados."""

from modules.finance.schemas import FinanceSummaryRequest
print('FinanceSummaryRequest importado OK')

# Probar con dates normales
req = FinanceSummaryRequest(
    company_id='comp-001', start_date='2024-01-01', end_date='2024-01-31',
    include_details=True, currency='USD',
)
print(f'FinanceSummaryRequest OK: {req.company_id}, {req.start_date} - {req.end_date}')

# Probar que la validación de fechas funciona (end_date >= start_date)
try:
    req_bad = FinanceSummaryRequest(
        company_id='comp-001', start_date='2024-02-01', end_date='2024-01-31',
        include_details=True, currency='USD',
    )
    print('ERROR: Debe haber fallado la validación de fechas')
except Exception as e:
    print(f'Validación de fechas correcta: {e}')

print('FinanceSummaryRequest validado OK')
PYEOF