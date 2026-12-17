<template>
  <div class="home-view">
    <header class="dashboard-heading">
      <div>
        <p class="eyebrow">TRACEFLOW · RESUMEN OPERATIVO</p>
        <h1>Panel de control</h1>
        <p>Ventas, margen y existencias de tus sucursales autorizadas.</p>
      </div>
      <div v-if="auth.hasPermission('reports:read')" class="dashboard-filters">
        <label
          >Sucursal<select v-model="branchId" :disabled="loading">
            <option value="">Todas las autorizadas</option>
            <option
              v-for="branch in overview?.branches ?? []"
              :key="branch.id"
              :value="branch.id"
            >
              {{ branch.name }}
            </option>
          </select></label
        >
        <label
          >Periodo<select v-model.number="days" :disabled="loading">
            <option :value="7">Últimos 7 días</option>
            <option :value="30">Últimos 30 días</option>
          </select></label
        >
      </div>
    </header>
    <template v-if="auth.hasPermission('reports:read')">
      <p v-if="loading" class="clients-state" role="status">
        Cargando indicadores…
      </p>
      <p v-if="dashboardError" class="client-message is-error" role="alert">
        {{ dashboardError }}
        <button type="button" @click="loadDashboard">Reintentar</button>
      </p>
      <template v-if="summary || overview">
        <section v-if="summary"
          class="dashboard-metrics"
          aria-label="Indicadores del comercio"
        >
          <article>
            <span>Ventas de hoy</span
            ><strong>{{ money(summary.today_sales) }}</strong>
          </article>
          <article>
            <span>Ventas del mes</span
            ><strong>{{ money(summary.month_sales) }}</strong>
          </article>
          <article>
            <span>Cuentas por cobrar</span
            ><strong>{{ money(summary.receivables) }}</strong>
          </article>
          <article>
            <span>Cuentas por pagar</span
            ><strong>{{ money(summary.payables) }}</strong>
          </article>
          <article>
            <span>Clientes activos del comercio</span
            ><strong>{{ summary.active_clients }}</strong>
          </article>
          <article>
            <span>Productos activos del comercio</span
            ><strong>{{ summary.active_products }}</strong>
          </article>
        </section>
        <section v-if="overview"
          class="dashboard-chart-grid"
          aria-label="Tendencias comerciales"
        >
          <DashboardChart
            eyebrow="VENTAS"
            title="Ventas netas"
            field="sales"
            :total="overview.sales_total ?? null"
            :points="overview.series ?? []"
          />
          <DashboardChart
            eyebrow="RENTABILIDAD"
            title="Margen bruto"
            field="gross_margin"
            :total="overview.gross_margin_total ?? null"
            :points="overview.series ?? []"
          />
        </section>
        <p v-if="overview" class="dashboard-footnote">
          Ventas agrupadas por fecha de factura y ajustadas por devoluciones
          acumuladas. Margen bruto antes de gastos e impuestos; no equivale a
          utilidad neta.
        </p>
        <section v-if="overview"
          class="workspace-section"
          aria-labelledby="stock-heading"
        >
          <div class="section-heading">
            <div>
              <p class="eyebrow">INVENTARIO POR SUCURSAL</p>
              <h2 id="stock-heading">Estado de existencias</h2>
            </div>
            <span>Producto × sucursal</span>
          </div>
          <div class="dashboard-stock-cards">
            <article class="dashboard-stock-card is-available">
              <span>Disponibles</span
              ><strong>{{ overview.stock_counts.available }}</strong
              ><small>Sobre el mínimo configurado</small>
            </article>
            <article class="dashboard-stock-card is-low">
              <span>En el límite</span
              ><strong>{{ overview.stock_counts.low }}</strong
              ><small>Hasta el mínimo configurado</small>
            </article>
            <article class="dashboard-stock-card is-out">
              <span>Agotados</span
              ><strong>{{ overview.stock_counts.out }}</strong
              ><small>Sin existencias</small>
            </article>
          </div>
          <p class="dashboard-footnote">
            El mínimo inicial de los productos nuevos es 10 unidades; cada
            producto y sucursal puede tener otro valor.
          </p>
          <div class="section-heading">
            <h3>Alertas prioritarias</h3>
            <span>Primeras 10 alertas</span>
          </div>
          <p v-if="overview.stock_alerts.length === 0" class="dashboard-empty">
            No hay productos agotados ni en el límite en las sucursales
            seleccionadas.
          </p>
          <div v-else class="dashboard-alert-list">
            <article
              v-for="alert in overview.stock_alerts"
              :key="`${alert.product_id}:${alert.branch_id}`"
              class="dashboard-alert"
              :class="alert.status === 'out' ? 'is-out' : 'is-low'"
            >
              <div>
                <strong>{{ alert.product_name }}</strong
                ><span
                  >{{ alert.branch_name }} · {{ alert.quantity }}
                  {{ alert.unit }} · mínimo {{ alert.minimum }}</span
                ><small>{{
                  alert.supplier_name
                    ? `Proveedor: ${alert.supplier_name}`
                    : "Sin proveedor asignado"
                }}</small>
              </div>
              <RouterLink
                v-if="auth.canAccessModule('catalog')"
                :to="{
                  name: 'catalog',
                  query: { product: alert.product_id, branch: alert.branch_id },
                }"
                >Ver producto <span aria-hidden="true">→</span></RouterLink
              >
            </article>
          </div>
        </section>
      </template>
    </template>
    <p v-else class="dashboard-empty">
      Tu cuenta no tiene permiso para consultar los reportes comerciales.
    </p>
    <section
      v-if="subscription"
      class="workspace-section"
      aria-labelledby="subscription-heading"
    >
      <div class="section-heading">
        <div>
          <p class="eyebrow">PLAN DEL COMERCIO</p>
          <h2 id="subscription-heading">Tu suscripción</h2>
        </div>
        <span
          class="status-pill"
          :class="`is-${subscription.effective_status}`"
          >{{ subscriptionStatus }}</span
        >
      </div>
      <p v-if="subscription.plan">
        {{ subscription.plan.name }} · versión
        {{ subscription.plan.version.version }} · vence
        {{ subscription.subscription?.ends_on }}
      </p>
      <p v-else>
        Este comercio no tiene una suscripción registrada y conserva acceso
        completo heredado.
      </p>
      <div class="dashboard-metrics" aria-label="Uso del plan">
        <article v-for="limit in subscription.limits" :key="limit.key">
          <span>{{ limit.label }}</span
          ><strong>{{ limit.used }}</strong
          ><small>{{
            limit.limit === null
              ? "Sin límite"
              : `de ${limit.limit} · ${limit.remaining} disponible(s)`
          }}</small>
        </article>
      </div>
    </section>
    <p v-if="subscriptionError" class="client-message is-error" role="status">
      {{ subscriptionError }}
    </p>
    <ReadinessCard />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import DashboardChart from "../components/DashboardChart.vue";
