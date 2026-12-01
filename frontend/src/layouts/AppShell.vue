<template>
  <div class="app-frame">
    <aside class="sidebar" aria-label="Navegación principal">
      <div class="brand-lockup">
        <RouterLink
          class="brand-home"
          :to="{ name: 'home' }"
          aria-label="TraceFlow, inicio"
          ><img
            class="brand-logo"
            src="/brand/traceflow-logo.svg"
            alt="TraceFlow"
        /></RouterLink>
      </div>

      <p class="nav-caption">ESPACIO DE TRABAJO</p>
      <nav class="main-nav">
        <RouterLink class="nav-link" to="/" exact-active-class="is-active">
          <span class="nav-icon" aria-hidden="true">⌂</span>
          <span>Inicio</span>
        </RouterLink>
        <RouterLink
          v-if="auth.canAccessModule('clients')"
          class="nav-link"
          to="/clientes"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">♧</span>
          <span>Clientes</span>
        </RouterLink>
        <RouterLink
          v-if="auth.canAccessModule('catalog')"
          class="nav-link"
          to="/catalogo"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">▦</span>
          <span>Productos e inventario</span>
        </RouterLink>
        <RouterLink
          v-if="auth.canAccessModule('sales')"
          class="nav-link"
          to="/ventas"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">＄</span>
          <span>Ventas y facturas</span>
        </RouterLink>
        <RouterLink
          v-if="auth.canAccessModule('cash')"
          class="nav-link"
          to="/caja"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">▣</span>
          <span>Caja</span>
        </RouterLink>
        <RouterLink
          v-if="auth.canAccessModule('purchases')"
          class="nav-link"
          to="/compras"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">▤</span>
          <span>Compras y proveedores</span>
        </RouterLink>
        <RouterLink
          v-if="auth.canAccessModule('expenses')"
          class="nav-link"
          to="/gastos"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">−</span>
          <span>Gastos</span>
        </RouterLink>
        <RouterLink
          v-if="auth.hasPermission('users:manage')"
          class="nav-link"
          to="/usuarios"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">♙</span>
          <span>Usuarios</span>
        </RouterLink>
        <RouterLink
          v-if="auth.hasPermission('roles:manage')"
          class="nav-link"
          to="/roles"
          active-class="is-active"
        >
          <span class="nav-icon" aria-hidden="true">⚿</span>
          <span>Roles y permisos</span>
        </RouterLink>
        <RouterLink
          v-if="auth.hasPermission('reports:read')"
          class="nav-link"
          to="/reportes"
          active-class="is-active"
          ><span class="nav-icon" aria-hidden="true">▥</span
          ><span>Reportes</span></RouterLink
        >
      </nav>

      <div class="sidebar-bottom">
        <span class="environment-dot" aria-hidden="true"></span>
        <span>Entorno de desarrollo</span>
      </div>
    </aside>

    <div class="main-column">
      <header class="topbar">
        <div class="breadcrumb">
          <span>Plataforma</span><span class="breadcrumb-separator">/</span
          >{{
            $route.name === "clients"
              ? "Clientes"
              : $route.name === "catalog"
                ? "Catálogo e inventario"
                : $route.name === "sales"
                  ? "Ventas y facturas"
                  : $route.name === "cash"
                    ? "Caja"
                    : $route.name === "purchases"
                      ? "Compras y proveedores"
                      : $route.name === "expenses"
                        ? "Gastos"
                        : $route.name === "users"
                          ? "Usuarios"
                          : $route.name === "roles"
                            ? "Roles y permisos"
                            : $route.name === "reports"
                              ? "Reportes"
                              : "Inicio"
          }}
        </div>
        <div class="topbar-meta">
          <span class="topbar-indicator"></span>
          <span class="tenant-label">TraceFlow</span>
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
        TraceFlow <span>•</span> Espacio de trabajo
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
