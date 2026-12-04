<template>
  <main class="login-page">
    <section class="login-brand-panel" aria-label="TraceFlow">
      <div class="login-brand-content">
        <div class="brand-lockup login-brand-lockup">
          <img
            class="login-brand-logo"
            src="/brand/traceflow-logo.svg"
            alt="TraceFlow"
          />
        </div>
        <div class="login-brand-copy">
          <p class="eyebrow">GESTIÓN PARA TU COMERCIO</p>
          <h1>Todo tu negocio, en un espacio seguro.</h1>
          <p>
            Ingresa con tu cuenta para continuar al espacio de trabajo
            autorizado.
          </p>
        </div>
      </div>
      <p class="login-brand-footer">TraceFlow · Plataforma comercial</p>
    </section>

    <section class="login-form-panel">
      <form class="login-card" @submit.prevent="submit">
        <template v-if="!auth.memberships.length">
          <p v-if="setupComplete" class="form-message is-success" role="status">
            {{ setupComplete }}
          </p>
          <p class="eyebrow login-eyebrow">BIENVENIDO</p>
          <h2>Iniciar sesión</h2>
          <p class="login-description">
            Usa el correo y la contraseña de tu cuenta.
          </p>

          <label class="field-label" for="email">Correo electrónico</label>
          <input
            id="email"
            v-model.trim="email"
            autocomplete="username"
            type="email"
            required
            maxlength="254"
            placeholder="nombre@comercio.com"
            :disabled="auth.loading"
          />

          <label class="field-label" for="password">Contraseña</label>
          <input
            id="password"
            v-model="password"
            autocomplete="current-password"
            type="password"
            required
            maxlength="256"
            placeholder="Tu contraseña"
            :disabled="auth.loading"
          />

          <p v-if="errorMessage" class="form-message is-error" role="alert">
            {{ errorMessage }}
          </p>
          <button class="login-submit" type="submit" :disabled="auth.loading">
            {{ auth.loading ? "Verificando acceso…" : "Continuar" }}
            <span aria-hidden="true">→</span>
          </button>
          <RouterLink
            v-if="setupAvailable"
            class="setup-link"
            :to="{ name: 'initial-setup' }"
          >
            Configurar las tres cuentas de plataforma
          </RouterLink>
          <RouterLink class="setup-link" :to="{ name: 'platform-login' }">
            Registrar o administrar un negocio
          </RouterLink>
        </template>

        <template v-else>
          <p class="eyebrow login-eyebrow">SELECCIÓN DE ESPACIO</p>
          <h2>Elige un comercio</h2>
          <p class="login-description">
            Tu cuenta tiene acceso a más de un comercio. Selecciona el espacio
            al que quieres ingresar.
          </p>
          <div
            class="membership-options"
            role="group"
            aria-label="Comercios disponibles"
          >
            <button
              v-for="membership in auth.memberships"
              :key="membership.membership_id"
              class="membership-option"
              type="button"
              :disabled="auth.loading"
              @click="selectMembership(membership.membership_id)"
            >
              <span class="membership-symbol" aria-hidden="true">⌂</span>
              <span>{{ membership.company_name }}</span>
              <span class="membership-arrow" aria-hidden="true">→</span>
            </button>
          </div>
          <p v-if="errorMessage" class="form-message is-error" role="alert">
            {{ errorMessage }}
          </p>
          <button
            class="text-button login-back"
            type="button"
            @click="auth.memberships = []"
          >
            ← Volver al inicio de sesión
          </button>
        </template>

        <p class="login-security-note">
          <span aria-hidden="true">◇</span> Acceso protegido por tu organización
        </p>
      </form>
    </section>
  </main>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { ApiError } from "../services/apiClient";
import { getInitialSetupStatus } from "../services/authService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const router = useRouter();
const email = ref("");
const password = ref("");
const errorMessage = ref("");
const setupAvailable = ref(false);
const setupComplete = ref(
  new URLSearchParams(window.location.search).get("setup") === "complete"
    ? "Las cuentas están creadas. Ya pueden iniciar sesión."
    : "",
);

onMounted(async () => {
  try {
    setupAvailable.value = (await getInitialSetupStatus()).available;
  } catch {
    setupAvailable.value = false;
  }
});

async function submit(): Promise<void> {
  errorMessage.value = "";
  try {
    const result = await auth.signIn(email.value, password.value);
    if (result === "signed-in") {
      password.value = "";
      await router.replace({ name: "home" });
    }
  } catch (error) {
    errorMessage.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo completar el inicio de sesión. Intenta de nuevo.";
  }
}

async function selectMembership(membershipId: string): Promise<void> {
  errorMessage.value = "";
  try {
    await auth.signIn(email.value, password.value, membershipId);
    password.value = "";
    await router.replace({ name: "home" });
  } catch (error) {
    errorMessage.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo abrir ese comercio. Intenta de nuevo.";
  }
}
</script>
