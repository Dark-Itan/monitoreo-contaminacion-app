"""Render de exportacion PDF del heatmap."""
from __future__ import annotations

import base64
import io
from datetime import datetime, timezone

import numpy as np
from jinja2 import BaseLoader, Environment, select_autoescape
from PIL import Image

from src.features.maps.domain.entities import Heatmap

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
  <title>Mapa de Calor - {{ pollutant }}</title>
  <style>
    @page { size: A4 portrait; margin: 18mm 14mm 16mm 14mm; }
    body { font-family: 'DejaVu Sans', 'Liberation Sans', Arial, Helvetica, sans-serif; margin: 0; color: #1f2937; font-size: 11px; line-height: 1.45; }
    h1 { margin: 0 0 6px 0; font-size: 22px; color: #0f172a; }
    h2 { margin: 0 0 8px 0; font-size: 14px; color: #0f172a; }
    .meta { color: #475569; margin-bottom: 14px; font-size: 11px; }
    .meta-grid { width: 100%; border-collapse: collapse; }
    .meta-grid td { padding: 2px 0; vertical-align: top; }
    .label { color: #0f172a; font-weight: 600; width: 90px; }
    .map-block { margin: 10px 0 16px 0; }
    .map-frame { border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px; background: #ffffff; }
    .map-frame img { width: 100%; height: auto; display: block; border-radius: 3px; }
    .legend { margin-top: 8px; font-size: 10px; color: #475569; }
    .legend-bar { height: 10px; border-radius: 999px; margin: 6px 0 4px 0;
      background: linear-gradient(90deg, #2563eb 0%, #22c5eb 25%, #22c55e 50%, #facc15 75%, #ef4444 100%);
      border: 1px solid #cbd5e1; }
    .legend-labels { width: 100%; font-size: 10px; color: #64748b; }
    .legend-labels td:last-child { text-align: right; }
    table.data { width: 100%; border-collapse: collapse; margin-top: 6px; font-size: 10.5px; }
    table.data th, table.data td { border: 1px solid #d1d5db; padding: 6px 8px; text-align: left; }
    table.data th { background: #f1f5f9; color: #0f172a; font-weight: 700; }
    table.data tr:nth-child(even) td { background: #f8fafc; }
    .num { text-align: right; font-variant-numeric: tabular-nums; }
    .note { margin-top: 14px; padding: 10px 12px; background: #fff7ed; border: 1px solid #fdba74; border-radius: 4px; color: #9a3412; }
    .note strong { color: #7c2d12; }
    footer { margin-top: 16px; color: #64748b; font-size: 9px; text-align: right; }
  </style>
</head>
<body>
  <h1>Mapa de Calor - {{ pollutant }}</h1>
  <div class="meta">
    <table class="meta-grid">
      <tr>
        <td class="label">Método:</td>
        <td>{{ method }}</td>
        <td class="label">Resolución:</td>
        <td>{{ resolution }} x {{ resolution }}</td>
      </tr>
      <tr>
        <td class="label">Fecha:</td>
        <td>{{ date_label }}</td>
        <td class="label">Generado:</td>
        <td>{{ generated_at }}</td>
      </tr>
      <tr>
        <td class="label">Bounds:</td>
        <td colspan="3">[{{ "%.5f"|format(bounds.min_lat) }}, {{ "%.5f"|format(bounds.min_lon) }}] a [{{ "%.5f"|format(bounds.max_lat) }}, {{ "%.5f"|format(bounds.max_lon) }}]</td>
      </tr>
    </table>
  </div>

  <div class="map-block">
    <div class="map-frame">
      <img src="data:image/png;base64,{{ image_data }}" alt="Mapa de calor interpolado" />
    </div>
    <div class="legend">
      <div>Escala de concentración ({{ pollutant }})</div>
      <div class="legend-bar"></div>
      <table class="legend-labels"><tr><td>Mín. {{ "%.2f"|format(vmin) }}</td><td>Máx. {{ "%.2f"|format(vmax) }}</td></tr></table>
    </div>
  </div>

  <h2>Estaciones reales</h2>
  <table class="data">
    <thead>
      <tr>
        <th>Nombre</th>
        <th>Latitud</th>
        <th>Longitud</th>
        <th class="num">Valor</th>
      </tr>
    </thead>
    <tbody>
      {% for station in stations %}
      <tr>
        <td>{{ station.name }}</td>
        <td>{{ "%.5f"|format(station.lat) }}</td>
        <td>{{ "%.5f"|format(station.lon) }}</td>
        <td class="num">{{ "%.3f"|format(station.value) }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>

  <div class="note">
    <strong>Valores interpolados ? no son mediciones reales.</strong>
    El mapa se genera por interpolación IDW a partir de las estaciones mostradas.
  </div>

  <footer>Sistema de Monitoreo de Contaminación Atmosférica (Aeris).</footer>
</body>
</html>
"""
)


def _colorize(grid: np.ndarray) -> Image.Image:
    """Convierte una grilla 2D a una imagen RGB simple (azul->cian->verde->amarillo->rojo)."""
    array = np.asarray(grid, dtype=np.float64)
    vmin = float(np.nanmin(array))
    vmax = float(np.nanmax(array))
    if vmax - vmin < 1e-9:
        normalized = np.zeros_like(array)
    else:
        normalized = (array - vmin) / (vmax - vmin)
    # invertimos filas para que el norte quede arriba en la imagen
    normalized = np.flipud(normalized)

    # gradiente de 5 puntos
    stops = np.array(
        [
            [37, 99, 235],    # azul
            [34, 197, 235],   # cian
            [34, 197, 94],    # verde
            [250, 204, 21],   # amarillo
            [239, 68, 68],    # rojo
        ],
        dtype=np.float64,
    )
    positions = np.linspace(0.0, 1.0, len(stops))
    flat = normalized.ravel()
    red = np.interp(flat, positions, stops[:, 0])
    green = np.interp(flat, positions, stops[:, 1])
    blue = np.interp(flat, positions, stops[:, 2])
    rgb = np.stack([red, green, blue], axis=1).reshape(*array.shape, 3)
    image = Image.fromarray(rgb.astype(np.uint8), mode="RGB")
    # ampliar para que se vea razonable en el PDF
    return image.resize((max(200, array.shape[1] * 4), max(200, array.shape[0] * 4)), Image.NEAREST)


def _normalize_image_base64(image_base64: str) -> str:
    """Acepta data URL o base64 puro y devuelve solo el payload base64."""
    value = image_base64.strip()
    if value.startswith("data:"):
        # data:image/png;base64,AAAA...
        _, _, payload = value.partition(",")
        return payload.strip() or value
    return value


def render_heatmap_html(
    heatmap: Heatmap,
    *,
    date_label: str,
    captured_image_base64: str | None = None,
) -> str:
    grid = np.asarray(heatmap.grid, dtype=np.float64)

    if captured_image_base64:
        image_data = _normalize_image_base64(captured_image_base64)
    else:
        image = _colorize(grid)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        image_data = base64.b64encode(buffer.getvalue()).decode("ascii")

    return _TEMPLATE.render(
        pollutant=heatmap.pollutant.value,
        method=heatmap.method.value,
        resolution=heatmap.resolution,
        date_label=date_label,
        generated_at=datetime.now(timezone.utc).isoformat(),
        bounds=heatmap.bounds,
        stations=heatmap.stations,
        image_data=image_data,
        vmin=float(np.nanmin(grid)),
        vmax=float(np.nanmax(grid)),
    )
