from fastapi import APIRouter, Depends, HTTPException
from app import schemas, auth_utils
from app.dsl_parser import DSLParser

router = APIRouter()

@router.post(
    "/fraud-rules/validate",
    response_model=schemas.DSLValidateResponse,
    summary="Валидация DSL выражения"
)
async def validate_dsl(
    request: schemas.DSLValidateRequest,
    current_user: dict = Depends(auth_utils.get_current_admin)
):
    parser = DSLParser(max_ast_nodes=100)
    for tier in [4, 3, 2, 1]:
        try:
            result = parser.parse(request.dsl_expression, supported_tier=tier)
            if result["isValid"]:
                return {
                    "isValid": True,
                    "normalizedExpression": result["normalizedExpression"],
                    "errors": []
                }
        except Exception:
            continue
    return {
        "isValid": False,
        "normalizedExpression": None,
        "errors": [{
            "code": "DSL_PARSE_ERROR",  
            "message": "Некорректное выражение",
            "position": 0,
            "near": ""  
        }]
    }
def _detect_required_tier(self, expression: str) -> int:
    if "NOT" in expression.upper() or "(" in expression:
        return 4
    elif "AND" in expression.upper() or "OR" in expression.upper():
        return 3
    elif "'" in expression:
        return 2
    else:
        return 1
