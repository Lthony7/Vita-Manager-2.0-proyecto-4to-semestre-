<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">ADMINISTRACIÓN GLOBAL</p>
        <h1>{{ titles[section] }}</h1>
      </div>
      <button
        class="modal-cancel"
        type="button"
        :disabled="loading || saving"
        @click="load"
      >
        Actualizar
      </button>
      <button
        v-if="section === 'access' && canManage"
        class="clients-primary"
        type="button"
        :disabled="loading"
        @click="openGrant"
      >
        Habilitar acceso
      </button>
    </header>
    <p v-if="message" class="form-message is-success" role="status">
      {{ message }}
    </p>
    <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
    <form
      v-if="section === 'companies'"
      class="clients-toolbar"
      @submit.prevent="applyFilters"
    >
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
          <option value="suspended">Suspendida</option>
        </select></label
      >
      <button class="modal-cancel" :disabled="loading">Buscar</button>
    </form>
    <form
      v-if="section === 'audit'"
      class="clients-toolbar"
      @submit.prevent="applyFilters"
    >
      <label class="client-field"
        >Acción<select v-model="action">
          <option value="all">Todas</option>
          <option v-for="(label, key) in actions" :key="key" :value="key">
            {{ label }}
          </option>
        </select></label
      >
      <button class="modal-cancel" :disabled="loading">Filtrar</button>
    </form>
    <p v-if="loading" role="status">Consultando datos de la plataforma…</p>
    <template v-else-if="!error">
      <section
        v-if="section === 'overview' && overview"
        class="dashboard-metrics"
        aria-label="Resumen global"
      >
        <article v-for="(label, key) in metrics" :key="key">
          <span>{{ label }}</span
          ><strong>{{ metricValue(key) }}</strong>
        </article>
      </section>
      <div v-else class="clients-table-wrap">
        <table v-if="section === 'companies'" class="clients-table">
          <thead>
            <tr>
              <th>Empresa</th>
              <th>Estado</th>
              <th>Sucursales registradas</th>
              <th>Membresías activas</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="company in companies" :key="company.id">
              <td>
                <strong>{{ company.legal_name }}</strong
                ><small>{{ company.trade_name }}</small>
              </td>
              <td>
                {{ company.status === "active" ? "Activa" : "Suspendida" }}
              </td>
              <td>{{ company.branches }}</td>
              <td>{{ company.active_memberships }}</td>
            </tr>
          </tbody>
        </table>
        <table v-if="section === 'access'" class="clients-table">
          <thead>
            <tr>
              <th>Cuenta</th>
              <th>Perfil global</th>
              <th>Estado</th>
              <th v-if="canManage">Acción</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="account in accounts" :key="account.user_id">
              <td>
                <strong>{{ account.full_name }}</strong
                ><small>{{ account.email }}</small>
              </td>
              <td>{{ roles[account.role] }}</td>
              <td>
                {{
                  !account.user_active
                    ? "Identidad desactivada"
                    : account.is_active
                      ? "Activo"
                      : "Suspendido"
                }}
              </td>
              <td v-if="canManage" class="client-actions">
                <span v-if="account.user_id === auth.profile?.user_id"
                  >Tu cuenta</span
                ><button v-else type="button" @click="openEdit(account)">
                  Editar acceso
                </button>
              </td>
            </tr>
          </tbody>
        </table>
        <table v-if="section === 'audit'" class="clients-table">
          <thead>
            <tr>
              <th>Fecha</th>
              <th>Actor</th>
              <th>Acción</th>
              <th>Motivo y cambio</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="event in events" :key="event.id">
              <td>{{ new Date(event.created_at).toLocaleString("es-EC") }}</td>
              <td>
                {{
                  event.source === "operator_cli"
                    ? "Operador del servidor"
                    : event.actor_name || "Cuenta registrada"
                }}
              </td>
              <td>
                {{ actions[event.action] || event.action
                }}<small>{{ event.entity_type }}: {{ event.entity_id }}</small>
              </td>
              <td>
                {{ event.reason
                }}<small v-if="event.details.after"
                  >{{
                    event.details.before
                      ? describe(event.details.before)
                      : "Sin acceso global"
                  }}
                  → {{ describe(event.details.after) }}</small
                >
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="total === 0" class="clients-state">
          No hay registros para esta consulta.
        </p>
      </div>
      <nav
        v-if="section !== 'overview'"
        class="client-pagination"
        aria-label="Paginación"
      >
        <button type="button" :disabled="page <= 1" @click="changePage(-1)">
          Anterior</button
        ><span
          >Página {{ page }} de {{ Math.max(1, Math.ceil(total / 20)) }} ·
          {{ total }} registros</span
        ><button
          type="button"
          :disabled="page * 20 >= total"
          @click="changePage(1)"
        >
          Siguiente
        </button>
      </nav>
    </template>
    <div
      v-if="formOpen"
      class="client-modal-backdrop"
      @click.self="!saving && (formOpen = false)"
    >
      <form
        class="client-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="platform-access-title"
        @submit.prevent="save"
        @keydown.esc="!saving && (formOpen = false)"
      >
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          :disabled="saving"
          @click="formOpen = false"
        >
          ×
        </button>
        <h2 id="platform-access-title">
          {{ editing ? "Editar acceso global" : "Habilitar cuenta existente" }}
        </h2>
        <p>
          Este permiso administra TraceFlow. La cuenta debe existir; los cambios
          quedan auditados y revocan sus sesiones globales anteriores.
        </p>
        <label class="client-field"
          >Correo<input
            v-model.trim="form.email"
            type="email"
            maxlength="254"
            required
            :disabled="Boolean(editing) || saving"
        /></label>
        <label class="client-field"
          >Perfil<select v-model="form.role" :disabled="saving">
            <option value="administrator">Administrador de plataforma</option>
            <option value="auditor">Auditor de solo lectura</option>
          </select></label
        >
        <label class="client-field"
          >Estado<select v-model="form.is_active" :disabled="saving">
            <option :value="true">Activo</option>
            <option :value="false">Suspendido</option>
          </select></label
        >
        <label class="client-field"
          >Motivo<textarea
            v-model.trim="form.reason"
            minlength="5"
            maxlength="240"
            required
            :disabled="saving"
          ></textarea>
        </label>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="formOpen = false"
          >
            Cancelar</button
          ><button class="clients-primary" :disabled="saving">
            {{ saving ? "Guardando…" : "Confirmar acceso global" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>
<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRoute } from "vue-router";
import {
  platformRequest,
  type Page,
  type PlatformAccessRecord,
  type PlatformCompany,
  type PlatformAudit,
  type PlatformOverview,
  type PlatformRole,
} from "../services/platformService";
import { usePlatformStore } from "../stores/platformStore";
const auth = usePlatformStore(),
  route = useRoute();
const section = computed(() =>
  String(route.meta.platformSection ?? "overview"),
);
const canManage = computed(() => auth.profile?.role === "administrator");
const roles = { administrator: "Administrador", auditor: "Auditor" };
const titles: Record<string, string> = {
  overview: "Resumen global",
  companies: "Empresas registradas",
  access: "Accesos globales",
  audit: "Historial de plataforma",
};
const metrics: Record<string, string> = {
  companies: "Empresas registradas",
  active_companies: "Empresas activas",
  active_branches: "Sucursales activas",
  active_platform_accounts: "Accesos globales activos",
  active_subscriptions: "Suscripciones activas",
  expiring_30_days: "Vencen en 30 días",
  companies_without_subscription: "Empresas sin suscripción",
  monthly_recurring_revenue: "Ingreso recurrente mensual",
};
const actions: Record<string, string> = {
  access_granted: "Acceso habilitado",
  access_updated: "Acceso actualizado",
  login_succeeded: "Inicio de sesión",
  sessions_revoked: "Sesiones cerradas",
  plan_created: "Plan creado",
  plan_updated: "Plan actualizado",
  plan_version_created: "Versión de plan creada",
  subscription_assigned: "Suscripción asignada",
  subscription_renewed: "Suscripción renovada",
  subscription_canceled: "Suscripción cancelada",
  company_created: "Empresa creada",
  company_updated: "Empresa actualizada",
  branch_saved: "Sucursal guardada",
  membership_saved: "Membresía guardada",
};
const overview = ref<PlatformOverview | null>(null),
  companies = ref<PlatformCompany[]>([]),
  accounts = ref<PlatformAccessRecord[]>([]),
  events = ref<PlatformAudit[]>([]);
const page = ref(1),
  total = ref(0),
  loading = ref(false),
  saving = ref(false),
  error = ref(""),
  message = ref(""),
  formError = ref(""),
  formOpen = ref(false),
  editing = ref<string | null>(null);
const search = ref(""),
  state = ref("all"),
  action = ref("all");
let filters = { search: "", state: "all", action: "all" },
  sequence = 0;
const form = reactive({
  email: "",
  role: "auditor" as PlatformRole,
  is_active: true,
  reason: "",
});
const describe = (value: { role: PlatformRole; is_active: boolean }) =>
  `${roles[value.role]} · ${value.is_active ? "Activo" : "Suspendido"}`;
function metricValue(key: string): string {
  if (!overview.value) return "—";
  if (key === "monthly_recurring_revenue")
    return new Intl.NumberFormat("es-EC", {
      style: "currency",
      currency: "USD",
    }).format(Number(overview.value.monthly_recurring_revenue));
  const value = overview.value[key as keyof PlatformOverview];
  return typeof value === "number" ? String(value) : "—";
}
async function load() {
  if (!auth.accessToken) return;
  const request = ++sequence,
    current = section.value;
  loading.value = true;
  error.value = "";
  const query = new URLSearchParams({ page: String(page.value) });
  if (current === "companies") {
    query.set("search", filters.search);
    query.set("state", filters.state);
  }
  if (current === "audit") query.set("action", filters.action);
  try {
    if (current === "overview") {
      const data = await platformRequest<PlatformOverview>(
        "/overview",
        auth.accessToken,
      );
      if (request === sequence) overview.value = data;
    } else {
      const path = current === "access" ? "administrators" : current;
      const data = await platformRequest<
        Page<PlatformCompany | PlatformAccessRecord | PlatformAudit>
      >(`/${path}?${query}`, auth.accessToken);
      if (request !== sequence) return;
      total.value = data.total;
      if (current === "companies")
        companies.value = data.items as PlatformCompany[];
      if (current === "access")
        accounts.value = data.items as PlatformAccessRecord[];
      if (current === "audit") events.value = data.items as PlatformAudit[];
    }
  } catch (e) {
    if (request === sequence)
      error.value =
        e instanceof Error ? e.message : "No se pudo cargar la información.";
  } finally {
    if (request === sequence) loading.value = false;
  }
}
function applyFilters() {
  filters = { search: search.value, state: state.value, action: action.value };
  page.value = 1;
  void load();
}
function changePage(delta: number) {
  page.value += delta;
  void load();
}
function openGrant() {
  editing.value = null;
  Object.assign(form, {
    email: "",
    role: "auditor",
    is_active: true,
    reason: "",
  });
  formError.value = "";
  formOpen.value = true;
}
function openEdit(account: PlatformAccessRecord) {
  editing.value = account.user_id;
  Object.assign(form, {
    email: account.email,
    role: account.role,
    is_active: account.is_active,
    reason: "",
  });
  formError.value = "";
  formOpen.value = true;
}
async function save() {
  if (saving.value || !auth.accessToken) return;
  saving.value = true;
  formError.value = "";
  message.value = "";
  try {
    const body = {
      role: form.role,
      is_active: form.is_active,
      reason: form.reason,
    };
    await platformRequest(
      editing.value ? `/administrators/${editing.value}` : "/administrators",
      auth.accessToken,
      {
        method: editing.value ? "PUT" : "POST",
        body: editing.value ? body : { ...body, email: form.email },
      },
    );
    formOpen.value = false;
    message.value = "Acceso global guardado y auditado.";
    await load();
  } catch (e) {
    formError.value =
      e instanceof Error ? e.message : "No se pudo guardar el acceso.";
  } finally {
    saving.value = false;
  }
}
watch(
  section,
  () => {
    page.value = 1;
    message.value = "";
    formOpen.value = false;
    void load();
  },
  { immediate: true },
);
</script>
