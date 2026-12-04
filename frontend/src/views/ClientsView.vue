<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">RELACIONES COMERCIALES</p>
        <h1>Clientes</h1>
        <p class="clients-intro">
          Administra los contactos de tu comercio en un solo lugar.
        </p>
      </div>
      <button
        v-if="canManage"
        class="clients-primary"
        type="button"
        @click="startCreate"
      >
        + Nuevo cliente
      </button>
    </header>

    <PartnerHistory
      v-if="historyTarget"
      :id="historyTarget.id"
      :name="historyTarget.full_name"
      kind="clients"
      @close="historyTarget = null"
    />
    <div class="clients-toolbar">
      <label class="client-field"
        >Estado<select v-model="state" @change="changePage(1)">
          <option value="active">Activos</option>
          <option value="inactive">Inactivos</option>
          <option value="all">Todos</option>
        </select></label
      >
      <label class="client-search">
        <span aria-hidden="true">⌕</span>
        <input
          v-model="search"
          type="search"
          placeholder="Buscar por nombre, identificación o correo"
          @input="scheduleSearch"
        />
      </label>
      <span class="client-count"
        >{{ total }} {{ total === 1 ? "cliente" : "clientes" }}</span
      >
    </div>

    <p
      v-if="message"
      class="client-message"
      :class="{ 'is-error': error }"
      role="status"
    >
      {{ message }}
    </p>
    <div v-if="loading" class="clients-state" role="status">
      Cargando clientes…
    </div>
    <div v-else-if="!clients.length" class="clients-state clients-empty">
      <div class="empty-symbol" aria-hidden="true">♧</div>
      <h2>
        {{ search ? "No encontramos coincidencias" : "Aún no hay clientes" }}
      </h2>
      <p>
        {{
          search
            ? "Prueba con otro nombre, identificación o correo."
            : "Registra el primer cliente para empezar a construir tu directorio."
        }}
      </p>
      <button
        v-if="!search && canManage"
        class="clients-primary"
        type="button"
        @click="startCreate"
      >
        Agregar primer cliente
      </button>
    </div>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Cliente</th>
            <th>Identificación</th>
            <th>Contacto</th>
            <th>Dirección</th>
            <th><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="client in clients" :key="client.id">
            <td>
              <strong>{{ client.full_name }}</strong
              ><small>{{ client.is_active ? "Activo" : "Inactivo" }}</small>
            </td>
            <td>
              {{
                client.document_number
                  ? `${documentTypeLabel(client.document_type)} · ${client.document_number}`
                  : "—"
              }}
            </td>
            <td>
              <span>{{ client.email || "—" }}</span
              ><small>{{ client.phone || "" }}</small>
            </td>
            <td>{{ client.address || "—" }}</td>
            <td class="client-actions">
              <button type="button" @click="historyTarget = client">
                Historial
              </button>
              <button
                v-if="!client.is_active && canManage"
                type="button"
                :disabled="busyClientId === client.id"
                @click="reactivate(client)"
              >
                Reactivar
              </button>
              <button
                v-if="client.is_active && canManage"
                type="button"
                @click="startEdit(client)"
              >
                Editar</button
              ><button
                type="button"
                v-if="client.is_active && canManage"
                class="danger-action"
                :disabled="busyClientId === client.id"
                @click="removeClient(client)"
              >
                Dar de baja
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <nav
      v-if="!loading && total > 20"
      class="client-pagination"
      aria-label="Paginación de clientes"
    >
      <button
        type="button"
        :disabled="page === 1"
        @click="changePage(page - 1)"
      >
        ← Anterior
      </button>
      <span>Página {{ page }} de {{ pageCount }}</span>
      <button
        type="button"
        :disabled="page >= pageCount"
        @click="changePage(page + 1)"
      >
        Siguiente →
      </button>
    </nav>

    <div v-if="formOpen" class="client-modal-backdrop" @click.self="closeForm">
      <form
        ref="formElement"
        class="client-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="client-form-title"
        :aria-busy="saving"
        @submit.prevent="submitForm"
        @keydown.esc.prevent="closeForm"
        @keydown.tab="trapFocus"
      >
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          :disabled="saving"
          @click="closeForm"
        >
          ×
        </button>
        <p class="eyebrow">DIRECTORIO DEL COMERCIO</p>
        <h2 id="client-form-title">
          {{ editing ? "Editar cliente" : "Nuevo cliente" }}
        </h2>
        <p class="modal-description">
          Los datos de tus clientes se guardan de forma privada en TraceFlow.
        </p>
        <label class="client-field"
          >Nombre completo
          <span class="field-required" aria-hidden="true">*</span
          ><input
            v-model.trim="form.full_name"
            required
            minlength="2"
            maxlength="180"
            autocomplete="name"
            placeholder="Ej. Carlos Mendoza"
        /></label>
        <div class="client-form-row client-document-row">
          <label class="client-field"
            >Tipo de identificación<select
              v-model="form.document_type"
              :required="Boolean(form.document_number)"
            >
              <option value="">Selecciona un tipo</option>
              <option value="cedula">Cédula</option>
              <option value="ruc">RUC</option>
              <option value="passport">Pasaporte</option>
              <option value="other">Otro documento</option>
            </select></label
          >
          <label class="client-field"
            >Número de identificación<input
              v-model.trim="form.document_number"
              :required="Boolean(form.document_type)"
              :maxlength="
                form.document_type === 'cedula'
                  ? 10
                  : form.document_type === 'ruc'
                    ? 13
                    : 32
              "
              :pattern="
                form.document_type === 'cedula'
                  ? '[0-9]{10}'
                  : form.document_type === 'ruc'
                    ? '[0-9]{13}'
                    : undefined
              "
              :title="
                form.document_type === 'cedula'
                  ? 'Ingresa 10 dígitos'
                  : form.document_type === 'ruc'
                    ? 'Ingresa 13 dígitos'
                    : undefined
              "
              autocomplete="off"
              :placeholder="
                form.document_type === 'passport'
                  ? 'Número de pasaporte'
                  : 'Número de documento'
              "
          /></label>
          <label class="client-field"
            >Teléfono<input
              v-model.trim="form.phone"
              maxlength="40"
              autocomplete="tel"
              placeholder="Ej. 099 123 4567"
          /></label>
        </div>
        <label class="client-field"
          >Correo electrónico<input
            v-model.trim="form.email"
            type="email"
            maxlength="254"
            autocomplete="email"
            placeholder="cliente@dominio.com"
        /></label>
        <label class="client-field"
          >Dirección<input
            v-model.trim="form.address"
            maxlength="240"
            autocomplete="street-address"
            placeholder="Av. Principal y Calle Secundaria"
        /></label>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="closeForm"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{
              saving
                ? "Guardando…"
                : editing
                  ? "Guardar cambios"
                  : "Crear cliente"
            }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import {
  computed,
  nextTick,
  onMounted,
  onUnmounted,
  reactive,
  ref,
  watch,
} from "vue";
import PartnerHistory from "../components/PartnerHistory.vue";
import { apiRequest, ApiError } from "../services/apiClient";
import {
  type DocumentType,
  deactivateClient,
  listClients,
  saveClient,
  type ClientInput,
  type ClientRecord,
} from "../services/clientsService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const canManage = computed(() => auth.hasPermission("clients:manage"));
const historyTarget = ref<ClientRecord | null>(null);
const state = ref("active");
const clients = ref<ClientRecord[]>([]);
const total = ref(0);
const page = ref(1);
const pageCount = ref(1);
const search = ref("");
const loading = ref(true);
const saving = ref(false);
const busyClientId = ref<string | null>(null);
const formOpen = ref(false);
const formElement = ref<HTMLFormElement | null>(null);
const editing = ref<ClientRecord | null>(null);
const message = ref("");
const error = ref(false);
const formError = ref("");
let searchTimer: ReturnType<typeof setTimeout> | undefined;
let previousFocus: HTMLElement | null = null;
const form = reactive({
  full_name: "",
  document_type: "" as DocumentType | "",
  document_number: "",
  email: "",
  phone: "",
  address: "",
});

