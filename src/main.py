"""Командный интерфейс переводчика в TOML."""

import argparse
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from compiler import translate
from language import ConfigError


def write_output(path, content):
    """Заменить целевой файл после успешной записи всего документа."""
    with NamedTemporaryFile(
        dir=path.parent, mode="w", encoding="utf-8", delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    """Прочитать UTF-8 из stdin и записать результат по ключу --output."""
    parser = argparse.ArgumentParser(description="Перевод конфигурации в TOML")
    parser.add_argument("-o", "--output", required=True, type=Path)
    options = parser.parse_args()
    try:
        source = sys.stdin.buffer.read().decode("utf-8")
        write_output(options.output, translate(source))
    except (ConfigError, OSError, UnicodeError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
