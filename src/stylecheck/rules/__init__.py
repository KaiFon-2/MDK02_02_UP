"""Реестр правил.

При импорте этого пакета автоматически регистрируются все встроенные правила:
EC001-EC006 (editorconfig), PY001-PY006 (python), JS001-JS006 (javascript).
"""

from stylecheck.rules.base import (
    Rule,
    RuleContext,
    all_rules,
    get_rule,
    register,
    rules_for_language,
)
from stylecheck.rules import editorconfig  # noqa: F401  (регистрация EC-правил)
from stylecheck.rules import python  # noqa: F401  (регистрация PY-правил)
from stylecheck.rules import javascript  # noqa: F401  (регистрация JS-правил)

__all__ = [
    "Rule",
    "RuleContext",
    "all_rules",
    "get_rule",
    "register",
    "rules_for_language",
    "editorconfig",
    "python",
    "javascript",
]
