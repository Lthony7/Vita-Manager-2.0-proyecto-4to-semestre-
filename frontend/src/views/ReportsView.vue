<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">INFORMACIÓN DEL COMERCIO</p>
        <h1>Reportes</h1>
        <p class="clients-intro">
          Consulta operaciones y saldos reales dentro de tus sucursales
          autorizadas.
        </p>
      </div>
      <button
        class="clients-primary"
        type="button"
        :disabled="loading || exporting || !result"
        @click="exportCsv"
      >
        {{ exporting ? "Exportando…" : "Exportar CSV" }}
      </button>
    </header>
    <form
      class="clients-toolbar"
      @submit.prevent="
        page = 1;
        load();
      "
    >
      <label class="client-field"
        >Reporte<select v-model="report">
          <option v-for="option in reports" :key="option.id" :value="option.id">
            {{ option.label }}
          </option>
        </select></label
      ><label class="client-field"
        >Sucursal<select v-model="branch">
          <option value="">Todas las autorizadas</option>
          <option v-for="item in branches" :key="item.id" :value="item.id">
            {{ item.name }}
          </option>
        </select></label
      ><label class="client-field"
        >Desde<input
          v-model="from"
          type="date"
          :disabled="report === 'inventory'" /></label
      ><label class="client-field"
        >Hasta<input
          v-model="to"
          type="date"
          :disabled="report === 'inventory'" /></label
      ><button class="modal-cancel" :disabled="loading || exporting">
        Consultar
      </button>
    </form>
    <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
    <p v-if="loading" role="status">Consultando reporte…</p>
    <template v-if="result && !loading"
      ><p>{{ result.description }}</p>
      <p>
        Registros: {{ result.total }}. Importes en USD. «Desconocido» indica
        falta de evidencia; no equivale a cero.
      </p>
      <div class="cash-summary-grid">
        <article v-for="(value, key) in result.totals" :key="key">
          <span>{{
            result.columns.find((col) => col.key === key)?.label ?? key
          }}</span
          ><strong>{{ value === null ? "Desconocido" : value }}</strong>
        </article>
      </div>
      <div class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th v-for="col in result.columns" :key="col.key">
                {{ col.label }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, index) in result.items" :key="index">
              <td v-for="col in result.columns" :key="col.key">
                {{ display(row[col.key], col.type) }}
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="!result.items.length" class="clients-state">
          No hay registros para estos filtros.
        </p>
      </div>
      <nav class="client-pagination">
        <button
          type="button"
          :disabled="page === 1 || exporting"
          @click="
            page--;
            loadApplied();
          "
        >
          Anterior</button
        ><span
          >Página {{ page }} de
          {{ Math.max(1, Math.ceil(result.total / 50)) }}</span
        ><button
          type="button"
          :disabled="page * 50 >= result.total || exporting"
          @click="
            page++;
            loadApplied();
          "
        >
          Siguiente
        </button>
      </nav>
    </template>
  </section>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { apiRequest, apiDownload } from "../services/apiClient";
import { useAuthStore } from "../stores/authStore";
interface Report {
  description: string;
  columns: { key: string; label: string; type: string }[];
  items: Record<string, unknown>[];
  total: number;
  totals: Record<string, string | null>;
  branches: { id: string; name: string }[];
}
const auth = useAuthStore();
const reports = [
  { id: "sales", label: "Ventas" },
  { id: "purchases", label: "Compras" },
  { id: "inventory", label: "Inventario actual" },
  { id: "expenses", label: "Gastos" },
  { id: "margins", label: "Márgenes brutos" },
  { id: "receivables", label: "Cuentas por cobrar" },
  { id: "payables", label: "Cuentas por pagar" },
  { id: "cash", label: "Caja y arqueos" },
  { id: "branches", label: "Resultados por sucursal" },
];
const report = ref("sales"),
  branch = ref(""),
  from = ref(""),
  to = ref(""),
  page = ref(1),
  loading = ref(false),
  exporting = ref(false),
  error = ref(""),
  result = ref<Report | null>(null),
  branches = ref<Report["branches"]>([]);
let applied = { report: "sales", branch: "", from: "", to: "" };
const states: Record<string, string> = {
  pending: "Pendiente",
  paid: "Pagado",
  void: "Anulado",
  posted: "Registrado",
  open: "Abierta",
  closed: "Cerrada",
};
const methods: Record<string, string> = {
  cash: "Efectivo",
  card: "Tarjeta",
  transfer: "Transferencia",
  other: "Otro",
};
function display(value: unknown, type: string): string {
  if (value === null || value === undefined)
    return ["money", "decimal"].includes(type) ? "Desconocido" : "—";
  if (type === "datetime")
    return new Date(String(value)).toLocaleString("es-EC");
  if (type === "status") return states[String(value)] ?? String(value);
  if (type === "method") return methods[String(value)] ?? String(value);
  return String(value);
}
function query(currentPage: number) {
  const q = new URLSearchParams({ page: String(currentPage) });
  if (applied.branch) q.set("branch_id", applied.branch);
  if (applied.report !== "inventory") {
    if (applied.from) q.set("date_from", applied.from);
    if (applied.to) q.set("date_to", applied.to);
  }
  return q;
}
async function loadApplied() {
  loading.value = true;
  error.value = "";
  try {
    result.value = await apiRequest<Report>(
      `/reports/${applied.report}?${query(page.value)}`,
      { accessToken: auth.accessToken! },
    );
    branches.value = result.value.branches;
  } catch (e) {
    result.value = null;
    error.value =
      e instanceof Error ? e.message : "No se pudo consultar el reporte.";
  } finally {
    loading.value = false;
  }
}
async function load() {
  applied = {
    report: report.value,
    branch: branch.value,
    from: from.value,
    to: to.value,
  };
  await loadApplied();
}
async function exportCsv() {
  if (!result.value || exporting.value) return;
  exporting.value = true;
  error.value = "";
  try {
    const parameters = query(1);
    parameters.set("export", "true");
    const file = await apiDownload(
      `/reports/${applied.report}?${parameters}`,
      auth.accessToken!,
    );
    const url = URL.createObjectURL(file);
    const link = document.createElement("a");
    link.href = url;
    link.download = `traceflow-${applied.report}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo exportar el reporte.";
  } finally {
    exporting.value = false;
  }
}
onMounted(load);
</script>
