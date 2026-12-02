<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">SEGURIDAD DEL COMERCIO</p>
        <h1>Roles y permisos</h1>
        <p class="clients-intro">Define qué módulos puede utilizar cada rol.</p>
      </div>
      <button class="clients-primary" type="button" @click="startCreate">
        + Nuevo rol
      </button>
    </header>
    <p
      v-if="message"
      class="client-message"
      :class="{ 'is-error': error }"
      role="status"
    >
      {{ message }}
    </p>
    <div v-if="loading" class="clients-state">Cargando roles…</div>
    <div v-else class="role-grid">
      <article v-for="role in roles" :key="role.id" class="role-card">
        <div>
          <span class="role-badge">{{
            role.is_system ? "Sistema" : "Personalizado"
          }}</span>
          <h2>{{ role.name }}</h2>
          <p>{{ role.description || "Sin descripción" }}</p>
        </div>
        <ul>
          <li v-for="name in role.permission_names" :key="name">{{ name }}</li>
          <li v-if="!role.permission_names.length">Sin permisos asignados</li>
        </ul>
        <div v-if="!role.is_system" class="role-card-actions">
          <button type="button" @click="startEdit(role)">Editar rol</button>
          <button
            class="danger-action"
            type="button"
            :disabled="deletingRoleId !== null"
            @click="removeRole(role)"
          >
            {{ deletingRoleId === role.id ? "Eliminando…" : "Eliminar rol" }}
          </button>
        </div>
        <span v-else class="role-lock"
          >El rol del sistema conserva acceso protegido.</span
        >
      </article>
    </div>
    <div v-if="open" class="client-modal-backdrop" @click.self="open = false">
      <form class="client-modal" @submit.prevent="submit">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="open = false"
        >
          ×
        </button>
        <p class="eyebrow">ACCESO MODULAR</p>
        <h2>{{ editing ? "Editar rol" : "Nuevo rol" }}</h2>
        <label class="client-field"
          >Nombre<input
            v-model.trim="form.name"
            required
            minlength="2"
            maxlength="120" /></label
        ><label class="client-field"
          >Descripción<input v-model.trim="form.description" maxlength="255"
        /></label>
        <fieldset class="permissions-list">
          <legend>Permisos disponibles</legend>
          <label v-for="permission in permissions" :key="permission.code"
            ><input
              v-model="form.permission_codes"
              type="checkbox"
              :value="permission.code"
            /><span
              ><strong>{{ permission.name }}</strong
              ><small>{{ permission.description }}</small></span
            ></label
          >
        </fieldset>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="open = false"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Guardando…" : "Guardar rol" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { ApiError } from "../services/apiClient";
import {
  listPermissions,
  listRoles,
  deleteRole,
  saveRole,
  type PermissionOption,
  type RoleRecord,
} from "../services/administrationService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const roles = ref<RoleRecord[]>([]);
const permissions = ref<PermissionOption[]>([]);
const loading = ref(true);
const saving = ref(false);
const deletingRoleId = ref<string | null>(null);
const open = ref(false);
const editing = ref<RoleRecord | null>(null);
const message = ref("");
const formError = ref("");
const error = ref(false);
const form = reactive({
  name: "",
  description: "",
  permission_codes: [] as string[],
});

onMounted(() => void load());
async function load(): Promise<void> {
  if (!auth.accessToken) return;
  loading.value = true;
  try {
    [roles.value, permissions.value] = await Promise.all([
      listRoles(auth.accessToken),
      listPermissions(auth.accessToken),
    ]);
  } catch (reason) {
    error.value = true;
    message.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudieron cargar roles y permisos.";
  } finally {
    loading.value = false;
  }
}
function startCreate(): void {
  editing.value = null;
  Object.assign(form, { name: "", description: "", permission_codes: [] });
  formError.value = "";
  open.value = true;
}
function startEdit(role: RoleRecord): void {
  editing.value = role;
  Object.assign(form, {
    name: role.name,
    description: role.description ?? "",
    permission_codes: [...role.permission_codes],
  });
  formError.value = "";
  open.value = true;
}
async function submit(): Promise<void> {
  if (!auth.accessToken) return;
  saving.value = true;
  formError.value = "";
  try {
    await saveRole(auth.accessToken, { ...form }, editing.value?.id);
    open.value = false;
    message.value = editing.value ? "Rol actualizado." : "Rol creado.";
    error.value = false;
    await load();
  } catch (reason) {
    formError.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudo guardar el rol.";
  } finally {
    saving.value = false;
  }
}
async function removeRole(role: RoleRecord): Promise<void> {
  if (
    !auth.accessToken ||
    deletingRoleId.value !== null ||
    role.is_system ||
    !window.confirm(
      `¿Eliminar el rol "${role.name}"? Solo se puede eliminar si no está asignado a usuarios.`,
    )
  )
    return;

  deletingRoleId.value = role.id;
  try {
    await deleteRole(auth.accessToken, role.id);
    error.value = false;
    message.value = "Rol eliminado.";
    await load();
  } catch (reason) {
    error.value = true;
    message.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudo eliminar el rol.";
  } finally {
    deletingRoleId.value = null;
  }
}
</script>

<style scoped>
.role-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 18px;
}
.role-card {
  display: grid;
  align-content: start;
  gap: 16px;
  padding: 24px;
  border: 1px solid var(--tf-line);
  border-radius: 16px;
  background: var(--tf-surface);
}
.role-card h2 {
  margin: 12px 0 6px;
}
.role-card p,
.role-lock {
  color: var(--tf-muted);
}
.role-card ul {
  margin: 0;
  padding-left: 20px;
  color: var(--tf-ink);
}
.role-card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}
.role-card-actions button {
  padding: 0;
  border: 0;
  color: var(--tf-blue-700);
  background: transparent;
  cursor: pointer;
  font: inherit;
  font-weight: 700;
}
.role-card-actions .danger-action {
  color: var(--tf-danger);
}
.role-card-actions button:disabled {
  cursor: wait;
  opacity: 0.65;
}
.role-badge {
  color: var(--tf-teal-700);
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}
.permissions-list {
  display: grid;
  gap: 12px;
  max-height: 300px;
  overflow: auto;
  border: 1px solid var(--tf-line);
  border-radius: 12px;
  padding: 12px;
}
.permissions-list legend {
  padding: 0 6px;
  font-weight: 700;
}
.permissions-list label {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}
.permissions-list small {
  display: block;
  color: var(--tf-muted);
}
</style>
