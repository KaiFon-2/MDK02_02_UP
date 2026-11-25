"""Тесты правила SC003: нейминг по PEP 8."""

from stylecheck.rules import check_naming


def test_correct_snake_case_function():
    """snake_case для функции — без нарушений."""
    src = "def parse_http_response(data):\n    return data\n"
    assert list(check_naming(src)) == []


def test_camel_case_function_violation():
    """camelCase функция — нарушение."""
    src = "def parseHttpResponse(data):\n    return data\n"
    violations = list(check_naming(src))
    assert any(v.rule_id == "SC003" for v in violations)
    assert any("parseHttpResponse" in v.message for v in violations)


def test_correct_pascal_case_class():
    """PascalCase для класса — без нарушений."""
    src = "class MyHttpClient:\n    pass\n"
    assert list(check_naming(src)) == []


def test_snake_case_class_violation():
    """snake_case класс — нарушение."""
    src = "class my_http_client:\n    pass\n"
    violations = list(check_naming(src))
    assert any(v.rule_id == "SC003" for v in violations)
    assert any("my_http_client" in v.message for v in violations)


def test_self_and_cls_args_not_flagged():
    """self/cls не должны считаться нарушением нейминга."""
    src = (
        "class Foo:\n"
        "    def bar(self):\n"
        "        pass\n"
        "    @classmethod\n"
        "    def baz(cls):\n"
        "        pass\n"
    )
    # Допустимы нарушения только по self/cls, их быть не должно.
    for v in check_naming(src):
        assert "self" not in v.message and "cls" not in v.message


def test_invalid_argument_name_violation():
    """camelCase аргумент функции — нарушение."""
    src = "def f(myArg):\n    return myArg\n"
    violations = list(check_naming(src))
    assert any("myArg" in v.message for v in violations)


def test_syntax_error_skipped():
    """При синтаксической ошибке правило нейминга не падает."""
    src = "def f(:\n"
    assert list(check_naming(src)) == []
