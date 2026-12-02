<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">ADMINISTRACIÓN GLOBAL</p>
        <h1>Empresas y accesos</h1>
      </div>
      <button v-if="manage" class="clients-primary" @click="openCompany()">
        Crear empresa
      </button>
    </header>
    <p v-if="message" class="form-message is-success" role="status">
      {{ message }}
    </p>
    <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
    <form
      class="clients-toolbar"
      @submit.prevent="
        page = 1;
        load();
      "
    >
      <label class="client-field"
        >Buscar empresa<input
          v-model="search"
          maxlength="180"
          type="search" /></label
      ><label class="client-field"
        >Estado<select v-model="state">
          <option value="all">Todos</option>
          <option value="active">Activa</option>
          <option value="suspended">Suspendida</option>
        </select></label
      ><button class="modal-cancel" :disabled="loading">Buscar</button>
    </form>
    <p v-if="loading" role="status">Consultando empresas…</p>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Empresa</th>
            <th>Estado</th>
            <th>Sucursales</th>
            <th>Suscripción</th>
            <th>Acción</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in companies" :key="c.id">
            <td>
              {{ c.legal_name }}<small>{{ c.trade_name }}</small>
            </td>
            <td>{{ c.status === "active" ? "Activa" : "Suspendida" }}</td>
            <td>{{ c.branches }}</td>
            <td>
              <span v-if="c.subscription_status === 'unsubscribed'"
                >Sin suscripción</span
              ><span v-else
                >{{ c.plan_name
                }}<small
                  >{{ statusLabel(c.subscription_status) }} · vence
                  {{ c.ends_on }}</small
                ></span
              >
            </td>
            <td class="client-actions">
              <button @click="selectCompany(c.id)">
                Administrar / consultar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="!companies.length" class="clients-state">
        No hay empresas para esta consulta.
      </p>
    </div>
    <nav class="client-pagination" aria-label="Paginación de empresas">
      <button
        :disabled="loading || page === 1"
        @click="
          page--;
          load();
        "
      >
        Anterior</button
      ><span>Página {{ page }} · {{ total }} empresas</span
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
        <h2>{{ selected.legal_name }}</h2>
        <button
          v-if="manage"
          class="modal-cancel"
          @click="openCompany(selected)"
        >
          Editar empresa</button
        ><button class="modal-cancel" @click="selected = null">
          Cerrar detalle
        </button>
      </header>
      <p>
        RUC: {{ selected.tax_id || "Sin registrar" }}. La suspensión bloquea el
        acceso comercial y conserva los documentos.
      </p>
      <RouterLink :to="`/plataforma/suscripciones?company=${selected.id}`"
        >Ver suscripción de esta empresa</RouterLink
      >
      <header class="clients-heading">
        <h3>Sucursales</h3>
        <button v-if="manage" class="clients-primary" @click="openBranch()">
          Agregar sucursal
        </button>
      </header>
      <div class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th>Código</th>
              <th>Nombre</th>
              <th>Estado</th>
              <th v-if="manage">Acción</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="b in selected.branches" :key="b.id">
              <td>{{ b.code }}</td>
              <td>{{ b.name }}</td>
              <td>{{ b.status === "active" ? "Activa" : "Inactiva" }}</td>
              <td v-if="manage" class="client-actions">
                <button @click="openBranch(b)">Editar sucursal</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <header class="clients-heading">
        <h3>Membresías</h3>
        <button v-if="manage" class="clients-primary" @click="openMember()">
          Vincular cuenta existente
        </button>
      </header>
      <p>
        Las cuentas y roles comerciales se crean desde Usuarios y Roles dentro
        del comercio. Este panel permite asignar propietarios explícitamente.
      </p>
      <div class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th>Cuenta</th>
              <th>Roles</th>
              <th>Estado</th>
              <th v-if="manage">Acción</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in selected.memberships" :key="m.id">
              <td>
                {{ m.full_name }}<small>{{ m.email }}</small>
              </td>
              <td>
                {{
                  selected.roles
                    .filter((r) => m.role_ids.includes(r.id))
                    .map((r) => r.name)
                    .join(", ")
                }}
              </td>
              <td>{{ m.status === "active" ? "Activa" : "Suspendida" }}</td>
              <td v-if="manage" class="client-actions">
                <button @click="openMember(m)">Editar membresía</button>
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
import { RouterLink } from "vue-router";
import ActionForm, { type FormField } from "../components/ActionForm.vue";
import {
  platformRequest,
  type Page,
  type PlatformCompany,
} from "../services/platformService";
import { usePlatformStore } from "../stores/platformStore";
interface Branch {
  id: string;
  name: string;
  code: string;
  status: string;
}
interface Member {
  id: string;
  email: string;
  full_name: string;
  status: string;
  role_ids: string[];
  branch_ids: string[];
}
interface CompanyDetail {
  id: string;
  legal_name: string;
  trade_name: string | null;
  tax_id: string | null;
  status: string;
  branches: Branch[];
  roles: { id: string; name: string; code: string }[];
  memberships: Member[];
}
interface Form {
  key: number;
  title: string;
  description?: string;
  fields: FormField[];
  initial: Record<string, unknown>;
  path: string;
  method: "POST" | "PUT";
  kind: string;
}
const auth = usePlatformStore(),
  manage = computed(() => auth.profile?.role === "administrator");
