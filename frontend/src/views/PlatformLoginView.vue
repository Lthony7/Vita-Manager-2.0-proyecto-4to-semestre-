<template>
  <main class="login-page">
    <section class="login-brand-panel" aria-label="TraceFlow">
      <div class="login-brand-content">
        <img
          class="login-brand-logo"
          src="/brand/traceflow-logo.svg"
          alt="TraceFlow"
        />
        <div class="login-brand-copy">
          <p class="eyebrow">ADMINISTRACIÓN DE PLATAFORMA</p>
          <h1>Gestiona TraceFlow.</h1>
          <p>
            Acceso reservado a las cuentas habilitadas para administrar o
            auditar la plataforma.
          </p>
        </div>
      </div>
    </section>
    <section class="login-form-panel">
      <form class="login-card" @submit.prevent="submit">
        <h2>Acceso global</h2>
        <p class="login-description">
          Los permisos de propietario de un comercio no habilitan este panel.
        </p>
        <label class="field-label" for="platform-email"
          >Correo electrónico</label
        >
        <input
          id="platform-email"
          v-model.trim="email"
          type="email"
          maxlength="254"
          autocomplete="username"
          required
          :disabled="auth.loading"
        />
        <label class="field-label" for="platform-password">Contraseña</label>
        <input
          id="platform-password"
          v-model="password"
          type="password"
          maxlength="256"
          autocomplete="current-password"
          required
          :disabled="auth.loading"
        />
        <p v-if="error" class="form-message is-error" role="alert">
          {{ error }}
        </p>
        <button class="login-submit" :disabled="auth.loading">
          {{ auth.loading ? "Verificando…" : "Entrar a la plataforma" }}
        </button>
        <RouterLink class="setup-link" :to="{ name: 'login' }"
          >Acceso a mi comercio</RouterLink
        >
      </form>
    </section>
  </main>
</template>
<script setup lang="ts">
import { ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { usePlatformStore } from "../stores/platformStore";
const auth = usePlatformStore();
const router = useRouter();
const email = ref(""),
  password = ref(""),
  error = ref("");
async function submit() {
  if (auth.loading) return;
  error.value = "";
  try {
    await auth.signIn(email.value, password.value);
    await router.replace({ name: "platform-overview" });
  } catch (e) {
    error.value = e instanceof Error ? e.message : "No se pudo iniciar sesión.";
  } finally {
    password.value = "";
  }
}
</script>
