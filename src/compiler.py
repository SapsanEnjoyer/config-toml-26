"""Вычисление констант и преобразование дерева программы в TOML."""

import json
from decimal import Decimal, InvalidOperation

import tomli_w

from language import ConfigError, parse_document


def error_at(node, message):
    """Связать сообщение с началом соответствующего выражения."""
    return ConfigError(
        f"строка {node.meta.line}, столбец {node.meta.column}: {message}"
    )


def read_string(node):
    """Декодировать кавычки и проверить допустимость символов Unicode."""
    try:
        text = json.loads(node.children[0])
        text.encode("utf-8")
        return text
    except (ValueError, UnicodeError) as error:
        raise error_at(node, "некорректная строка") from error


def evaluate(node, constants):
    """Вычислить значение, используя ранее объявленные константы."""
    items = node.children
    if node.data == "number":
        try:
            return Decimal(items[0])
        except InvalidOperation as error:
            raise error_at(node, "слишком большой показатель") from error
    if node.data == "string":
        return read_string(node)
    if node.data == "array":
        return [evaluate(item, constants) for item in items]
    if node.data == "reference":
        name = str(items[0])
        if name not in constants:
            raise error_at(node, f"неизвестная константа {name}")
        return constants[name]
    result = {}
    for entry in items:
        assign(entry, result, constants)
    return result


def assign(binding, target, constants):
    """Вычислить правую часть и добавить уникальное имя в словарь."""
    token, expression = binding.children
    name = str(token)
    if name in target:
        raise error_at(binding, f"повторное имя {name}")
    target[name] = evaluate(expression, constants)


def translate(source):
    """Преобразовать объявления и итоговое значение в TOML-документ."""
    constants = {}
    document = constants
    for node in parse_document(source).children:
        if node.data == "binding":
            assign(node, constants, constants)
        else:
            value = evaluate(node, constants)
            document = value if isinstance(value, dict) else {"value": value}
    return tomli_w.dumps(document)
