<template>
  <div class="app-frame">
    <aside class="sidebar" aria-label="Administración global">
      <div class="brand-lockup">
        <RouterLink
          class="brand-home"
          to="/plataforma"
          aria-label="TraceFlow, plataforma"
          ><img
            class="brand-logo"
            src="/brand/traceflow-logo.svg"
            alt="TraceFlow"
        /></RouterLink>
      </div>
      <p class="nav-caption">PLATAFORMA GLOBAL</p>
      <nav class="main-nav">
        <RouterLink
          class="nav-link"
          to="/plataforma"
          exact-active-class="is-active"
          >Resumen global</RouterLink
        >
        <RouterLink
          class="nav-link"
          to="/plataforma/empresas"
          active-class="is-active"
          >Empresas</RouterLink
        >
        <RouterLink
          class="nav-link"
          to="/plataforma/planes"
          active-class="is-active"
          >Planes</RouterLink
        >
        <RouterLink
          class="nav-link"
          to="/plataforma/suscripciones"
          active-class="is-active"
          >Suscripciones</RouterLink
        >
        <RouterLink
          class="nav-link"
          to="/plataforma/accesos"
          active-class="is-active"
          >Accesos globales</RouterLink
        >
        <RouterLink
          class="nav-link"
          to="/plataforma/auditoria"
          active-class="is-active"
          >Auditoría</RouterLink
        >
      </nav>
      <div class="sidebar-bottom">
        <RouterLink to="/iniciar-sesion">Ir a mi comercio</RouterLink>
      </div>
    </aside>
    <div class="main-column">
      <header class="topbar">
        <div class="breadcrumb">TraceFlow / Administración global</div>
        <div class="topbar-meta">
          <span
            >{{ auth.profile?.full_name }} ·
            {{
              auth.profile?.role === "administrator"
                ? "Administrador"
                : "Auditor"
            }}</span
          ><button
            type="button"
            class="signout-button"
            :disabled="leaving"
            @click="leave"
          >
            {{ leaving ? "Cerrando…" : "Cerrar sesión global" }}
          </button>
        </div>
      </header>
      <main class="page-content">
        <p v-if="error" class="form-message is-error" role="alert">
          {{ error }}
        </p>
        <RouterView />
      </main>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref } from "vue";
import { RouterLink, RouterView, useRouter } from "vue-router";
import { usePlatformStore } from "../stores/platformStore";
const auth = usePlatformStore(),
  router = useRouter();
const leaving = ref(false),
  error = ref("");
async function leave() {
  leaving.value = true;
  error.value = "";
  try {
    await auth.signOut();
    await router.replace({ name: "platform-login" });
  } catch (e) {
    error.value =
      e instanceof Error
        ? e.message
        : "No se pudo cerrar la sesión. Reintenta.";
  } finally {
    leaving.value = false;
  }
}
</script>
