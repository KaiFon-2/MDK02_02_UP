"""Пример файла с нарушениями стиля для демонстрации работы модуля.

Файл содержит нарушения правил SC001 (длина строки) и SC003 (нейминг):
- class httpClient — класс в lowerCamelCase вместо PascalCase.
- def SendRequest — метод в PascalCase вместо snake_case.
- def DoSomething — функция в PascalCase вместо snake_case.
- endPoint — аргумент в lowerCamelCase вместо snake_case.
- Длинная строка в DoSomething превышает лимит 100 символов.

Нарушения SC002 (табы) вынесены в отдельный файл bad_indent.py, чтобы
Python корректно парсил AST этого файла и правило нейминга срабатывало.
"""


class httpClient:  # SC003: класс должен быть PascalCase (HttpClient)
    """Класс с нарушением нейминга."""

    def SendRequest(self, endPoint):  # SC003: метод camelCase, аргумент camelCase
        """Метод с нарушением нейминга."""
        url = "https://example.com/" + endPoint
        return url


def DoSomething():  # SC003: функция в PascalCase вместо snake_case
    """Функция с нарушением нейминга и слишком длинной строкой."""
    message = "Эта строка намеренно сделана слишком длинной, чтобы продемонстрировать срабатывание правила SC001 о длине строк."
    return message
