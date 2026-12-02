<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">ADMINISTRACIÓN GLOBAL</p>
        <h1>Planes y versiones</h1>
      </div>
      <button
        v-if="canManage"
        class="clients-primary"
        type="button"
        :disabled="loading"
        @click="openCreate"
      >
        Crear plan
      </button>
    </header>
    <p v-if="message" class="form-message is-success" role="status">
      {{ message }}
    </p>
    <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
    <p class="section-note">
      Cada cambio de precio, límites o funcionalidades crea una versión nueva.
      Las versiones ya asignadas no se modifican.
    </p>
    <form class="clients-toolbar" @submit.prevent="applyFilters">
      <label class="client-field"
        >Buscar plan<input v-model.trim="search" type="search" maxlength="120"
      /></label>
      <label class="client-field"
        >Estado<select v-model="state">
          <option value="all">Todos</option>
          <option value="active">Activo</option>
          <option value="inactive">Inactivo</option>
        </select></label
      >
      <button class="modal-cancel" :disabled="loading">Buscar</button>
    </form>
    <p v-if="loading" role="status">Consultando planes…</p>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Plan</th>
            <th>Estado</th>
            <th>Última versión</th>
            <th>Precio mensual</th>
            <th>Versiones</th>
            <th>Acción</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="plan in plans" :key="plan.id">
            <td>
              {{ plan.name }}<small>{{ plan.code }}</small>
            </td>
            <td>{{ plan.status === "active" ? "Activo" : "Inactivo" }}</td>
            <td>v{{ plan.latest_version?.version ?? "—" }}</td>
            <td>
              {{
                plan.latest_version
                  ? money(plan.latest_version.price_monthly)
                  : "—"
              }}
            </td>
            <td>{{ plan.versions_count }}</td>
            <td class="client-actions">
              <button type="button" @click="selectPlan(plan.id)">
                Ver versiones
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="!plans.length" class="clients-state">
        No hay planes para esta consulta.
      </p>
    </div>
    <nav class="client-pagination" aria-label="Paginación de planes">
      <button
        :disabled="loading || page === 1"
        @click="
          page--;
          load();
        "
      >
        Anterior</button
      ><span>Página {{ page }} · {{ total }} planes</span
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
          <h2>{{ selected.name }}</h2>
          <p>{{ selected.description || "Sin descripción." }}</p>
        </div>
        <button
          v-if="canManage"
          class="modal-cancel"
          type="button"
          @click="openEdit"
        >
          Editar plan</button
        ><button class="modal-cancel" type="button" @click="selected = null">
          Cerrar detalle
        </button>
      </header>
      <header class="clients-heading">
        <h3>Versiones inmutables</h3>
        <button
          v-if="canManage"
          class="clients-primary"
          type="button"
          @click="openVersion"
        >
          Nueva versión
        </button>
      </header>
      <div class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th>Versión</th>
              <th>Precio</th>
              <th>Periodo</th>
              <th>Límites</th>
              <th>Funcionalidades</th>
              <th>Creada</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="version in selected.versions" :key="version.id">
              <td>v{{ version.version }}</td>
              <td>{{ money(version.price_monthly) }} / mes</td>
              <td>{{ billingLabel(version.billing_months) }}</td>
              <td>
                <small>Usuarios: {{ limitLabel(version.max_users) }}</small
                ><small
                  >Sucursales: {{ limitLabel(version.max_branches) }}</small
                ><small
                  >Productos: {{ limitLabel(version.max_products) }}</small
                >
              </td>
              <td>
                {{
                  version.features.map(featureLabel).join(", ") ||
                  "Solo administración"
                }}
              </td>
              <td>
                {{ new Date(version.created_at).toLocaleDateString("es-EC") }}
              </td>
            </tr>
          </tbody>
        </table>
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
import ActionForm, { type FormField } from "../components/ActionForm.vue";
import {
  platformRequest,
  type Page,
  type PlatformPlan,
  type PlatformPlanDetail,
} from "../services/platformService";
import { FEATURE_OPTIONS } from "../services/subscriptionService";
import { usePlatformStore } from "../stores/platformStore";

interface FormState {
  key: number;
  title: string;
  description?: string;
  fields: FormField[];
  initial: Record<string, unknown>;
  path: string;
  method: "POST" | "PUT";
  kind: "plan" | "edit" | "version";
}

const auth = usePlatformStore();
const canManage = computed(() => auth.profile?.role === "administrator");
const plans = ref<PlatformPlan[]>([]);
const selected = ref<PlatformPlanDetail | null>(null);
const page = ref(1);
const total = ref(0);
const search = ref("");
const state = ref("all");
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const message = ref("");
const formError = ref("");
const form = ref<FormState | null>(null);
let sequence = 0;
let detailSequence = 0;

