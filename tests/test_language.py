"""Проверки грамматики и вычисления через независимый TOML-парсер."""

import tomllib
import unittest
from decimal import Decimal
from pathlib import Path

from compiler import translate
from language import ConfigError

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def convert(source):
    """Прочитать перевод как TOML с сохранением точности чисел."""
    return tomllib.loads(translate(source), parse_float=Decimal)


class LanguageTest(unittest.TestCase):
    """Проверить конструкции варианта 26 и их сочетания."""

    def test_numeric_forms(self):
        """Сохранить знак, дробную часть и обе формы экспоненты."""
        result = convert("({ +3.e+2, -75E-2, 1.234567890123456789e0 })")
        values = ["300", "-0.75", "1.234567890123456789"]
        self.assertEqual(result["value"], list(map(Decimal, values)))

    def test_nested_constants(self):
        """Константы могут содержать массивы, словари и другие ссылки."""
        source = '_a2: @"текст" A: ({ $[x: !(_a2)] }) $[box: !(A)]'
        self.assertEqual(convert(source), {"box": [{"x": "текст"}]})

    def test_comments(self):
        """Пропустить комментарии, сохранив их маркеры внутри строк."""
        source = '; начало\n =begin\n$[bad\n=end\n@"a; =begin =end"; конец'
        self.assertEqual(convert(source), {"value": "a; =begin =end"})

    def test_escaped_string(self):
        """Сохранить кавычки и перевод строки внутри значения."""
        self.assertEqual(convert(r'@"a\n\"b\""')["value"], 'a\n"b"')

    def test_empty_containers(self):
        """Обработать пустые и вложенные контейнеры."""
        self.assertEqual(convert("$[]"), {})
        self.assertEqual(convert("({ ({}), $[] })")["value"], [[], {}])

    def test_declarations_only(self):
        """Вывести именованные значения, если нет итогового выражения."""
        self.assertEqual(convert('A: @"x" b: !(A)'), {"A": "x", "b": "x"})

    def test_syntax_errors(self):
        """Указать строку и столбец для нарушений грамматики."""
        sources = (
            "", "12", "1E", ".5e0", "@", "9name: 1e0", "({1e0,})",
            "$[x: 1e0 y: 1e0]", "=begin\nнезакрытый блок", "!(bad",
            '@"нет конца', "({ 1e0 ]", "1e0 2e0",
        )
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка .*столбец"):
                    convert(source)

    def test_semantic_errors(self):
        """Отвергнуть повторы имён, неизвестные ссылки и неверный escape."""
        for source in ("!(x)", "a: !(b) b: 1e0", "a: 1e0 a: 2e0",
                       "$[a: 1e0, a: 2e0]", r'@"\q"'):
            with self.subTest(source=source):
                with self.assertRaises(ConfigError):
                    convert(source)

    def test_greenhouse(self):
        """Проверить обе зоны и подстановку порога температуры."""
        zones = convert((EXAMPLES / "greenhouse.conf").read_text())
        self.assertEqual(zones["greenhouse"]["zones"], [
            {"name": "Рассада", "thresholds": [-5, Decimal("24.5")]},
            {"name": "Зелень", "thresholds": []},
        ])

    def test_radio(self):
        """Проверить станцию, время и диапазон частот из второго примера."""
        result = convert((EXAMPLES / "radio.conf").read_text())
        self.assertEqual(result, {
            "station": "Север; антенна 1",
            "observation": {"seconds": 60, "frequencies": [1.4e9, 1.42e9]},
        })
