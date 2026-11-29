<template>
  <main class="login-page">
    <section class="login-brand-panel" aria-label="Vita Manager">
      <div class="brand-lockup login-brand-lockup">
        <div class="brand-mark" aria-hidden="true">V</div>
        <div>
          <p class="brand-name">vita<span>manager</span></p>
          <p class="brand-version">PLATAFORMA 2.0</p>
        </div>
      </div>
      <div class="login-brand-copy">
        <p class="eyebrow">CONFIGURACIÓN INICIAL</p>
        <h1>Prepara el espacio de trabajo de tu equipo.</h1>
        <p>
          El alta crea un comercio y tres cuentas propietarias individuales.
        </p>
      </div>
      <p class="login-brand-footer">
        Vita Manager 2.0 · Acceso de propietarios
      </p>
    </section>

    <section class="login-form-panel setup-panel">
      <form class="login-card setup-card" @submit.prevent="submit">
        <p class="eyebrow login-eyebrow">ALTA PROTEGIDA · UN SOLO USO</p>
        <h2>Crear propietarios</h2>
        <p class="login-description">
          Completa los datos del comercio y registra los tres correos. Cada
          propietario tendrá su propia contraseña.
        </p>

        <template v-if="checking">
          <p class="form-message" role="status">
            Comprobando si el alta inicial está habilitada…
          </p>
        </template>
        <template v-else-if="!available">
          <p class="form-message is-error" role="alert">
            El alta inicial está cerrada. El propietario ya fue configurado o el
            administrador del servicio aún debe habilitarla.
          </p>
          <RouterLink class="text-button setup-back" :to="{ name: 'login' }">
            Volver al inicio de sesión
          </RouterLink>
        </template>
        <template v-else-if="complete">
          <p class="form-message is-success" role="status">
            El comercio y las tres cuentas se crearon correctamente. Ya pueden
            iniciar sesión.
          </p>
          <RouterLink
            class="login-submit setup-login-button"
            :to="{ name: 'login', query: { setup: 'complete' } }"
          >
            Ir a iniciar sesión <span aria-hidden="true">→</span>
          </RouterLink>
        </template>
        <template v-else>
          <label class="field-label" for="setup-key"
            >Clave temporal de configuración</label
          >
          <input
            id="setup-key"
            v-model="setupKey"
            type="password"
            autocomplete="off"
            minlength="32"
            maxlength="256"
            required
            :disabled="loading"
          />

          <div class="setup-fields-row">
            <div class="setup-field">
              <label class="field-label" for="company-name"
                >Nombre del comercio</label
              >
              <input
                id="company-name"
                v-model.trim="companyName"
                required
                minlength="2"
                maxlength="180"
                :disabled="loading"
              />
            </div>
            <div class="setup-field">
              <label class="field-label" for="branch-name"
                >Sucursal inicial</label
              >
              <input
                id="branch-name"
                v-model.trim="branchName"
                required
                minlength="2"
                maxlength="160"
                :disabled="loading"
              />
            </div>
          </div>
          <label class="field-label" for="branch-code"
            >Código de sucursal</label
          >
          <input
            id="branch-code"
            v-model.trim="branchCode"
            required
            maxlength="40"
            :disabled="loading"
          />

          <section
            v-for="(owner, index) in owners"
            :key="index"
            class="owner-form-card"
          >
            <h3>Propietario {{ index + 1 }}</h3>
            <label class="field-label" :for="`owner-name-${index}`"
              >Nombre completo</label
            >
            <input
              :id="`owner-name-${index}`"
              v-model.trim="owner.full_name"
              required
              minlength="2"
              maxlength="180"
              :disabled="loading"
            />
            <label class="field-label" :for="`owner-email-${index}`"
              >Correo electrónico</label
            >
            <input
              :id="`owner-email-${index}`"
              v-model.trim="owner.email"
              type="email"
              autocomplete="email"
              required
              maxlength="254"
              :disabled="loading"
            />
            <div class="setup-fields-row">
              <div class="setup-field">
                <label class="field-label" :for="`owner-password-${index}`"
                  >Contraseña nueva</label
                >
                <input
                  :id="`owner-password-${index}`"
                  v-model="owner.password"
                  type="password"
                  autocomplete="new-password"
                  minlength="12"
                  maxlength="256"
                  required
                  :disabled="loading"
                />
              </div>
              <div class="setup-field">
                <label class="field-label" :for="`owner-confirm-${index}`"
                  >Confirmar contraseña</label
                >
                <input
                  :id="`owner-confirm-${index}`"
                  v-model="owner.passwordConfirm"
                  type="password"
                  autocomplete="new-password"
                  minlength="12"
                  maxlength="256"
                  required
                  :disabled="loading"
                />
              </div>
            </div>
          </section>

          <p v-if="errorMessage" class="form-message is-error" role="alert">
            {{ errorMessage }}
          </p>
          <p class="setup-private-note">
            Las contraseñas se protegen con Argon2. La clave temporal y las
            contraseñas no se guardan en el navegador después de enviar el
            formulario.
          </p>
          <button class="login-submit" type="submit" :disabled="loading">
            {{
              loading
                ? "Creando las tres cuentas…"
                : "Crear comercio y propietarios"
            }}
            <span aria-hidden="true">→</span>
          </button>
        </template>
      </form>
    </section>
  </main>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { RouterLink } from "vue-router";

import { ApiError } from "../services/apiClient";
import {
  createInitialOwners,
  getInitialSetupStatus,
} from "../services/authService";

const checking = ref(true);
const available = ref(false);
const loading = ref(false);
const complete = ref(false);
const setupKey = ref("");
const companyName = ref("");
const branchName = ref("Matriz");
const branchCode = ref("MATRIZ");
const errorMessage = ref("");
const owners = reactive([
  { full_name: "", email: "", password: "", passwordConfirm: "" },
  { full_name: "", email: "", password: "", passwordConfirm: "" },
  { full_name: "", email: "", password: "", passwordConfirm: "" },
]);

onMounted(async () => {
  try {
    available.value = (await getInitialSetupStatus()).available;
  } catch {
    available.value = false;
  } finally {
    checking.value = false;
  }
});

async function submit(): Promise<void> {
  errorMessage.value = "";
  const normalizedEmails = owners.map((owner) =>
    owner.email.trim().toLowerCase(),
  );
  if (new Set(normalizedEmails).size !== 3) {
    errorMessage.value =
      "Cada propietario debe tener un correo electrónico distinto.";
    return;
  }
  if (owners.some((owner) => owner.password !== owner.passwordConfirm)) {
    errorMessage.value = "Las contraseñas de cada propietario deben coincidir.";
    return;
  }

  loading.value = true;
  try {
    await createInitialOwners({
      setup_key: setupKey.value,
      company_name: companyName.value,
      branch_name: branchName.value,
      branch_code: branchCode.value,
      owners: owners.map(({ full_name, email, password }) => ({
        full_name,
        email,
        password,
      })) as [
        { full_name: string; email: string; password: string },
        { full_name: string; email: string; password: string },
        { full_name: string; email: string; password: string },
      ],
    });
    setupKey.value = "";
    for (const owner of owners) {
      owner.password = "";
      owner.passwordConfirm = "";
    }
    complete.value = true;
    available.value = false;
  } catch (error) {
    errorMessage.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo completar el alta inicial. Intenta nuevamente.";
  } finally {
    loading.value = false;
  }
}
</script>
