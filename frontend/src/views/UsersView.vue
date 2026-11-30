<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">ACCESO DEL COMERCIO</p>
        <h1>Usuarios</h1>
        <p class="clients-intro">
          Administra quién puede entrar y a qué sucursales puede acceder.
        </p>
      </div>
      <button class="clients-primary" type="button" @click="open = true">
        + Nuevo usuario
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
    <div v-if="loading" class="clients-state">Cargando usuarios…</div>
    <div v-else-if="!users.length" class="clients-state clients-empty">
      <h2>Aún no hay usuarios</h2>
      <p>Crea una cuenta con un rol y sucursales asignadas.</p>
    </div>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Usuario</th>
            <th>Roles</th>
            <th>Sucursales</th>
            <th>Estado</th>
            <th>Acción</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>
              <strong>{{ user.full_name }}</strong
              ><small>{{ user.email }}</small>
            </td>
            <td>{{ user.role_names.join(", ") || "—" }}</td>
            <td>{{ user.branch_names.join(", ") || "—" }}</td>
            <td>{{ user.status === "active" ? "Activo" : "Suspendido" }}</td>
            <td>
              <button
                v-if="
                  user.status === 'active' &&
                  user.user_id !== auth.profile?.user_id &&
                  !user.role_names.includes('Propietario')
                "
                type="button"
                @click="toggle(user)"
              >
                Suspender</button
              ><button
                v-else-if="user.status === 'suspended'"
                type="button"
                @click="toggle(user)"
              >
                Reactivar</button
              ><span v-else>Cuenta protegida</span>
            </td>
          </tr>
        </tbody>
      </table>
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
        <p class="eyebrow">NUEVA MEMBRESÍA</p>
        <h2>Crear usuario</h2>
        <p class="modal-description">
          La contraseña debe tener al menos 12 caracteres. No se puede asignar
          acceso propietario.
        </p>
        <label class="client-field"
          >Nombre completo<input
            v-model.trim="form.full_name"
            required
            minlength="2"
            maxlength="180" /></label
        ><label class="client-field"
          >Correo electrónico<input
            v-model.trim="form.email"
            type="email"
            required
            maxlength="254" /></label
        ><label class="client-field"
          >Contraseña temporal<input
            v-model="form.password"
            type="password"
            required
            minlength="12"
            maxlength="256"
            autocomplete="new-password"
        /></label>
        <fieldset class="access-options">
          <legend>Roles</legend>
          <label v-for="role in assignableRoles" :key="role.id"
            ><input v-model="form.role_ids" type="checkbox" :value="role.id" />
            {{ role.name }}</label
          ><span v-if="!assignableRoles.length"
            >Crea un rol personalizado primero.</span
          >
        </fieldset>
        <fieldset class="access-options">
          <legend>Sucursales disponibles</legend>
          <label v-for="branch in branches" :key="branch.id"
            ><input
              v-model="form.branch_ids"
              type="checkbox"
              :value="branch.id"
            />
            {{ branch.name }}</label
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
            {{ saving ? "Creando…" : "Crear usuario" }}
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
  createUser,
  listBranches,
  listRoles,
  listUsers,
  updateUser,
  type BranchOption,
  type RoleRecord,
  type UserRecord,
} from "../services/administrationService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const users = ref<UserRecord[]>([]);
const roles = ref<RoleRecord[]>([]);
const branches = ref<BranchOption[]>([]);
const loading = ref(true);
const saving = ref(false);
const open = ref(false);
const message = ref("");
const error = ref(false);
const formError = ref("");
const form = reactive({
  full_name: "",
  email: "",
  password: "",
  role_ids: [] as string[],
  branch_ids: [] as string[],
});
const assignableRoles = computed(() =>
  roles.value.filter((role) => !role.is_system),
);

onMounted(() => void load());
async function load(): Promise<void> {
  if (!auth.accessToken) return;
  loading.value = true;
  try {
    [users.value, roles.value, branches.value] = await Promise.all([
      listUsers(auth.accessToken),
      listRoles(auth.accessToken),
      listBranches(auth.accessToken),
    ]);
  } catch (reason) {
    error.value = true;
    message.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudieron cargar los usuarios.";
  } finally {
    loading.value = false;
  }
}
async function submit(): Promise<void> {
  if (!auth.accessToken) return;
  saving.value = true;
  formError.value = "";
  try {
    await createUser(auth.accessToken, { ...form });
    open.value = false;
    Object.assign(form, {
      full_name: "",
      email: "",
      password: "",
      role_ids: [],
      branch_ids: [],
    });
    message.value = "Usuario creado.";
    error.value = false;
    await load();
  } catch (reason) {
    formError.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudo crear el usuario.";
  } finally {
    saving.value = false;
  }
}
async function toggle(user: UserRecord): Promise<void> {
  if (!auth.accessToken) return;
  try {
    await updateUser(auth.accessToken, user.id, {
      status: user.status === "active" ? "suspended" : "active",
    });
    message.value = "Estado de usuario actualizado.";
    error.value = false;
    await load();
  } catch (reason) {
    error.value = true;
    message.value =
      reason instanceof ApiError
        ? reason.message
        : "No se pudo actualizar el usuario.";
  }
}
</script>

<style scoped>
.access-options {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  border: 1px solid var(--tf-line);
  border-radius: 12px;
  padding: 12px;
  color: var(--tf-ink);
}
.access-options legend {
  padding: 0 6px;
  font-weight: 700;
}
.access-options label {
  display: flex;
  align-items: center;
  gap: 6px;
}
.clients-table td small {
  display: block;
}
</style>
