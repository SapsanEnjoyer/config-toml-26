"""Синтаксический разбор конфигурационного языка варианта 26."""

from pathlib import Path

from lark import Lark, UnexpectedInput

GRAMMAR = Path(__file__).with_name("language.lark")
PARSER = Lark.open(
    str(GRAMMAR), parser="lalr", maybe_placeholders=False,
    propagate_positions=True,
)


class ConfigError(ValueError):
    """Ошибка во входном тексте с указанием места."""


def parse_document(source):
    """Построить дерево программы или указать место синтаксической ошибки."""
    try:
        return PARSER.parse(source)
    except UnexpectedInput as error:
        position = f"строка {error.line}, столбец {error.column}"
        context = error.get_context(source).rstrip()
        message = f"{position}: ошибка синтаксиса\n{context}"
        raise ConfigError(message) from error
