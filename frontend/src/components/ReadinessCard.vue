<template>
  <section class="readiness-card" aria-labelledby="readiness-title">
    <div class="readiness-icon" aria-hidden="true">◉</div>
    <div class="readiness-content">
      <div class="readiness-heading">
        <div>
          <p class="eyebrow">CONECTIVIDAD</p>
          <h2 id="readiness-title">Estado de servicios</h2>
        </div>
        <span class="status-pill" :class="statusClass" role="status">
          <span class="status-dot"></span>{{ statusLabel }}
        </span>
      </div>
      <p class="readiness-description">{{ description }}</p>
      <button
        class="text-button"
        type="button"
        :disabled="store.isLoading"
        @click="store.refreshReadiness"
      >
        {{ store.isLoading ? "Verificando…" : "Comprobar conexión" }}
        <span aria-hidden="true">↗</span>
      </button>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";

import { useSystemStore } from "../stores/systemStore";

const store = useSystemStore();
const statusClass = computed(() => {
  if (store.isLoading) return "is-loading";
  return store.isReady
    ? "is-ready"
    : store.isReady === false
      ? "is-error"
      : "is-unknown";
});
const statusLabel = computed(() => {
  if (store.isLoading) return "Comprobando";
  return store.isReady
    ? "Disponible"
    : store.isReady === false
      ? "Sin conexión"
      : "Sin verificar";
});
const description = computed(() => {
  if (store.isLoading)
    return "Consultando el estado de la API y su conexión con PostgreSQL.";
  if (store.isReady)
    return "La API respondió y pudo consultar la base de datos.";
  return (
    store.errorMessage ??
    "Verifica la disponibilidad de la API y la base de datos."
  );
});
</script>
