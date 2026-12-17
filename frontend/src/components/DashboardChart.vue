<template>
  <article class="dashboard-chart">
    <header>
      <div>
        <p class="eyebrow">{{ eyebrow }}</p>
        <h3>{{ title }}</h3>
      </div>
      <strong>{{ total === null || total === undefined ? "Sin cálculo" : money(total) }}</strong>
    </header>
    <p v-if="unknown" class="dashboard-chart-note">
      Hay ventas sin costo histórico; el margen no se puede calcular completo.
    </p>
    <div v-if="hasData" class="dashboard-chart-canvas">
      <svg
        viewBox="0 0 700 190"
        preserveAspectRatio="none"
        role="img"
        :aria-label="description"
      >
        <line
          x1="0"
          x2="700"
          :y1="baseline"
          :y2="baseline"
          class="dashboard-chart-axis"
        />
        <rect
          v-for="bar in bars"
          :key="bar.date"
          :x="bar.x"
          :y="bar.y"
          :width="bar.width"
          :height="bar.height"
          rx="3"
          :class="
            bar.negative ? 'dashboard-bar-negative' : 'dashboard-bar-positive'
          "
        >
          <title>{{ bar.date }} · {{ bar.label }}</title>
        </rect>
      </svg>
    </div>
    <div v-else class="dashboard-chart-empty">
      <span class="empty-symbol" aria-hidden="true">—</span>
      <p>Sin datos en el periodo</p>
    </div>
    <div v-if="hasData" class="dashboard-chart-dates">
      <span>{{ shortDate(points[0]?.date) }}</span>
      <span>{{ shortDate(points[Math.floor(points.length / 2)]?.date) }}</span>
      <span>{{ shortDate(points[points.length - 1]?.date) }}</span>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { DashboardTrendPoint } from "../services/reportsService";

const props = defineProps<{
  eyebrow: string;
  title: string;
  field: "sales" | "gross_margin";
  total: string | null;
  points: DashboardTrendPoint[];
}>();
const money = (value: string) =>
  new Intl.NumberFormat("es-EC", { style: "currency", currency: "USD" }).format(
    Number(value),
  );
const shortDate = (value?: string) =>
  value
    ? new Intl.DateTimeFormat("es-EC", {
        day: "numeric",
        month: "short",
      }).format(new Date(`${value}T12:00:00`))
    : "";
const unknown = computed(
  () => props.field === "gross_margin" && props.total === null,
);
const hasData = computed(
  () =>
    props.points.length > 0 &&
    props.points.some((point) => point[props.field] !== null && point[props.field] !== undefined),
);
const description = computed(
  () =>
    `${props.title}: ${props.points.map((point) => `${point.date}, ${point[props.field] === null ? "sin cálculo" : money(point[props.field]!)}`).join("; ")}`,
);
const values = computed(() =>
  props.points.map((point) =>
    point[props.field] === null ? null : Number(point[props.field]),
  ),
);
const low = computed(() =>
  Math.min(
    0,
    ...values.value.filter((value): value is number => value !== null),
  ),
);
const high = computed(() =>
  Math.max(
    0,
    ...values.value.filter((value): value is number => value !== null),
  ),
);
const span = computed(() => high.value - low.value || 1);
const baseline = computed(() => 170 - ((0 - low.value) / span.value) * 145);
const bars = computed(() => {
  const count = props.points.length || 1;
  const slot = 700 / count;
  return props.points.flatMap((point, index) => {
    const value = values.value[index];
    if (value === null) return [];
    const valueY = 170 - ((value - low.value) / span.value) * 145;
    return [
      {
        date: point.date,
        x: index * slot + slot * 0.16,
        y: Math.min(valueY, baseline.value),
        width: slot * 0.68,
        height: Math.max(1, Math.abs(valueY - baseline.value)),
        negative: value < 0,
        label: money(String(value)),
      },
    ];
  });
});
</script>