function documentTypeLabel(value: DocumentType | null): string {
  return value
    ? {
        cedula: "Cédula",
        ruc: "RUC",
        passport: "Pasaporte",
        other: "Otro documento",
      }[value]
    : "Sin clasificar";
}

onMounted(() => void loadClients());
onUnmounted(() => clearTimeout(searchTimer));
watch(formOpen, async (open) => {
  if (open) {
    previousFocus = document.activeElement as HTMLElement;
    await nextTick();
    formElement.value
      ?.querySelector<HTMLInputElement>("input:not(:disabled)")
      ?.focus();
  } else {
    previousFocus?.focus();
  }
});

function trapFocus(event: KeyboardEvent): void {
  const nodes = Array.from(
    formElement.value?.querySelectorAll<HTMLElement>(
      "button:not(:disabled), input:not(:disabled), select:not(:disabled)",
    ) ?? [],
  );
  const first = nodes[0];
  const last = nodes[nodes.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last?.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first?.focus();
  }
}

async function loadClients(): Promise<void> {
  const token = auth.accessToken;
  if (!token) return;
  loading.value = true;
  try {
    const result = await listClients(
      token,
      search.value,
      page.value,
      state.value,
    );
    clients.value = result.items;
    total.value = result.total;
    pageCount.value = Math.max(1, Math.ceil(result.total / result.page_size));
    error.value = false;
  } catch (reason) {
    error.value = true;
    message.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudieron cargar los clientes.";
  } finally {
    loading.value = false;
  }
}

