"""Probar schemas y lógica del Motor 5: Automation."""

from modules.automation.schemas import (
    AutomationTrigger,
    AvailableFlow,
    AutomationFlow,
    AutomationStatus,
    AutomationResponse,
    AutomationCapabilities,
)
print('Schemas automation OK')

# Probar AutomationTrigger
trigger = AutomationTrigger(flow_name='test_flow', company_id='comp-001', parameters={'key': 'value'})
print(f'Trigger OK: {trigger.flow_name}')

# Probar AvailableFlow
flow = AvailableFlow(id='f-1', name='Test Flow', description='Test Flow', enabled=True)
print(f'AvailableFlow OK: {flow.name}')

# Probar AutomationFlow
automation_flow = AutomationFlow(
    id='flow-1', name='Test Flow', description='Test Flow',
    trigger_type='manual', enabled=True,
    steps=[{'step': 1}], created_at=datetime.now(), created_by='admin'
)
print(f'AutomationFlow OK: {automation_flow.name}')

# Probar AutomationStatus
status = AutomationStatus(flow_id='f-1', flow_name='Test Flow', enabled=True)
print(f'AutomationStatus OK: {status.flow_name}')

# Probar AutomationResponse
response = AutomationResponse(success=True, proposal_id='prop-1', message='Test')
print(f'AutomationResponse OK: {response.message}')

# Probar AutomationCapabilities
cap = AutomationCapabilities()
print(f'AutomationCapabilities OK: scheduled={cap.scheduled_triggers}')

print('Todas las pruebas de automation schemas pasaron')
PYEOF