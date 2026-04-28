from typing import Any, Dict, List, Optional, Union
from enum import Enum
import re

class DSLTokenType(Enum):
    FIELD = "FIELD"
    OPERATOR = "OPERATOR"
    NUMBER = "NUMBER"
    STRING = "STRING"
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    EOF = "EOF"

class DSLToken:
    def __init__(self, type: DSLTokenType, value: Any = None, position: int = 0):
        self.type = type
        self.value = value
        self.position = position
    
    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)}, pos={self.position})"

class DSLField(Enum):
    AMOUNT = "amount"
    CURRENCY = "currency"
    MERCHANT_ID = "merchantId"
    IP_ADDRESS = "ipAddress"
    DEVICE_ID = "deviceId"
    USER_AGE = "user.age"
    USER_REGION = "user.region"

class DSLParser:
    TIER_1_FIELDS = {DSLField.AMOUNT}
    TIER_2_FIELDS = {DSLField.CURRENCY, DSLField.MERCHANT_ID, DSLField.IP_ADDRESS, DSLField.DEVICE_ID}
    TIER_5_FIELDS = {DSLField.USER_AGE, DSLField.USER_REGION}
    
    OPERATORS = {">", ">=", "<", "<=", "=", "!="}
    NUMERIC_OPERATORS = {">", ">=", "<", "<=", "=", "!="}
    STRING_OPERATORS = {"=", "!="}
    
    def __init__(self, max_ast_nodes: int = 100):
        self.max_ast_nodes = max_ast_nodes
        self.tokens = []
        self.current_token_index = 0
        self.ast_node_count = 0
    
    def tokenize(self, expression: str) -> List[DSLToken]:
        tokens = []
        i = 0
        length = len(expression)
        
        while i < length:
            if expression[i].isspace():
                i += 1
                continue
            
            if expression[i] == '(':
                tokens.append(DSLToken(DSLTokenType.LPAREN, '(', i))
                i += 1
                continue
            if expression[i] == ')':
                tokens.append(DSLToken(DSLTokenType.RPAREN, ')', i))
                i += 1
                continue
            if i + 1 < length and expression[i:i+2] in (">=", "<=", "!="):
                tokens.append(DSLToken(DSLTokenType.OPERATOR, expression[i:i+2], i))
                i += 2
                continue
            if expression[i] in (">", "<", "="):
                tokens.append(DSLToken(DSLTokenType.OPERATOR, expression[i], i))
                i += 1
                continue
            if expression[i] == "'":
                start = i
                i += 1
                string_value = ""
                while i < length and expression[i] != "'":
                    string_value += expression[i]
                    i += 1
                if i >= length:
                    raise ValueError(f"Незакрытая строка на позиции {start}")
                tokens.append(DSLToken(DSLTokenType.STRING, string_value, start))
                i += 1
                continue
            if expression[i].isdigit() or (expression[i] == '.' and i + 1 < length and expression[i+1].isdigit()):
                start = i
                number_str = ""
                while i < length and (expression[i].isdigit() or expression[i] == '.'):
                    number_str += expression[i]
                    i += 1
                try:
                    if '.' in number_str:
                        value = float(number_str)
                    else:
                        value = int(number_str)
                    tokens.append(DSLToken(DSLTokenType.NUMBER, value, start))
                except ValueError:
                    raise ValueError(f"Некорректное число '{number_str}' на позиции {start}")
                continue
            if expression[i].isalpha() or expression[i] == '_':
                start = i
                identifier = ""
                while i < length and (expression[i].isalnum() or expression[i] in ('_', '.')):
                    identifier += expression[i]
                    i += 1
                identifier_upper = identifier.upper()
                if identifier_upper == "AND":
                    tokens.append(DSLToken(DSLTokenType.AND, "AND", start))
                elif identifier_upper == "OR":
                    tokens.append(DSLToken(DSLTokenType.OR, "OR", start))
                elif identifier_upper == "NOT":
                    tokens.append(DSLToken(DSLTokenType.NOT, "NOT", start))
                else:
                    tokens.append(DSLToken(DSLTokenType.FIELD, identifier, start))
                continue
            raise ValueError(f"Неизвестный символ '{expression[i]}' на позиции {i}")
        
        tokens.append(DSLToken(DSLTokenType.EOF, None, i))
        return tokens
    
    def parse(self, expression: str, supported_tier: int = 1) -> Dict:
        self.tokens = self.tokenize(expression)
        self.current_token_index = 0
        self.ast_node_count = 0
        try:
            ast = self.parse_expression()

            if self.ast_node_count > self.max_ast_nodes:
                raise ValueError("Выражение слишком сложное (превышен лимит 100 узлов)")
            self._validate_fields_for_tier(ast, supported_tier)
            
            return {
                "isValid": True,
                "ast": ast,
                "normalizedExpression": self._normalize(ast)
            }
        except ValueError as e:
            current_token = self.current_token()
            return {
                "isValid": False,
                "error": {
                    "code": "DSL_PARSE_ERROR",
                    "message": str(e),
                    "position": current_token.position if current_token else 0,
                    "near": self._get_near_text(expression, current_token.position if current_token else 0)
                }
            }
    
    def _validate_fields_for_tier(self, ast: Dict, supported_tier: int):
        if supported_tier < 1:
            return
        
        fields = self._extract_fields(ast)
        
        for field in fields:
            try:
                dsl_field = DSLField(field)
                if supported_tier == 1 and dsl_field != DSLField.AMOUNT:
                    raise ValueError(f"Поле '{field}' не поддерживается на уровне 1. Разрешено только 'amount'")

                elif supported_tier == 2:
                    if dsl_field not in (self.TIER_1_FIELDS | self.TIER_2_FIELDS):
                        raise ValueError(f"Поле '{field}' не поддерживается на уровне 2")
                    if dsl_field in self.TIER_2_FIELDS:
                        self._validate_string_operators_for_tier_2(ast, field)
                elif 3 <= supported_tier <= 4:
                    if dsl_field not in (self.TIER_1_FIELDS | self.TIER_2_FIELDS):
                        raise ValueError(f"Поле '{field}' не поддерживается на уровне {supported_tier}")
            except ValueError:
                raise ValueError(f"Неизвестное поле DSL: '{field}'")
    
    def _validate_operators_for_tier(self, ast: Dict, supported_tier: int):
        if supported_tier < 2:
            return
        comparisons = self._extract_comparisons(ast)
        for comp in comparisons:
            field_name = comp["field"]
            operator = comp["operator"]
            value_type = comp.get("value_type", "number")
            
            try:
                dsl_field = DSLField(field_name)
                if dsl_field in self.TIER_2_FIELDS and supported_tier >= 2:
                    if operator not in self.STRING_OPERATORS:
                        raise ValueError(
                            f"Оператор '{operator}' не применим к строковому полю '{field_name}'. "
                            f"Используйте '=' или '!='"
                        )
            
            except ValueError:
                pass
    def _extract_comparisons(self, ast: Dict) -> List[Dict]:
        comparisons = []
        if ast["type"] == "comparison":
            comparisons.append(ast)
        elif ast["type"] == "binary":
            comparisons.extend(self._extract_comparisons(ast["left"]))
            comparisons.extend(self._extract_comparisons(ast["right"]))
        elif ast["type"] == "unary":
            comparisons.extend(self._extract_comparisons(ast["expression"]))
        return comparisons
    def parse_expression(self) -> Dict:
        self.ast_node_count += 1
        left = self.parse_term()
        while self.current_token().type == DSLTokenType.OR:
            op_token = self.current_token()
            self.advance()
            right = self.parse_term()
            left = {
                "type": "binary",
                "operator": "OR",
                "left": left,
                "right": right,
                "position": op_token.position
            }
            self.ast_node_count += 1
        return left
    def parse_term(self) -> Dict:
        self.ast_node_count += 1
        left = self.parse_factor() 
        while self.current_token().type == DSLTokenType.AND:
            op_token = self.current_token()
            self.advance()
            right = self.parse_factor()
            left = {
                "type": "binary",
                "operator": "AND",
                "left": left,
                "right": right,
                "position": op_token.position
            }
            self.ast_node_count += 1
        return left
    def parse_factor(self) -> Dict:
        token = self.current_token()
        if token.type == DSLTokenType.NOT:
            self.advance()
            expr = self.parse_factor()
            self.ast_node_count += 1
            return {
                "type": "unary",
                "operator": "NOT",
                "expression": expr,
                "position": token.position
            }
        if token.type == DSLTokenType.LPAREN:
            self.advance()
            expr = self.parse_expression()
            if self.current_token().type != DSLTokenType.RPAREN:
                raise ValueError("Ожидается закрывающая скобка")
            self.advance()
            return expr
        return self.parse_comparison()
    def parse_comparison(self) -> Dict:
        field_token = self.current_token()
        if field_token.type != DSLTokenType.FIELD:
            raise ValueError(f"Ожидается поле, получено {field_token.type}")
        field_name = field_token.value
        self.advance()
        op_token = self.current_token()
        if op_token.type != DSLTokenType.OPERATOR:
            raise ValueError(f"Ожидается оператор, получено {op_token.type}")
        operator = op_token.value
        self.advance()
        value_token = self.current_token()
        if value_token.type not in (DSLTokenType.NUMBER, DSLTokenType.STRING):
            raise ValueError(f"Ожидается число или строка, получено {value_token.type}")
        value = value_token.value
        value_type = "string" if value_token.type == DSLTokenType.STRING else "number"
        self.advance()
        if value_type == "string" and operator not in self.STRING_OPERATORS:
            raise ValueError(
                f"Оператор '{operator}' не применим к строковым значениям. "
                f"Используйте '=' или '!='"
            )
        self.ast_node_count += 1
        return {
            "type": "comparison",
            "field": field_name,
            "operator": operator,
            "value": value,
            "value_type": value_type,
            "position": field_token.position
        }
    def current_token(self) -> DSLToken:
        if self.current_token_index < len(self.tokens):
            return self.tokens[self.current_token_index]
        return DSLToken(DSLTokenType.EOF)
    def advance(self):
        self.current_token_index += 1
    
    def _extract_fields(self, ast: Dict) -> List[str]:
        fields = []
        if ast["type"] == "comparison":
            fields.append(ast["field"])
        elif ast["type"] == "binary":
            fields.extend(self._extract_fields(ast["left"]))
            fields.extend(self._extract_fields(ast["right"]))
        elif ast["type"] == "unary":
            fields.extend(self._extract_fields(ast["expression"]))
        return fields
    def _normalize(self, ast: Dict) -> str:
        if ast["type"] == "comparison":
            value = ast["value"]
            if isinstance(value, str):
                value = f"'{value}'"
            return f"{ast['field']} {ast['operator']} {value}"
        elif ast["type"] == "binary":
            left = self._normalize(ast["left"])
            right = self._normalize(ast["right"])
            operator = ast['operator']
            return f"{left} {operator} {right}"
        elif ast["type"] == "unary":
            expr = self._normalize(ast["expression"])
            return f"NOT {expr}"
        return ""
    def _get_near_text(self, expression: str, position: int) -> str:
        start = max(0, position - 2)  
        end = min(len(expression), position + 3)
        return expression[start:end]