import ReadinessCard from "../components/ReadinessCard.vue";
import { useAuthStore } from "../stores/authStore";
import { useSystemStore } from "../stores/systemStore";
import { ApiError } from "../services/apiClient";
import {
  getDashboardOverview,
  getDashboardSummary,
  type DashboardOverview,
  type DashboardSummary,
} from "../services/reportsService";
import {
  getSubscription,
  type SubscriptionSummary,
} from "../services/subscriptionService";

const auth = useAuthStore();
const system = useSystemStore();
const summary = ref<DashboardSummary | null>(null);
const overview = ref<DashboardOverview | null>(null);
const subscription = ref<SubscriptionSummary | null>(null);
const dashboardError = ref("");
const subscriptionError = ref("");
const loading = ref(false);
const branchId = ref("");
const days = ref<7 | 30>(7);
const money = (value: string) =>
  new Intl.NumberFormat("es-EC", { style: "currency", currency: "USD" }).format(
    Number(value),
  );
const statusLabels: Record<string, string> = {
  unsubscribed: "Sin suscripción",
  active: "Activa",
  trial: "En prueba",
  past_due: "Pago pendiente",
  canceled: "Cancelada",
  expired: "Vencida",
};
const subscriptionStatus = computed(
  () => statusLabels[subscription.value?.effective_status ?? ""] ?? "",
);
let requestSequence = 0;
async function loadDashboard(): Promise<void> {
  const token = auth.accessToken;
  if (!token || !auth.hasPermission("reports:read")) return;
  const sequence = ++requestSequence;
  loading.value = true;
  dashboardError.value = "";
  try {
    const [newSummary, newOverview] = await Promise.allSettled([
      getDashboardSummary(token, branchId.value),
      getDashboardOverview(token, days.value, branchId.value),
    ]);
    if (sequence !== requestSequence) return;

    const summaryResult = newSummary as PromiseSettledResult<DashboardSummary>;
    const overviewResult = newOverview as PromiseSettledResult<DashboardOverview>;

    if (summaryResult.status === "fulfilled") {
      summary.value = summaryResult.value;
    } else {
      const summaryError = summaryResult.reason;
      console.error("Dashboard summary error:", summaryError);
      dashboardError.value =
        summaryError instanceof ApiError && summaryError.status === 422
          ? `Resumen: ${summaryError.message}`
          : summaryError instanceof Error
            ? `Resumen: ${summaryError.message}`
            : "Resumen: error desconocido";
    }

    if (overviewResult.status === "fulfilled") {
      overview.value = overviewResult.value;
    } else {
      const overviewError = overviewResult.reason;
      console.error("Dashboard overview error:", overviewError);
      if (!dashboardError.value) {
        dashboardError.value =
          overviewError instanceof ApiError && overviewError.status === 422
            ? `Indicadores: ${overviewError.message}`
            : overviewError instanceof Error
              ? `Indicadores: ${overviewError.message}`
              : "Indicadores: error desconocido";
      }
    }
  } catch (error) {
    if (sequence !== requestSequence) return;
    dashboardError.value =
      error instanceof Error ? error.message : "No se pudo cargar el panel.";
    summary.value = null;
    overview.value = null;
  } finally {
    if (sequence === requestSequence) loading.value = false;
  }
}
watch([branchId, days], () => void loadDashboard());
onMounted(() => {
  console.log("HomeView: API base URL:", (import.meta as any).env.VITE_API_BASE_URL ?? "/api/v1");
  void system.refreshReadiness();
  void loadDashboard();
  if (auth.accessToken)
    void getSubscription(auth.accessToken)
      .then((data) => {
        subscription.value = data;
      })
      .catch((error: unknown) => {
        subscriptionError.value =
          error instanceof Error
            ? error.message
            : "No se pudo cargar la suscripción.";
      });
});
</script>
