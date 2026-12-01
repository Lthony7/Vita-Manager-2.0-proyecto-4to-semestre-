<template>
  <div class="home-view">
    <section class="welcome-block">
      <div>
        <p class="eyebrow">ESPACIO DE TRABAJO · TRACEFLOW</p>
        <h1>Tu gestión comercial empieza aquí.</h1>
        <p class="welcome-copy">
          TraceFlow reúne las operaciones del comercio en un espacio conectado a
          tus datos reales.
        </p>
      </div>
      <div class="welcome-brand-art">
        <img src="/brand/traceflow-logo.svg" alt="" />
      </div>
    </section>

    <ReadinessCard />

    <section
      v-if="auth.hasPermission('reports:read')"
      class="dashboard-metrics"
      aria-label="Resumen del comercio"
    >
      <article>
        <span>Ventas de hoy</span
        ><strong>{{ summary ? money(summary.today_sales) : "—" }}</strong>
      </article>
      <article>
        <span>Ventas del mes</span
        ><strong>{{ summary ? money(summary.month_sales) : "—" }}</strong>
      </article>
      <article>
        <span>Cuentas por cobrar</span
        ><strong>{{ summary ? money(summary.receivables) : "—" }}</strong>
      </article>
      <article>
        <span>Cuentas por pagar</span
        ><strong>{{ summary ? money(summary.payables) : "—" }}</strong>
      </article>
      <article>
        <span>Productos con stock bajo</span
        ><strong>{{ summary?.low_stock_products ?? "—" }}</strong>
      </article>
      <article>
        <span>Clientes activos</span
        ><strong>{{ summary?.active_clients ?? "—" }}</strong>
      </article>
    </section>
    <p v-if="summaryError" class="client-message is-error" role="status">
      {{ summaryError }}
    </p>

    <section class="workspace-section" aria-labelledby="workspace-heading">
      <div class="section-heading">
        <div>
          <p class="eyebrow">OPERACIÓN COMERCIAL</p>
          <h2 id="workspace-heading">Tu espacio de trabajo</h2>
        </div>
        <span class="section-note">Módulos disponibles en esta entrega</span>
      </div>
      <RouterLink
        v-if="auth.canAccessModule('clients')"
        class="workspace-card"
        to="/clientes"
      >
        <div class="workspace-card-icon" aria-hidden="true">♧</div>
        <div class="workspace-card-copy">
          <h3>Clientes</h3>
          <p>
            Consulta, busca y mantiene actualizado el directorio de clientes de
            tu comercio.
          </p>
        </div>
        <span class="workspace-card-action"
          >Abrir módulo <span aria-hidden="true">→</span></span
        >
      </RouterLink>
      <RouterLink
        v-if="auth.canAccessModule('catalog')"
        class="workspace-card"
        to="/catalogo"
      >
        <div class="workspace-card-icon" aria-hidden="true">▦</div>
        <div class="workspace-card-copy">
          <h3>Productos, categorías e inventario</h3>
          <p>
            Administra el catálogo, proveedores y movimientos de existencias por
            sucursal.
          </p>
        </div>
        <span class="workspace-card-action"
          >Abrir módulo <span aria-hidden="true">→</span></span
        >
      </RouterLink>
      <RouterLink
        v-if="auth.canAccessModule('sales')"
        class="workspace-card"
        to="/ventas"
      >
        <div class="workspace-card-icon" aria-hidden="true">＄</div>
        <div class="workspace-card-copy">
          <h3>Ventas y facturas</h3>
          <p>
            Registra ventas con control de existencias, saldos pendientes y
            pagos.
          </p>
        </div>
        <span class="workspace-card-action"
          >Abrir módulo <span aria-hidden="true">→</span></span
        >
      </RouterLink>
      <RouterLink
        v-if="auth.canAccessModule('cash')"
        class="workspace-card"
        to="/caja"
      >
        <div class="workspace-card-icon" aria-hidden="true">▣</div>
        <div class="workspace-card-copy">
          <h3>Caja</h3>
          <p>
            Abre la caja por sucursal, registra movimientos y realiza el cierre.
          </p>
        </div>
        <span class="workspace-card-action"
          >Abrir módulo <span aria-hidden="true">→</span></span
        >
      </RouterLink>
      <RouterLink
        v-if="auth.canAccessModule('purchases')"
        class="workspace-card"
        to="/compras"
      >
        <div class="workspace-card-icon" aria-hidden="true">▤</div>
        <div class="workspace-card-copy">
          <h3>Compras y proveedores</h3>
          <p>
            Registra compras, recibe inventario con trazabilidad y controla los
            saldos pendientes a proveedores.
          </p>
        </div>
        <span class="workspace-card-action"
          >Abrir módulo <span aria-hidden="true">→</span></span
        >
      </RouterLink>
      <RouterLink
        v-if="auth.canAccessModule('expenses')"
        class="workspace-card"
        to="/gastos"
      >
        <div class="workspace-card-icon" aria-hidden="true">−</div>
        <div class="workspace-card-copy">
          <h3>Gastos</h3>
          <p>
            Clasifica egresos por sucursal y deja el comprobante enlazado a la
            caja.
          </p>
        </div>
        <span class="workspace-card-action"
          >Abrir módulo <span aria-hidden="true">→</span></span
        >
      </RouterLink>
      <p class="migration-note">
        La administración de usuarios y roles, las anulaciones con reversa, los
        reportes ampliados y la suscripción se incorporarán en las siguientes
        entregas.
      </p>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import ReadinessCard from "../components/ReadinessCard.vue";
import { useAuthStore } from "../stores/authStore";
import { useSystemStore } from "../stores/systemStore";
import {
  getDashboardSummary,
  type DashboardSummary,
} from "../services/reportsService";

const auth = useAuthStore();
const system = useSystemStore();
const summary = ref<DashboardSummary | null>(null);
const summaryError = ref("");
const money = (value: string) =>
  new Intl.NumberFormat("es-EC", { style: "currency", currency: "USD" }).format(
    Number(value),
  );
onMounted(() => {
  void system.refreshReadiness();
  if (auth.accessToken && auth.hasPermission("reports:read"))
    void getDashboardSummary(auth.accessToken)
      .then((data) => {
        summary.value = data;
      })
      .catch((error: unknown) => {
        summaryError.value =
          error instanceof Error
            ? error.message
            : "No se pudo cargar el resumen.";
      });
});
</script>
