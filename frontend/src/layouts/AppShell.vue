<template>
  <div class="app-frame">
    <aside class="sidebar" aria-label="Navegación principal">
      <div class="brand-lockup">
        <div class="brand-mark" aria-hidden="true">V</div>
        <div>
          <p class="brand-name">vita<span>manager</span></p>
          <p class="brand-version">PLATAFORMA 2.0</p>
        </div>
      </div>

      <p class="nav-caption">ESPACIO DE TRABAJO</p>
      <nav class="main-nav">
        <RouterLink class="nav-link" to="/" exact-active-class="is-active">
          <span class="nav-icon" aria-hidden="true">⌂</span>
          <span>Inicio</span>
        </RouterLink>
      </nav>

      <div class="sidebar-bottom">
        <span class="environment-dot" aria-hidden="true"></span>
        <span>Entorno de desarrollo</span>
      </div>
    </aside>

    <div class="main-column">
      <header class="topbar">
        <div class="breadcrumb">
          <span>Plataforma</span
          ><span class="breadcrumb-separator">/</span>Fundamentos
        </div>
        <div class="topbar-meta">
          <span class="topbar-indicator"></span>
          <span class="tenant-label">{{ auth.profile?.company_name }}</span>
          <span class="topbar-divider">·</span>
          <span class="user-label">{{ auth.profile?.full_name }}</span>
          <button class="signout-button" type="button" @click="signOut">
            Salir
          </button>
        </div>
      </header>
      <main class="page-content">
        <RouterView />
      </main>
      <footer class="app-footer">
        Vita Manager 2.0 <span>•</span> Espacio de trabajo
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const router = useRouter();

function signOut(): void {
  auth.signOut();
  void router.replace({ name: "login" });
}
</script>
