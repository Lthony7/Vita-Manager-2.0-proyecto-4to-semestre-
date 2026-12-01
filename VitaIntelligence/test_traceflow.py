"""Validación de integración con TraceFlow - Token Validation."""

from core.security import TraceFlowTokenValidator, TokenData

print("=" * 60)
print("VALIDACIÓN DE INTEGRACIÓN TRACEFLOW - VITA INTELLIGENCE")
print("=" * 60)

# Test 1: Estructura de la clase
print("\n[1] Estructura de clase TraceFlowTokenValidator")
print(f"   - Método decode_token: {hasattr(TraceFlowTokenValidator, 'decode_token')}")
print(f"   - Método validate_company_access: {hasattr(TraceFlowTokenValidator, 'validate_company_access')}")
print(f"   - Método has_permission: {hasattr(TraceFlowTokenValidator, 'has_permission')}")
print(f"   - Método validate_token_header: {hasattr(TraceFlowTokenValidator, 'validate_token_header')}")

# Test 2: TokenData fields
print("\n[2] Estructura TokenData")
td = TokenData(
    user_id="user-123",
    membership_id="mem-456",
    company_id="comp-789",
    role="admin",
    permissions=["reports:read", "sales:write", "inventory:read"],
    exp=9999999999
)
print(f"   - user_id: {td.user_id}")
print(f"   - membership_id: {td.membership_id}")
print(f"   - company_id: {td.company_id}")
print(f"   - role: {td.role}")
print(f"   - permissions: {td.permissions}")
print(f"   - exp: {td.exp}")

# Test 3: has_permission
print("\n[3] has_permission - Testing module permissions")
permissions_to_test = [
    ("reports:read", True),
    ("sales:write", True),
    ("inventory:read", True),
    ("clients:read", False),  # Expected to be False in this test
    ("finance:read", False),
    ("forecast:read", False),
    ("automation:execute", False),
]
for perm, expected in permissions_to_test:
    result = TraceFlowTokenValidator.has_permission(td, perm)
    status = "✓" if result == expected else "✗"
    print(f"   - {perm}: {result} (expected {expected}) {status}")

# Test 4: validate_token_header
print("\n[4] validate_token_header")
# Token inválido
result1 = TraceFlowTokenValidator.validate_token_header("Bearer invalid-token")
print(f"   - Token inválido: {result1 is None} (should be True)")

# Formato incorrecto
result2 = TraceFlowTokenValidator.validate_token_header("InvalidFormat")
print(f"   - Formato incorrecto: {result2 is None} (should be True)")

# Sin header
result3 = TraceFlowTokenValidator.validate_token_header(None)
print(f"   - None: {result3 is None} (should be True)")

# Test 5: company access validation
print("\n[5] validate_company_access")
result = TraceFlowTokenValidator.validate_company_access(td, ["comp-789", "comp-001"])
print(f"   - Empresa autorizada: {result} (should be True)")

result2 = TraceFlowTokenValidator.validate_company_access(td, ["comp-999"])
print(f"   - Empresa no autorizada: {not result2} (should be True)")

print("\n" + "=" * 60)
print("VALIDACIÓN COMPLETADA")
print("=" * 60)