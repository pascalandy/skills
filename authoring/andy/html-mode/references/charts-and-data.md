# Charts and data

Choose the chart for the viewer's comparison.

| Question | Form |
| --- | --- |
| Change over time | Line, area, or aligned small multiples |
| Ranked magnitude | Ordered bars or a table with visual emphasis |
| Part of a meaningful whole | Stacked bars |
| Distribution | Histogram, dot plot, box plot, or density view |
| Relationship | Scatter plot with meaningful scales |
| Flow magnitude | Sankey or weighted network |
| Exact values | Table |

Label units, time ranges, sources, and active filters. Identify truncated or nonlinear scales. Distinguish measurements, estimates, targets, forecasts, and illustrative values. Mark missing data.

Keep category colors consistent and separate from status colors. Where color carries meaning, add text or patterns. Keep dense-data labels legible.

Keep essential values and conclusions available without hover. Tooltips add precision. Give filters, zoom, and linked views visible state and reset. For pointer-driven charts, provide an accessible summary or table.

Verify values against the source, including filtered views and reset. Use motion only to clarify state changes.

## Draw a static chart

Draw a chart that places values on numeric axes, such as a scatter plot on a log scale, from a Vega-Lite spec rendered to SVG by vl-convert. Mermaid and Pele place such points from coordinates you compute by hand and draw no true line between them.

Requires `uv` ([install](https://docs.astral.sh/uv/getting-started/installation/)); confirm with `uv --version`.

1. Write `chart.vl.json`. Set `$schema` to an exact version, such as `https://vega.github.io/schema/vega-lite/v6.4.0.json`. Give each fact one place: one row per point in `data`, an attribute of a whole series, such as its color, in a `lookup` table, the source URL in `usermeta.source`, and the reading date in the subtitle
2. Validate the spec, then render it with the same version:

   ```sh
   uvx check-jsonschema --schemafile https://vega.github.io/schema/vega-lite/v6.4.0.json chart.vl.json
   uv run --no-project --with vl-convert-python==1.9.0 python -I -c "import json,vl_convert as v; open('chart.svg','w').write(v.vegalite_to_svg(json.load(open('chart.vl.json')), vl_version='6.4'))"
   ```

3. Put the SVG inline in the page. For a Markdown page, commit `chart.vl.json` and `chart.svg` side by side and show the SVG as an image
4. View the SVG in a browser, or render a throwaway `chart.png` that you do not commit:

   ```sh
   uv run --no-project --with vl-convert-python==1.9.0 python -I -c "import json,vl_convert as v; open('chart.png','wb').write(v.vegalite_to_png(json.load(open('chart.vl.json')), vl_version='6.4'))"
   ```

   Compare positions, labels, and colors with the source. Fix the spec and render again until the validation passes and each value sits where the source puts it