const statusLabels: Record<string, string> = {
  unsubscribed: "Sin suscripción",
  active: "Activa",
  trial: "En prueba",
  past_due: "Pago pendiente",
  canceled: "Cancelada",
  expired: "Vencida",
};
const statusLabel = (value: string) => statusLabels[value] ?? value;
const companies = ref<PlatformCompany[]>([]),
  selected = ref<CompanyDetail | null>(null),
  page = ref(1),
  total = ref(0),
  search = ref(""),
  state = ref("all"),
  loading = ref(false),
  saving = ref(false),
  error = ref(""),
  message = ref(""),
  formError = ref(""),
  form = ref<Form | null>(null);
let sequence = 0,
  detailSequence = 0;
const reason: FormField = {
  name: "reason",
  label: "Motivo del cambio",
  type: "textarea",
  required: true,
  min: 5,
  max: 240,
};
function show(
  title: string,
  fields: FormField[],
  initial: Record<string, unknown>,
  path: string,
  method: "POST" | "PUT",
  kind: string,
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
async function load() {
  const seq = ++sequence;
  loading.value = true;
  error.value = "";
  try {
    const data = await platformRequest<Page<PlatformCompany>>(
      `/companies?${new URLSearchParams({ page: String(page.value), search: search.value, state: state.value })}`,
      auth.accessToken!,
    );
    if (seq === sequence) {
      companies.value = data.items;
      total.value = data.total;
    }
  } catch (e) {
    if (seq === sequence) error.value = (e as Error).message;
  } finally {
    if (seq === sequence) loading.value = false;
  }
}
async function selectCompany(id: string) {
  const seq = ++detailSequence;
  error.value = "";
  try {
    const data = await platformRequest<CompanyDetail>(
      `/companies/${id}`,
      auth.accessToken!,
    );
    if (seq === detailSequence) selected.value = data;
  } catch (e) {
    error.value = (e as Error).message;
  }
}
function openCompany(c?: CompanyDetail) {
  const fields: FormField[] = [
    {
      name: "legal_name",
      label: "Razón social",
      required: true,
      min: 2,
      max: 180,
    },
    { name: "trade_name", label: "Nombre comercial", max: 180 },
    { name: "tax_id", label: "RUC (13 dígitos)", max: 13 },
    {
      name: "status",
      label: "Estado",
      type: "select",
      options: [
        { value: "active", label: "Activa" },
        { value: "suspended", label: "Suspendida" },
      ],
    },
  ];
  if (!c)
    fields.push(
      {
        name: "owner_email",
        label: "Correo del propietario",
        type: "email",
        required: true,
      },
      {
        name: "owner_name",
        label: "Nombre (solo cuenta nueva)",
        min: 2,
        max: 180,
      },
      {
        name: "owner_password",
        label: "Contraseña (solo cuenta nueva)",
        type: "password",
        min: 12,
        max: 256,
        hint: "Para una cuenta existente deja nombre y contraseña vacíos.",
      },
      {
        name: "branch_name",
        label: "Sucursal inicial",
        required: true,
        min: 2,
        max: 160,
      },
      {
        name: "branch_code",
        label: "Código de sucursal",
        required: true,
        max: 40,
      },
    );
  show(
    c ? "Editar empresa" : "Crear empresa y propietario",
    fields,
    c
      ? {
          legal_name: c.legal_name,
          trade_name: c.trade_name || "",
          tax_id: c.tax_id || "",
          status: c.status,
        }
      : { status: "active", branch_name: "Matriz", branch_code: "MATRIZ" },
    c ? `/companies/${c.id}` : "/companies",
    c ? "PUT" : "POST",
    "company",
  );
}
function openBranch(b?: Branch) {
  if (!selected.value) return;
  show(
    b ? "Editar sucursal" : "Agregar sucursal",
    [
      { name: "name", label: "Nombre", required: true, min: 2, max: 160 },
      { name: "code", label: "Código", required: true, max: 40 },
      {
        name: "status",
        label: "Estado",
        type: "select",
        options: [
          { value: "active", label: "Activa" },
          { value: "inactive", label: "Inactiva" },
        ],
      },
    ],
    b ? { name: b.name, code: b.code, status: b.status } : { status: "active" },
    `/companies/${selected.value.id}/branches${b ? "/" + b.id : ""}`,
    b ? "PUT" : "POST",
    "branch",
  );
}
function openMember(m?: Member) {
  if (!selected.value) return;
  show(
    "Asignar acceso al comercio",
    [
      {
        name: "email",
        label: "Correo de cuenta existente",
        type: "email",
        required: true,
        disabled: !!m,
      },
      {
        name: "role_ids",
        label: "Roles (selección múltiple)",
        type: "multiple",
        required: true,
        options: selected.value.roles.map((r) => ({
          value: r.id,
          label: r.name,
        })),
      },
      {
        name: "branch_ids",
        label: "Sucursales activas (selección múltiple)",
        type: "multiple",
        required: true,
        options: selected.value.branches
          .filter((b) => b.status === "active")
          .map((b) => ({ value: b.id, label: b.name })),
      },
      {
        name: "status",
        label: "Estado",
        type: "select",
        options: [
          { value: "active", label: "Activa" },
          { value: "suspended", label: "Suspendida" },
        ],
      },
    ],
    m
      ? {
          email: m.email,
          role_ids: m.role_ids,
          branch_ids: m.branch_ids,
          status: m.status,
        }
      : { role_ids: [], branch_ids: [], status: "active" },
    `/companies/${selected.value.id}/memberships`,
    "PUT",
    "member",
  );
}
async function save(values: Record<string, unknown>) {
  if (!form.value || saving.value) return;
  const target = form.value;
  saving.value = true;
  formError.value = "";
  if (target.kind === "company")
    for (const key of ["trade_name", "tax_id", "owner_name", "owner_password"])
      if (key in values && !values[key]) values[key] = null;
  try {
    const result = await platformRequest<{ id: string }>(
      target.path,
      auth.accessToken!,
      { method: target.method, body: values },
    );
    form.value = null;
    message.value = "Cambio guardado y auditado.";
    await load();
    await selectCompany(
      target.kind === "company" ? result.id : selected.value!.id,
    );
  } catch (e) {
    formError.value = (e as Error).message;
  } finally {
    saving.value = false;
  }
}
onMounted(load);
</script>
