"""Проверки публичного интерфейса в отдельном процессе."""

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "src" / "main.py"


def invoke(source, *arguments):
    """Запустить CLI с заданным stdin и вернуть его потоки и статус."""
    return subprocess.run(
        [sys.executable, SCRIPT, *arguments], input=source,
        capture_output=True, check=False,
    )


class CliTest(unittest.TestCase):
    """Проверить запись файла, диагностику и коды возврата."""

    def test_success(self):
        """Прочитать UTF-8 из stdin и записать TOML по заданному пути."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "результат с пробелами.toml"
            result = invoke('x: @"да"'.encode(), "--output", path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(tomllib.loads(path.read_text()), {"x": "да"})

    def test_existing_file_after_failure(self):
        """Ошибка ввода сохраняет предыдущее содержимое целевого файла."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text("x = 1")
            for source in (b"unknown", b"!(missing)", bytes([255])):
                result = invoke(source, "-o", path)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Ошибка", result.stderr.decode())
                self.assertEqual(path.read_text(), "x = 1")

    def test_option_and_write_errors(self):
        """Завершиться с диагностикой при ошибке ключа или записи."""
        with tempfile.TemporaryDirectory() as directory:
            for arguments in ([], ["-o", directory]):
                result = invoke(b"$[]", *arguments)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(result.stderr)
