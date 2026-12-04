<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">SEGURIDAD DEL COMERCIO</p>
        <h1>Roles y permisos</h1>
        <p class="clients-intro">
          Adapta los roles a tu negocio. Define quién consulta y quién gestiona
          cada módulo; los cambios se aplican solo a este comercio.
        </p>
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
    <p v-if="!loading" class="role-guidance">
      El propietario y el administrador conservan acceso completo. Puedes
      ajustar Vendedor y Bodega o crear roles propios, como Reparto o Compras.
    </p>
    <div v-if="!loading" class="role-grid">
      <article v-for="role in roles" :key="role.id" class="role-card">
        <div>
          <span class="role-badge">{{
            role.is_system ? "Acceso completo protegido" : "Rol del negocio"
          }}</span>
          <h2>{{ role.name }}</h2>
          <p>{{ role.description || "Sin descripción" }}</p>
        </div>
        <ul class="role-capabilities">
          <li v-for="capability in roleSummary(role)" :key="capability">
            {{ capability }}
          </li>
          <li v-if="!roleSummary(role).length">Sin módulos asignados</li>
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
        <span v-else class="role-lock">Asigna este rol desde Usuarios.</span>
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
        <p class="modal-description">
          Elige un nivel por módulo. Consultar permite ver datos; Gestionar
          permite registrar y modificar según las reglas del sistema.
        </p>
        <div class="role-permission-grid">
          <fieldset
            v-for="group in permissionGroups"
            :key="group.key"
            class="role-permission-card"
          >
            <legend>{{ group.label }}</legend>
            <p>{{ group.description }}</p>
            <div class="role-permission-options">
              <label>
                <input
                  type="radio"
                  :name="`permission-${group.key}`"
                  :checked="selectedMode(group) === 'none'"
                  @change="setMode(group, 'none')"
                />
                Sin acceso
              </label>
              <label v-if="group.read">
                <input
                  type="radio"
                  :name="`permission-${group.key}`"
                  :checked="selectedMode(group) === 'read'"
                  @change="setMode(group, 'read')"
                />
                Consultar
              </label>
              <label v-if="group.manage">
                <input
                  type="radio"
                  :name="`permission-${group.key}`"
                  :checked="selectedMode(group) === 'manage'"
                  @change="setMode(group, 'manage')"
                />
                Gestionar
              </label>
            </div>
          </fieldset>
        </div>
        <p v-if="dependencyError" class="form-message is-error" role="alert">
          {{ dependencyError }}
        </p>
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
          ><button
            class="clients-primary"
            type="submit"
            :disabled="saving || Boolean(dependencyError)"
          >
            {{ saving ? "Guardando…" : "Guardar rol" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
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

interface ModuleGroup {
  key: string;
  label: string;
  description: string;
  read?: PermissionOption;
  manage?: PermissionOption;
}

const moduleDefinitions = [
  {
    key: "clients",
    label: "Clientes",
    description: "Directorio necesario para registrar ventas.",
  },
  {
    key: "catalog",
    label: "Productos y catálogo",
    description: "Productos, categorías y proveedores.",
  },
  {
    key: "inventory",
    label: "Inventario",
    description: "Existencias y kardex por sucursal.",
  },
  {
    key: "sales",
    label: "Ventas",
    description: "Facturas, cobros y devoluciones de ventas.",
  },
  {
    key: "purchases",
    label: "Compras",
    description: "Compras, recepciones y pagos a proveedores.",
  },
  {
    key: "cash",
    label: "Caja",
    description: "Aperturas, movimientos y cierres de caja.",
  },
  {
    key: "expenses",
    label: "Gastos",
    description: "Registro y consulta de egresos.",
  },
  {
    key: "reports",
    label: "Reportes",
    description: "Indicadores y resultados del negocio.",
  },
];

const permissionGroups = computed<ModuleGroup[]>(() =>
  moduleDefinitions
    .map((module) => ({
      ...module,
      read: permissions.value.find(
        (item) => item.code === `${module.key}:read`,
      ),
      manage: permissions.value.find(
        (item) => item.code === `${module.key}:manage`,
      ),
    }))
    .filter((group) => group.read || group.manage),
);

const dependencyError = computed(() => {
  const codes = new Set(form.permission_codes);
  const catalog = codes.has("catalog:read") || codes.has("catalog:manage");
  const clients = codes.has("clients:read") || codes.has("clients:manage");
  if (codes.has("sales:manage") && (!catalog || !clients))
    return "Ventas requiere acceso a clientes y productos.";
  if (
    !catalog &&
    (codes.has("inventory:read") ||
      codes.has("inventory:manage") ||
      codes.has("purchases:manage"))
  )
    return "Inventario y compras requieren acceso a productos.";
  return "";
});

function selectedMode(group: ModuleGroup): "none" | "read" | "manage" {
  if (group.manage && form.permission_codes.includes(group.manage.code))
    return "manage";
  if (group.read && form.permission_codes.includes(group.read.code))
    return "read";
  return "none";
}

function setMode(group: ModuleGroup, mode: "none" | "read" | "manage"): void {
  const next = new Set(
    form.permission_codes.filter(
      (code) => code !== group.read?.code && code !== group.manage?.code,
    ),
  );
  const selected =
    mode === "read" ? group.read : mode === "manage" ? group.manage : undefined;
  if (selected) next.add(selected.code);
  if (selected && ["sales", "purchases", "inventory"].includes(group.key)) {
    if (!next.has("catalog:manage")) next.add("catalog:read");
  }
  if (selected?.code === "sales:manage") {
    if (!next.has("clients:manage")) next.add("clients:read");
    next.add("inventory:read");
  }
  form.permission_codes = [...next];
}

function roleSummary(role: RoleRecord): string[] {
  if (role.is_system) return ["Acceso total a los módulos del negocio"];
  return permissionGroups.value.flatMap((group) => {
    if (group.manage && role.permission_codes.includes(group.manage.code))
      return [`${group.label} · Gestionar`];
    if (group.read && role.permission_codes.includes(group.read.code))
      return [`${group.label} · Consultar`];
    return [];
  });
}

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
.role-capabilities {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
  color: var(--tf-ink);
}
.role-capabilities li {
  padding: 7px 10px;
  border-radius: 8px;
  background: var(--tf-surface-soft, #f1f6fa);
  font-size: 0.84rem;
}
.role-guidance {
  margin: 8px 0 20px;
  color: var(--tf-muted);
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
.role-permission-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
  margin-top: 18px;
}
.role-permission-card {
  border: 1px solid var(--tf-line);
  border-radius: 12px;
  padding: 16px;
}
.role-permission-card legend {
  padding: 0 6px;
  font-weight: 700;
}
.role-permission-card p {
  min-height: 36px;
  margin: 0 0 12px;
  color: var(--tf-muted);
  font-size: 0.86rem;
}
.role-permission-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.role-permission-options label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  border: 1px solid var(--tf-line);
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.83rem;
}
.role-permission-options label:has(input:checked) {
  border-color: var(--tf-blue-700);
  color: var(--tf-blue-700);
  background: #eef5ff;
  font-weight: 700;
}
@media (max-width: 640px) {
  .role-permission-grid {
    grid-template-columns: 1fr;
  }
}
</style>
