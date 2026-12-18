"""Local arithmetic and sample weather data."""

import ast
import math
import operator

_FAKE_WEATHER = {
    "tokyo": {"temperature_c": 24, "condition": "partly cloudy"},
    "london": {"temperature_c": 17, "condition": "light rain"},
    "delhi": {"temperature_c": 34, "condition": "hazy sun"},
    "san francisco": {"temperature_c": 18, "condition": "foggy"},
}


def get_weather(city: str, unit: str = "celsius") -> dict:
    key = city.strip().lower()
    data = _FAKE_WEATHER.get(key, {"temperature_c": 22, "condition": "clear skies"})

    temp_c = data["temperature_c"]
    if unit == "fahrenheit":
        temperature = round(temp_c * 9 / 5 + 32, 1)
    else:
        unit = "celsius"
        temperature = temp_c

    return {
        "city": city,
        "temperature": temperature,
        "unit": unit,
        "condition": data["condition"],
    }


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}


def _number(node: ast.expr) -> int | float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = node.value
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        operand = _number(node.operand)
        return -operand if isinstance(node.op, ast.USub) else operand
    elif isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left, right = _number(node.left), _number(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Exponent too large.")
        value = _OPERATORS[type(node.op)](left, right)
    else:
        raise ValueError("Use numbers and arithmetic operators only.")

    if isinstance(value, int) and value.bit_length() > 4096:
        raise ValueError("Integer too large.")
    if isinstance(value, complex) or (
        isinstance(value, float) and not math.isfinite(value)
    ):
        raise ValueError("Expected a finite real number.")
    return value


def calculate(expression: str) -> dict:
    """Evaluate a short arithmetic expression using only supported operations."""
    try:
        if len(expression) > 512:
            raise ValueError("Expression too long.")
        return {"result": _number(ast.parse(expression.strip(), mode="eval").body)}
    except (ArithmeticError, SyntaxError, ValueError, TypeError) as exc:
        return {"error": str(exc)}
