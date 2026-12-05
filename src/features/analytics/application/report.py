"""Render de reporte analitico HTML/PDF."""
from __future__ import annotations

from datetime import datetime, timezone

from jinja2 import Environment, BaseLoader, select_autoescape

from src.features.analytics.application.services import ReportData

_ENV = Environment(
    loader=BaseLoader(),
    autoescape=select_autoescape(["html", "xml"]),
)

_TEMPLATE = _ENV.from_string(
    """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Reporte de mediciones</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 24px; color: #1f2937; font-size: 12px; }
    h1 { margin-bottom: 4px; }
    .meta { color: #4b5563; margin-bottom: 18px; }
    .cards { display: flex; gap: 12px; margin-bottom: 18px; }
    .card { border: 1px solid #d1d5db; border-radius: 6px; padding: 10px 14px; min-width: 110px; }
    .label { color: #6b7280; font-size: 11px; }
    .value { font-size: 18px; font-weight: bold; margin-top: 4px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { border: 1px solid #d1d5db; padding: 6px 8px; text-align: left; }
    th { background: #f3f4f6; }
    .empty { padding: 16px; border: 1px dashed #d1d5db; color: #6b7280; }
    footer { margin-top: 18px; color: #6b7280; font-size: 10px; }
  </style>
</head>
<body>
  <h1>Reporte de calidad del aire</h1>
  <div class="meta">
    Contaminante: <strong>{{ pollutant }}</strong><br/>
    Desde: {{ date_from or "N/A" }} &nbsp;|&nbsp; Hasta: {{ date_to or "N/A" }}<br/>
    Generado: {{ generated_at }}
  </div>

  <h2>Resumen estadistico</h2>
  <div class="cards">
    <div class="card"><div class="label">Registros</div><div class="value">{{ summary.count }}</div></div>
    <div class="card"><div class="label">Promedio</div><div class="value">{{ fmt(summary.avg) }}</div></div>
    <div class="card"><div class="label">Minimo</div><div class="value">{{ fmt(summary.min) }}</div></div>
    <div class="card"><div class="label">Maximo</div><div class="value">{{ fmt(summary.max) }}</div></div>
  </div>

  <h2>Mediciones</h2>
  {% if rows %}
  <table>
    <thead>
      <tr>
        <th>Fecha (UTC)</th>
        <th>Estacion</th>
        <th>Codigo</th>
        <th>Contaminante</th>
        <th>Valor</th>
        <th>Unidad</th>
      </tr>
    </thead>
    <tbody>
      {% for row in rows %}
      <tr>
        <td>{{ row.measured_at.strftime("%Y-%m-%d %H:%M:%S") }}</td>
        <td>{{ row.station_name }}</td>
        <td>{{ row.station_code }}</td>
        <td>{{ row.pollutant.value }}</td>
        <td>{{ "%.3f"|format(row.value) }}</td>
        <td>{{ row.unit.value }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <div class="empty">No hay mediciones para los filtros seleccionados.</div>
  {% endif %}

  <footer>
    Sistema de Monitoreo de Contaminacion Atmosferica - reporte generado automaticamente.
  </footer>
</body>
</html>
"""
)


def _fmt(value: float | None) -> str:
    return "-" if value is None else f"{value:.3f}"


def render_report_html(data: ReportData) -> str:
    return _TEMPLATE.render(
        pollutant=data.pollutant.value,
        date_from=data.date_from.isoformat() if data.date_from else None,
        date_to=data.date_to.isoformat() if data.date_to else None,
        generated_at=datetime.now(timezone.utc).isoformat(),
        summary=data.summary,
        rows=data.rows,
        fmt=_fmt,
    )
