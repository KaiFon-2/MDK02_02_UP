"""HTML-репортёр для встраивания в CI-артефакты.

Возвращает самодостаточный HTML-документ: встроенный CSS, таблица нарушений
с цветовой индикацией по severity, сводный блок наверху. Удобно публиковать
как артефакт сборки в GitHub Actions / GitLab CI.
"""

from __future__ import annotations

import html
from datetime import datetime, timezone

from stylecheck.core import Report
from stylecheck.reporters.base import Reporter


_STYLE = """
body { font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
       background: #f8fafc; color: #1f2937; margin: 0; padding: 24px; }
.container { max-width: 1100px; margin: 0 auto; }
h1 { font-size: 24px; margin: 0 0 8px; }
.meta { color: #64748b; font-size: 13px; margin-bottom: 24px; }
.summary { display: grid; grid-template-columns: repeat(4, 1fr);
           gap: 16px; margin-bottom: 24px; }
.card { background: #fff; border: 1px solid #e2e8f0; border-radius: 8px;
        padding: 16px; }
.card .num { font-size: 28px; font-weight: 600; }
.card .label { color: #64748b; font-size: 12px; text-transform: uppercase;
               letter-spacing: 0.04em; margin-top: 4px; }
.card.error .num { color: #dc2626; }
.card.warn .num { color: #d97706; }
.card.info .num { color: #2563eb; }
.card.files .num { color: #059669; }
table { width: 100%; border-collapse: collapse; background: #fff;
        border-radius: 8px; overflow: hidden;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
th { background: #f1f5f9; text-align: left; padding: 12px; font-size: 12px;
     text-transform: uppercase; letter-spacing: 0.04em; color: #475569; }
td { padding: 10px 12px; border-top: 1px solid #e2e8f0; font-size: 13px;
     font-family: ui-monospace, "SF Mono", Menlo, monospace; }
tr.error td:first-child { border-left: 3px solid #dc2626; }
tr.warning td:first-child { border-left: 3px solid #d97706; }
tr.info td:first-child { border-left: 3px solid #2563eb; }
.sev { padding: 2px 8px; border-radius: 4px; font-size: 11px;
       text-transform: uppercase; }
.sev.error { background: #fee2e2; color: #991b1b; }
.sev.warning { background: #fef3c7; color: #92400e; }
.sev.info { background: #dbeafe; color: #1e40af; }
.fixable { color: #059669; font-weight: 600; }
.empty { text-align: center; padding: 48px; color: #64748b; }
"""


class HtmlReporter(Reporter):
    name = "html"

    def format(self, report: Report) -> str:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        rows: list[str] = []
        if not report.violations:
            rows.append(
                '<tr><td colspan="6" class="empty">'
                'No violations found. All checks passed.'
                '</td></tr>'
            )
        else:
            for v in sorted(
                report.violations,
                key=lambda v: (v.path, v.line, v.col),
            ):
                rows.append(
                    "<tr class='{cls}'>"
                    "<td>{path}:{line}:{col}</td>"
                    "<td><span class='sev {sev}'>{sev}</span></td>"
                    "<td>{rule}</td>"
                    "<td>{msg}</td>"
                    "<td>{fix}</td>"
                    "</tr>".format(
                        cls=v.severity.value,
                        path=html.escape(v.path),
                        line=v.line,
                        col=v.col,
                        sev=v.severity.value,
                        rule=html.escape(v.rule_id),
                        msg=html.escape(v.message),
                        fix=(
                            "<span class='fixable'>fixable</span>"
                            if v.fixable else "—"
                        ),
                    )
                )
        return (
            "<!DOCTYPE html><html lang='ru'><head><meta charset='utf-8'>"
            "<title>stylecheck report</title><style>" + _STYLE + "</style>"
            "</head><body><div class='container'>"
            "<h1>stylecheck — отчёт о нарушениях стиля кода</h1>"
            "<div class='meta'>Сгенерировано: " + ts + "</div>"
            "<div class='summary'>"
            f"<div class='card files'><div class='num'>{len(report.files)}</div>"
            "<div class='label'>Files checked</div></div>"
            f"<div class='card error'><div class='num'>{report.error_count}</div>"
            "<div class='label'>Errors</div></div>"
            f"<div class='card warn'><div class='num'>{report.warning_count}</div>"
            "<div class='label'>Warnings</div></div>"
            f"<div class='card info'><div class='num'>{report.info_count}</div>"
            "<div class='label'>Info</div></div>"
            "</div>"
            "<table><thead><tr>"
            "<th>Location</th><th>Severity</th><th>Rule</th>"
            "<th>Message</th><th>Fixable</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
            "</div></body></html>"
        )
