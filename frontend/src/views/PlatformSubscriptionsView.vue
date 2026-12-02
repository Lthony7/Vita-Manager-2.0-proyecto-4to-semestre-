<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">ADMINISTRACIÓN GLOBAL</p>
        <h1>Suscripciones</h1>
      </div>
      <button
        class="modal-cancel"
        type="button"
        :disabled="loading"
        @click="load"
      >
        Actualizar
      </button>
    </header>
    <p v-if="message" class="form-message is-success" role="status">
      {{ message }}
    </p>
    <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
    <p class="section-note">
      La renovación es administrativa: esta entrega no cobra ni renueva
      automáticamente. Usa «Renovar» para generar el siguiente periodo.
    </p>
    <form class="clients-toolbar" @submit.prevent="applyFilters">
      <label class="client-field"
        >Buscar empresa<input
          v-model.trim="search"
          type="search"
          maxlength="180"
      /></label>
      <label class="client-field"
        >Estado<select v-model="state">
          <option value="all">Todos</option>
          <option value="active">Activa</option>
          <option value="trial">En prueba</option>
          <option value="past_due">Pago pendiente</option>
          <option value="canceled">Cancelada</option>
          <option value="expired">Vencida</option>
        </select></label
      >
      <label class="client-field"
        >Plan<select v-model="planFilter">
          <option value="">Todos</option>
          <option v-for="plan in plans" :key="plan.id" :value="plan.id">
            {{ plan.name }}
          </option>
        </select></label
      >
      <button class="modal-cancel" :disabled="loading">Buscar</button>
    </form>
    <p v-if="loading" role="status">Consultando suscripciones…</p>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Empresa</th>
            <th>Plan</th>
            <th>Estado</th>
            <th>Vigencia</th>
            <th>Renovación prevista</th>
            <th>Acción</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in subscriptions" :key="row.id">
            <td>{{ row.company_name }}</td>
            <td>
              {{ row.plan_name }}<small>v{{ row.plan_version }}</small>
            </td>
            <td>
              <span :class="['status-pill', `is-${row.status}`]">{{
                statusLabel(row.status)
              }}</span>
            </td>
            <td>{{ row.starts_on }} → {{ row.ends_on }}</td>
            <td>
              {{
                row.cancel_at_period_end
                  ? "Cancela al vencer"
                  : row.auto_renew
                    ? "Automática"
                    : "Manual"
              }}
            </td>
            <td class="client-actions">
              <button type="button" @click="selectCompany(row.company_id)">
                Gestionar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="!subscriptions.length" class="clients-state">
        No hay suscripciones para esta consulta. Las empresas sin suscripción
        conservan acceso completo heredado y pueden asignarse desde su ficha.
      </p>
    </div>
    <nav class="client-pagination" aria-label="Paginación de suscripciones">
      <button
        :disabled="loading || page === 1"
        @click="
          page--;
          load();
        "
      >
        Anterior</button
      ><span>Página {{ page }} · {{ total }} suscripciones</span
      ><button
        :disabled="loading || page * 20 >= total"
        @click="
          page++;
          load();
        "
      >
        Siguiente
      </button>
    </nav>

    <section v-if="selected" class="saas-section">
      <header class="clients-heading">
        <div>
          <h2>{{ selected.company_name ?? "Empresa" }}</h2>
          <p>
            Estado efectivo:
            <span :class="['status-pill', `is-${selected.effective_status}`]">{{
              statusLabel(selected.effective_status)
            }}</span>
          </p>
        </div>
        <button class="modal-cancel" type="button" @click="selected = null">
          Cerrar detalle
        </button>
      </header>
      <p v-if="!selected.allowed" class="form-message is-error" role="alert">
        El acceso comercial está bloqueado por la suscripción. Renovar o
        reactivar restablece el acceso.
      </p>
      <div class="detail-grid">
        <article>
          <h3>Plan vigente</h3>
          <p v-if="selected.plan">
            {{ selected.plan.name }} · versión
            {{ selected.plan.version.version }}
          </p>
          <p v-else>Sin suscripción registrada.</p>
          <p v-if="selected.subscription">
            {{ selected.subscription.starts_on }} →
            {{ selected.subscription.ends_on }}
          </p>
        </article>
        <article>
          <h3>Acciones</h3>
          <div v-if="canManage" class="action-row">
            <button class="clients-primary" type="button" @click="openAssign">
              {{ selected.plan ? "Cambiar plan" : "Asignar plan" }}
            </button>
            <button
              class="modal-cancel"
              type="button"
              :disabled="!selected.subscription"
              @click="openRenew"
            >
              Renovar
            </button>
            <button
              class="modal-cancel"
              type="button"
              :disabled="!selected.subscription || !selected.allowed"
              @click="openCancel"
            >
              Cancelar
            </button>
          </div>
          <p v-else class="section-note">
            El perfil auditor solo puede consultar.
          </p>
        </article>
      </div>
      <h3>Límites y uso</h3>
      <div class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th>Recurso</th>
              <th>Uso</th>
              <th>Límite</th>
              <th>Disponible</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="limit in selected.limits" :key="limit.key">
              <td>{{ limit.label }}</td>
              <td>{{ limit.used }}</td>
              <td>{{ limit.limit === null ? "Sin límite" : limit.limit }}</td>
              <td>{{ limit.remaining === null ? "—" : limit.remaining }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <h3>Funcionalidades efectivas</h3>
      <p>{{ enabledFeatures }}</p>
      <h3>Periodos registrados</h3>
      <div class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th>Inicio</th>
              <th>Fin</th>
              <th>Importe</th>
              <th>Estado</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="period in selected.periods" :key="period.id">
              <td>{{ period.starts_on }}</td>
              <td>{{ period.ends_on }}</td>
              <td>{{ money(period.amount) }} {{ period.currency }}</td>
              <td>{{ periodLabel(period.status) }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!selected.periods.length" class="clients-state">
          Todavía no hay periodos facturados.
        </p>
      </div>
    </section>

    <ActionForm
      v-if="form"
      :key="form.key"
      :title="form.title"
      :description="form.description"
      :fields="form.fields"
      :initial="form.initial"
      :busy="saving"
      :error="formError"
      @close="form = null"
      @save="save"
    />
  </section>
</template>
<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import ActionForm, { type FormField } from "../components/ActionForm.vue";
import {
  platformRequest,
  type Page,
  type PlatformPlan,
  type PlatformSubscriptionRow,
  type SubscriptionSummary,
} from "../services/platformService";
import type { PlanVersionOption } from "../services/subscriptionService";
import { usePlatformStore } from "../stores/platformStore";

interface FormState {
  key: number;
  title: string;
  description?: string;
  fields: FormField[];
  initial: Record<string, unknown>;
  path: string;
  method: "POST" | "PUT";
  kind: "assign" | "renew" | "cancel";
}

const auth = usePlatformStore();
const route = useRoute();
const canManage = computed(() => auth.profile?.role === "administrator");
const subscriptions = ref<PlatformSubscriptionRow[]>([]);
const plans = ref<PlatformPlan[]>([]);
const versions = ref<PlanVersionOption[]>([]);
const selected = ref<SubscriptionSummary | null>(null);
const page = ref(1);
const total = ref(0);
const search = ref("");
const state = ref("all");
const planFilter = ref("");
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const message = ref("");
const formError = ref("");
const form = ref<FormState | null>(null);
let sequence = 0;
let detailSequence = 0;

const statusLabels: Record<string, string> = {
  unsubscribed: "Sin suscripción",
  active: "Activa",
  trial: "En prueba",
  past_due: "Pago pendiente",
  canceled: "Cancelada",
  expired: "Vencida",
};
const periodLabels: Record<string, string> = {
  current: "Vigente",
  closed: "Cerrado",
  canceled: "Cancelado",
};
const enabledFeatures = computed(
  () =>
    selected.value?.features
      .filter((feature) => feature.enabled)
      .map((feature) => feature.name)
      .join(", ") || "Solo administración",
);
const reason: FormField = {
  name: "reason",
  label: "Motivo del cambio",
  type: "textarea",
  required: true,
  min: 5,
  max: 240,
};

function money(value: string): string {
  return new Intl.NumberFormat("es-EC", {
    style: "currency",
    currency: "USD",
  }).format(Number(value));
}
function statusLabel(value: string): string {
  return statusLabels[value] ?? value;
}
function periodLabel(value: string): string {
  return periodLabels[value] ?? value;
}
function today(): string {
  return new Date().toISOString().slice(0, 10);
}
function show(
  title: string,
  description: string,
  fields: FormField[],
  initial: Record<string, unknown>,
  path: string,
  method: "POST" | "PUT",
  kind: FormState["kind"],
) {
  formError.value = "";
  form.value = {
    key: Date.now(),
    title,
    description,
    fields: [...fields, reason],
    initial: { ...initial, reason: "" },
    path,
    method,
    kind,
  };
}
function openAssign() {
  if (!selected.value) return;
  if (!versions.value.length) {
    error.value =
      "No hay versiones de plan disponibles. Crea un plan activo primero.";
    return;
  }
  show(
    selected.value.plan ? "Cambiar plan" : "Asignar plan",
    "El nuevo periodo inicia en la fecha indicada. Un cambio el mismo día actualiza el periodo vigente.",
    [
      {
        name: "plan_version_id",
        label: "Plan y versión",
        type: "select",
        required: true,
        options: versions.value.map((version) => ({
          value: version.id,
          label: `${version.plan_name} · v${version.version} — ${money(
            version.price_monthly,
          )}/mes`,
        })),
      },
      {
        name: "starts_on",
        label: "Inicio del periodo",
        type: "date",
        required: true,
      },
      {
        name: "status",
        label: "Estado inicial",
        type: "select",
        required: true,
        options: [
          { value: "active", label: "Activa" },
          { value: "trial", label: "En prueba" },
          { value: "past_due", label: "Pago pendiente" },
        ],
      },
      {
        name: "auto_renew",
        label: "Renovación prevista",
        type: "select",
        options: [
          { value: "true", label: "Automática" },
          { value: "false", label: "Manual" },
        ],
      },
    ],
    {
      plan_version_id: versions.value[0]?.id ?? "",
      starts_on: today(),
      status: "active",
      auto_renew: "true",
    },
    `/companies/${selected.value.company_id}/subscription`,
    "PUT",
    "assign",
  );
}
function openRenew() {
  if (!selected.value) return;
  show(
    "Renovar suscripción",
    "Se genera el siguiente periodo con la versión de plan vigente.",
    [],
    {},
    `/companies/${selected.value.company_id}/subscription/renew`,
    "POST",
    "renew",
  );
}
function openCancel() {
  if (!selected.value) return;
  show(
    "Cancelar suscripción",
    "La cancelación al vencimiento conserva el acceso hasta el final del periodo. La cancelación inmediata bloquea el acceso comercial.",
    [
      {
        name: "immediate",
        label: "Tipo de cancelación",
        type: "select",
        options: [
          { value: "false", label: "Al vencimiento del periodo" },
          { value: "true", label: "Inmediata" },
        ],
      },
    ],
    { immediate: "false" },
    `/companies/${selected.value.company_id}/subscription/cancel`,
    "POST",
    "cancel",
  );
}
async function load() {
  const seq = ++sequence;
  loading.value = true;
  error.value = "";
  try {
    const query = new URLSearchParams({
      page: String(page.value),
      search: search.value,
      state: state.value,
    });
    if (planFilter.value) query.set("plan_id", planFilter.value);
    const data = await platformRequest<Page<PlatformSubscriptionRow>>(
      `/subscriptions?${query}`,
      auth.accessToken!,
    );
    if (seq === sequence) {
      subscriptions.value = data.items;
      total.value = data.total;
    }
  } catch (e) {
    if (seq === sequence)
      error.value =
        e instanceof Error
          ? e.message
          : "No se pudieron cargar las suscripciones.";
  } finally {
    if (seq === sequence) loading.value = false;
  }
}
async function loadCatalog() {
  try {
    const [planData, versionData] = await Promise.all([
      platformRequest<Page<PlatformPlan>>(
        "/plans?state=active&page=1",
        auth.accessToken!,
      ),
      platformRequest<{ items: PlanVersionOption[] }>(
        "/plans/versions/available",
        auth.accessToken!,
      ),
    ]);
    plans.value = planData.items;
    versions.value = versionData.items;
  } catch (e) {
    error.value =
      e instanceof Error
        ? e.message
        : "No se pudo cargar el catálogo de planes.";
  }
}
function applyFilters() {
  page.value = 1;
  void load();
}
async function selectCompany(companyId: string) {
  const seq = ++detailSequence;
  error.value = "";
  try {
    const data = await platformRequest<SubscriptionSummary>(
      `/companies/${companyId}/subscription`,
      auth.accessToken!,
    );
    if (seq === detailSequence) selected.value = data;
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo cargar la suscripción.";
  }
}
async function save(values: Record<string, unknown>) {
  if (!form.value || saving.value) return;
  const target = form.value;
  const companyId = selected.value?.company_id;
  if (!companyId) return;
  saving.value = true;
  formError.value = "";
  const body: Record<string, unknown> = { ...values };
  if (target.kind === "assign") body.auto_renew = body.auto_renew === "true";
  if (target.kind === "cancel") body.immediate = body.immediate === "true";
  try {
    await platformRequest(target.path, auth.accessToken!, {
      method: target.method,
      body,
    });
    form.value = null;
    message.value = "Suscripción actualizada y auditada.";
    await Promise.all([load(), selectCompany(companyId)]);
  } catch (e) {
    formError.value =
      e instanceof Error ? e.message : "No se pudo actualizar la suscripción.";
  } finally {
    saving.value = false;
  }
}
onMounted(async () => {
  await loadCatalog();
  await load();
  const company = route.query.company;
  if (typeof company === "string" && company) await selectCompany(company);
});
</script>
