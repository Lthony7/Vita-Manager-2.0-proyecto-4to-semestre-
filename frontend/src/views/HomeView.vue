<template>
  <div class="home-view">
    <section class="welcome-block">
      <div>
        <p class="eyebrow">BASE DE LA PLATAFORMA</p>
        <h1>Una base clara para crecer con tu negocio.</h1>
        <p class="welcome-copy">
          Vita Manager 2.0 está preparando su plataforma web multiempresa. Esta
          etapa establece sus cimientos de API, seguridad y datos.
        </p>
      </div>
      <div class="welcome-art" aria-hidden="true">
        <div class="art-ring ring-one"></div>
        <div class="art-ring ring-two"></div>
        <div class="art-leaf">v</div>
      </div>
    </section>

    <ReadinessCard />

    <section class="foundation-section" aria-labelledby="foundation-heading">
      <div class="section-heading">
        <div>
          <p class="eyebrow">ALCANCE DE ESTA ETAPA</p>
          <h2 id="foundation-heading">Fundamentos en preparación</h2>
        </div>
        <span class="section-note">Sin módulos comerciales todavía</span>
      </div>

      <div class="foundation-grid">
        <article class="foundation-card">
          <div class="card-symbol symbol-api" aria-hidden="true">↔</div>
          <h3>API central</h3>
          <p>
            Un único servicio valida solicitudes y controla el acceso a los
            datos.
          </p>
          <span class="card-tag">FastAPI</span>
        </article>
        <article class="foundation-card">
          <div class="card-symbol symbol-tenant" aria-hidden="true">⌂</div>
          <h3>Contexto por comercio</h3>
          <p>
            La empresa y sucursales autorizadas salen de la membresía validada
            por el servidor.
          </p>
          <span class="card-tag">Multiempresa</span>
        </article>
        <article class="foundation-card">
          <div class="card-symbol symbol-security" aria-hidden="true">◇</div>
          <h3>Seguridad base</h3>
          <p>
            Tokens firmados, contraseñas con Argon2 y permisos revisados en
            backend.
          </p>
          <span class="card-tag">Acceso protegido</span>
        </article>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from "vue";

import ReadinessCard from "../components/ReadinessCard.vue";
import { useSystemStore } from "../stores/systemStore";

const system = useSystemStore();
onMounted(() => void system.refreshReadiness());
</script>