function scheduleSearch(): void {
  clearTimeout(searchTimer);
  page.value = 1;
  searchTimer = setTimeout(() => void loadClients(), 250);
}

function changePage(target: number): void {
  page.value = target;
  void loadClients();
}

function startCreate(): void {
  editing.value = null;
  resetForm();
  formOpen.value = true;
}

function startEdit(client: ClientRecord): void {
  editing.value = client;
  Object.assign(form, {
    full_name: client.full_name,
    document_type: client.document_type ?? "",
    document_number: client.document_number ?? "",
    email: client.email ?? "",
    phone: client.phone ?? "",
    address: client.address ?? "",
  });
  formError.value = "";
  formOpen.value = true;
}

function resetForm(): void {
  Object.assign(form, {
    full_name: "",
    document_type: "",
    document_number: "",
    email: "",
    phone: "",
    address: "",
  });
  formError.value = "";
}
function closeForm(): void {
  if (!saving.value) formOpen.value = false;
}

async function submitForm(): Promise<void> {
  const token = auth.accessToken;
  if (!token) return;
  saving.value = true;
  formError.value = "";
  const payload: ClientInput = {
    full_name: form.full_name,
    document_type: form.document_type || null,
    document_number: form.document_number || null,
    email: form.email || null,
    phone: form.phone || null,
    address: form.address || null,
  };
  try {
    await saveClient(token, payload, editing.value?.id);
    formOpen.value = false;
    page.value = 1;
    message.value = editing.value
      ? "Cambios del cliente guardados."
      : "Cliente agregado al directorio.";
    error.value = false;
    await loadClients();
  } catch (reason) {
    formError.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudo guardar el cliente.";
  } finally {
    saving.value = false;
  }
}

async function reactivate(client: ClientRecord): Promise<void> {
  if (!auth.accessToken || busyClientId.value) return;
  busyClientId.value = client.id;
  try {
    await apiRequest(`/clients/${client.id}/state`, {
      method: "PATCH",
      accessToken: auth.accessToken,
      body: { is_active: true },
    });
    await loadClients();
    message.value = "Cliente reactivado.";
    error.value = false;
  } catch (e) {
    error.value = true;
    message.value = e instanceof Error ? e.message : "No se pudo reactivar.";
  } finally {
    busyClientId.value = null;
  }
}

async function removeClient(client: ClientRecord): Promise<void> {
  if (
    !auth.accessToken ||
    busyClientId.value ||
    !window.confirm(
      `¿Dar de baja a ${client.full_name}? El registro se conservará en el historial.`,
    )
  )
    return;
  busyClientId.value = client.id;
  try {
    await deactivateClient(auth.accessToken, client.id);
    page.value = 1;
    message.value = "Cliente dado de baja. El historial se conserva.";
    error.value = false;
    await loadClients();
  } catch (reason) {
    error.value = true;
    message.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudo dar de baja al cliente.";
  } finally {
    busyClientId.value = null;
  }
}
</script>
