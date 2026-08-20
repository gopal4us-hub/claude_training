"use client";

import type { ForecastRowResponse } from "@/lib/api";

const SERIES_BLUE = "#2a78d6";
const GRIDLINE = "#e1e0d9";
const AXIS_INK = "#52514e";
const MUTED_INK = "#898781";
const SURFACE = "#fcfcfb";

/**
 * Minimal accessible SVG line chart for a forecast: point estimate line plus
 * an 80% prediction-interval band. Single series, so per the design-system
 * chart method there is no legend box -- the caption names what is plotted.
 * A full data table with the same rows always accompanies this chart
 * (rendered by the parent page), so nothing here is chart-only information.
 */
export default function ForecastChart({
  rows,
  trainingPeriods,
}: {
  rows: ForecastRowResponse[];
  trainingPeriods: string[];
}) {
  if (rows.length === 0) {
    return <p className="text-sm text-slate-500">No forecast rows to plot.</p>;
  }

  const width = 640;
  const height = 260;
  const padding = { top: 16, right: 16, bottom: 28, left: 56 };
  const plotW = width - padding.left - padding.right;
  const plotH = height - padding.top - padding.bottom;

  const allValues = rows.flatMap((r) => [r.lower_80pct, r.upper_80pct, r.point_estimate]);
  const min = Math.min(...allValues);
  const max = Math.max(...allValues);
  const span = max - min || 1;
  const yPad = span * 0.1;
  const yMin = min - yPad;
  const yMax = max + yPad;

  const xFor = (i: number) => padding.left + (rows.length === 1 ? plotW / 2 : (i / (rows.length - 1)) * plotW);
  const yFor = (v: number) => padding.top + plotH - ((v - yMin) / (yMax - yMin)) * plotH;

  const linePath = rows.map((r, i) => `${i === 0 ? "M" : "L"}${xFor(i)},${yFor(r.point_estimate)}`).join(" ");
  const bandPath =
    rows.map((r, i) => `${i === 0 ? "M" : "L"}${xFor(i)},${yFor(r.upper_80pct)}`).join(" ") +
    " " +
    rows
      .slice()
      .reverse()
      .map((r, i) => `L${xFor(rows.length - 1 - i)},${yFor(r.lower_80pct)}`)
      .join(" ") +
    " Z";

  const yTicks = 4;
  const tickValues = Array.from({ length: yTicks + 1 }, (_, i) => yMin + (i * (yMax - yMin)) / yTicks);

  return (
    <figure>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Forecast of ${rows.length} period(s) ahead, trained on ${trainingPeriods.length} historical period(s). Shaded band is the 80% prediction interval. See the accompanying data table for exact values.`}
        className="w-full"
        style={{ background: SURFACE }}
      >
        {tickValues.map((t, i) => (
          <g key={i}>
            <line x1={padding.left} x2={width - padding.right} y1={yFor(t)} y2={yFor(t)} stroke={GRIDLINE} strokeWidth={1} />
            <text x={padding.left - 8} y={yFor(t)} textAnchor="end" dominantBaseline="middle" fontSize={10} fill={MUTED_INK}>
              {Math.round(t).toLocaleString()}
            </text>
          </g>
        ))}

        <path d={bandPath} fill={SERIES_BLUE} opacity={0.1} stroke="none" />
        <path d={linePath} fill="none" stroke={SERIES_BLUE} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />

        {rows.map((r, i) => (
          <circle key={i} cx={xFor(i)} cy={yFor(r.point_estimate)} r={4} fill={SERIES_BLUE} stroke={SURFACE} strokeWidth={2} />
        ))}

        {rows.map((r, i) => (
          <text key={`x-${i}`} x={xFor(i)} y={height - 8} textAnchor="middle" fontSize={10} fill={AXIS_INK}>
            +{r.period_offset}
          </text>
        ))}
      </svg>
      <figcaption className="mt-2 text-xs text-slate-500">
        Point estimate (line and markers) with shaded 80% prediction interval band. X-axis is period offset from the
        end of the training window ({trainingPeriods.at(-1) ?? "n/a"}); see the table below for exact period
        offsets and interval bounds.
      </figcaption>
    </figure>
  );
}