const featureOptions: { value: string; label: string }[] = FEATURE_OPTIONS.map(
  (item) => ({
    value: item.value,
    label: item.label,
  }),
);
const featureLabels = new Map<string, string>(
  FEATURE_OPTIONS.map((item) => [item.value, item.label]),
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
function limitLabel(value: number | null): string {
  return value === null ? "Sin límite" : String(value);
}
function billingLabel(months: number): string {
  if (months === 1) return "Mensual";
  if (months === 12) return "Anual";
  return `Cada ${months} meses`;
}
function featureLabel(code: string): string {
  return featureLabels.get(code) ?? code;
}
function versionFields(includeCode: boolean): FormField[] {
  const fields: FormField[] = [];
  if (includeCode)
    fields.push(
      {
        name: "code",
        label: "Código técnico",
        required: true,
        min: 2,
        max: 60,
        hint: "Minúsculas, números, guion o guion bajo.",
      },
      {
        name: "name",
        label: "Nombre comercial",
        required: true,
        min: 2,
        max: 120,
      },
      {
        name: "description",
        label: "Descripción",
        type: "textarea",
        max: 255,
      },
    );
  fields.push(
    {
      name: "price_monthly",
      label: "Precio mensual (USD)",
      type: "number",
      required: true,
      min: 0,
      step: "0.01",
    },
    {
      name: "billing_months",
      label: "Periodo de facturación",
      type: "select",
      required: true,
      options: [
        { value: "1", label: "Mensual" },
        { value: "3", label: "Trimestral" },
        { value: "6", label: "Semestral" },
        { value: "12", label: "Anual" },
      ],
    },
    {
      name: "max_users",
      label: "Máximo de usuarios activos",
      type: "number",
      min: 1,
      hint: "Vacío significa sin límite.",
    },
    {
      name: "max_branches",
      label: "Máximo de sucursales activas",
      type: "number",
      min: 1,
      hint: "Vacío significa sin límite.",
    },
    {
      name: "max_products",
      label: "Máximo de productos activos",
      type: "number",
      min: 1,
      hint: "Vacío significa sin límite.",
    },
    {
      name: "features",
      label: "Funcionalidades incluidas",
      type: "multiple",
      required: true,
      options: featureOptions,
    },
  );
  return fields;
}
function show(
  title: string,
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
    fields: [...fields, reason],
    initial: { ...initial, reason: "" },
    path,
    method,
    kind,
  };
}
function openCreate() {
  show(
    "Crear plan y primera versión",
    versionFields(true),
    {
      code: "",
      name: "",
      description: "",
      price_monthly: "29.00",
      billing_months: "1",
      max_users: 5,
      max_branches: 2,
      max_products: 200,
      features: featureOptions.map((item) => item.value),
    },
    "/plans",
    "POST",
    "plan",
  );
}
function openEdit() {
  if (!selected.value) return;
  show(
    "Editar datos del plan",
    [
      {
        name: "name",
        label: "Nombre comercial",
        required: true,
        min: 2,
        max: 120,
      },
      {
        name: "description",
        label: "Descripción",
        type: "textarea",
        max: 255,
      },
      {
        name: "status",
        label: "Estado",
        type: "select",
        options: [
          { value: "active", label: "Activo" },
          { value: "inactive", label: "Inactivo" },
        ],
      },
    ],
    {
      name: selected.value.name,
      description: selected.value.description ?? "",
      status: selected.value.status,
    },
    `/plans/${selected.value.id}`,
    "PUT",
    "edit",
  );
}
function openVersion() {
  if (!selected.value) return;
  const latest = selected.value.versions[0];
  show(
    `Nueva versión de ${selected.value.name}`,
    versionFields(false),
    {
      price_monthly: latest?.price_monthly ?? "0.00",
      billing_months: String(latest?.billing_months ?? 1),
      max_users: latest?.max_users ?? "",
      max_branches: latest?.max_branches ?? "",
      max_products: latest?.max_products ?? "",
      features: latest?.features ?? featureOptions.map((item) => item.value),
    },
    `/plans/${selected.value.id}/versions`,
    "POST",
    "version",
  );
}
function nullableNumber(value: unknown): number | null {
  return value === "" || value === null || value === undefined
    ? null
    : Number(value);
}
function numeric(value: unknown): number {
  return Number(value);
}
async function load() {
  const seq = ++sequence;
  loading.value = true;
  error.value = "";
  try {
    const data = await platformRequest<Page<PlatformPlan>>(
      `/plans?${new URLSearchParams({
        page: String(page.value),
        search: search.value,
        state: state.value,
      })}`,
      auth.accessToken!,
    );
    if (seq === sequence) {
      plans.value = data.items;
      total.value = data.total;
    }
  } catch (e) {
    if (seq === sequence)
      error.value =
        e instanceof Error ? e.message : "No se pudieron cargar los planes.";
  } finally {
    if (seq === sequence) loading.value = false;
  }
}
function applyFilters() {
  page.value = 1;
  void load();
}
async function selectPlan(id: string) {
  const seq = ++detailSequence;
  error.value = "";
  try {
    const data = await platformRequest<PlatformPlanDetail>(
      `/plans/${id}`,
      auth.accessToken!,
    );
    if (seq === detailSequence) selected.value = data;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "No se pudo cargar el plan.";
  }
}
async function save(values: Record<string, unknown>) {
  if (!form.value || saving.value) return;
  const target = form.value;
  saving.value = true;
  formError.value = "";
  const body: Record<string, unknown> = { ...values };
  if (target.kind === "edit") {
    body.description = body.description || null;
  } else {
    body.price_monthly = String(body.price_monthly);
    body.billing_months = numeric(body.billing_months);
    body.max_users = nullableNumber(body.max_users);
    body.max_branches = nullableNumber(body.max_branches);
    body.max_products = nullableNumber(body.max_products);
    body.features = body.features ?? [];
    if (target.kind === "plan") body.description = body.description || null;
  }
  try {
    const result = await platformRequest<{ id?: string; plan_id?: string }>(
      target.path,
      auth.accessToken!,
      { method: target.method, body },
    );
    form.value = null;
    message.value =
      target.kind === "version"
        ? "Versión creada. Ya puede asignarse a una empresa."
        : "Plan guardado y auditado.";
    await load();
    const planId =
      target.kind === "version"
        ? result.plan_id
        : (result.id ?? selected.value?.id);
    if (planId) await selectPlan(planId);
  } catch (e) {
    formError.value =
      e instanceof Error ? e.message : "No se pudo guardar el plan.";
  } finally {
    saving.value = false;
  }
}
onMounted(load);
</script>
