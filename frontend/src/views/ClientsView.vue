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
      <button class="clients-primary" type="button" @click="startCreate">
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
        v-if="!search"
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
            <td>{{ client.document_number || "—" }}</td>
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
                v-if="!client.is_active"
                type="button"
                @click="reactivate(client)"
              >
                Reactivar
              </button>
              <button
                v-if="client.is_active"
                type="button"
                @click="startEdit(client)"
              >
                Editar</button
              ><button
                type="button"
                v-if="client.is_active"
                class="danger-action"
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
      <form class="client-modal" @submit.prevent="submitForm">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="closeForm"
        >
          ×
        </button>
        <p class="eyebrow">DIRECTORIO DEL COMERCIO</p>
        <h2>{{ editing ? "Editar cliente" : "Nuevo cliente" }}</h2>
        <p class="modal-description">
          Los datos de tus clientes se guardan de forma privada en TraceFlow.
        </p>
        <label class="client-field"
          >Nombre completo<input
            v-model.trim="form.full_name"
            required
            minlength="2"
            maxlength="180"
            autocomplete="name"
        /></label>
        <div class="client-form-row">
          <label class="client-field"
            >Identificación<input
              v-model.trim="form.document_number"
              maxlength="32"
              autocomplete="off"
          /></label>
          <label class="client-field"
            >Teléfono<input
              v-model.trim="form.phone"
              maxlength="40"
              autocomplete="tel"
          /></label>
        </div>
        <label class="client-field"
          >Correo electrónico<input
            v-model.trim="form.email"
            type="email"
            maxlength="254"
            autocomplete="email"
        /></label>
        <label class="client-field"
          >Dirección<input
            v-model.trim="form.address"
            maxlength="240"
            autocomplete="street-address"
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
import { onMounted, onUnmounted, reactive, ref } from "vue";
import PartnerHistory from "../components/PartnerHistory.vue";
import { apiRequest, ApiError } from "../services/apiClient";
import {
  deactivateClient,
  listClients,
  saveClient,
  type ClientInput,
  type ClientRecord,
} from "../services/clientsService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const historyTarget = ref<ClientRecord | null>(null);
const state = ref("active");
const clients = ref<ClientRecord[]>([]);
const total = ref(0);
const page = ref(1);
const pageCount = ref(1);
const search = ref("");
const loading = ref(true);
const saving = ref(false);
const formOpen = ref(false);
const editing = ref<ClientRecord | null>(null);
const message = ref("");
const error = ref(false);
const formError = ref("");
let searchTimer: ReturnType<typeof setTimeout> | undefined;
const form = reactive({
  full_name: "",
  document_number: "",
  email: "",
  phone: "",
  address: "",
});

onMounted(() => void loadClients());
onUnmounted(() => clearTimeout(searchTimer));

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
  if (!auth.accessToken) return;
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
  }
}

async function removeClient(client: ClientRecord): Promise<void> {
  if (
    !auth.accessToken ||
    !window.confirm(
      `¿Dar de baja a ${client.full_name}? El registro se conservará en el historial.`,
    )
  )
    return;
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
  }
}
</script>