class DSLEvaluator:  
    def __init__(self, parser: DSLParser = None):
        self.parser = parser or DSLParser()
    def evaluate(self, expression: str, context: Dict) -> bool:
        try:
            for tier in range(4, 0, -1):
                try:
                    result = self.parser.parse(expression, supported_tier=tier)
                    if result["isValid"]:
                        return self._evaluate_ast(result["ast"], context)
                except ValueError:
                    continue
            return False           
        except Exception:
            return False
    def _evaluate_ast(self, ast: Dict, context: Dict) -> bool:
        if ast["type"] == "comparison":
            return self._evaluate_comparison(ast, context)
        elif ast["type"] == "binary":
            left = self._evaluate_ast(ast["left"], context)
            right = self._evaluate_ast(ast["right"], context)
            if ast["operator"] == "AND":
                return left and right
            else:
                return left or right
        elif ast["type"] == "unary":
            expr = self._evaluate_ast(ast["expression"], context)
            return not expr
        return False
    def _evaluate_comparison(self, comparison: Dict, context: Dict) -> bool:
        field_name = comparison["field"]
        operator = comparison["operator"]
        expected_value = comparison["value"]
        actual_value = self._get_field_value(field_name, context)
        if actual_value is None:
            return operator == "!=" and expected_value is not None
        if isinstance(expected_value, (int, float)):
            try:
                actual_value = float(actual_value)
            except (ValueError, TypeError):
                return False
        if operator == "=":
            return actual_value == expected_value
        elif operator == "!=":
            return actual_value != expected_value
        elif operator == ">":
            return actual_value > expected_value
        elif operator == ">=":
            return actual_value >= expected_value
        elif operator == "<":
            return actual_value < expected_value
        elif operator == "<=":
            return actual_value <= expected_value
        return False
    def _get_field_value(self, field_name: str, context: Dict) -> Any:
        if field_name in ["amount", "currency", "merchantId", "ipAddress", "deviceId"]:
            return context.get("transaction", {}).get(field_name)
        elif field_name == "user.age":
            return context.get("user", {}).get("age")
        elif field_name == "user.region":
            return context.get("user", {}).get("region")
        return None
