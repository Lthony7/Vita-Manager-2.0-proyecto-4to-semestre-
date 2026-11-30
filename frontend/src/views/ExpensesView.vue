<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">CONTROL ADMINISTRATIVO</p>
        <h1>Gastos</h1>
        <p class="clients-intro">
          Registra y consulta gastos por sucursal, vinculados a caja y a su
          comprobante.
        </p>
      </div>
      <button class="clients-primary" type="button" @click="formOpen = true">
        + Registrar gasto
      </button>
    </header>
    <p
      v-if="message"
      class="client-message"
      :class="{ 'is-error': isError }"
      role="status"
    >
      {{ message }}
    </p>
    <div v-if="loading" class="clients-state" role="status">
      Cargando gastos…
    </div>
    <div v-else-if="loadError" class="clients-state clients-empty">
      <h2>No se pudieron cargar los gastos</h2>
      <p>{{ loadError }}</p>
      <button class="clients-primary" @click="load">Reintentar</button>
    </div>
    <div v-else-if="!items.length" class="clients-state clients-empty">
      <div class="empty-symbol" aria-hidden="true">−</div>
      <h2>Aún no hay gastos</h2>
      <p>Para guardar un gasto la sucursal debe tener una caja abierta.</p>
      <button class="clients-primary" @click="formOpen = true">
        Registrar primer gasto
      </button>
    </div>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Categoría</th>
            <th>Descripción</th>
            <th>Fecha</th>
            <th>Método</th>
            <th>Comprobante</th>
            <th>Monto</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>{{ item.category }}</td>
            <td>{{ item.description }}</td>
            <td>{{ date(item.created_at) }}</td>
            <td>{{ method(item.payment_method) }}</td>
            <td>{{ item.receipt_reference || "—" }}</td>
            <td>{{ money(item.amount) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div
      v-if="formOpen"
      class="client-modal-backdrop"
      @click.self="formOpen = false"
    >
      <form class="client-modal" @submit.prevent="submit">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="formOpen = false"
        >
          ×
        </button>
        <p class="eyebrow">NUEVA OPERACIÓN</p>
        <h2>Registrar gasto</h2>
        <label class="client-field"
          >Sucursal<select v-model="form.branch_id" required>
            <option value="" disabled>Selecciona sucursal</option>
            <option v-for="(id, i) in branches" :key="id" :value="id">
              Sucursal {{ i + 1 }} · {{ id.slice(0, 8) }}
            </option>
          </select></label
        >
        <label class="client-field"
          >Categoría<input
            v-model.trim="form.category"
            maxlength="80"
            required
            placeholder="Servicios, transporte…" /></label
        ><label class="client-field"
          >Descripción<input
            v-model.trim="form.description"
            maxlength="240"
            required /></label
        ><label class="client-field"
          >Monto<input
            v-model="form.amount"
            type="number"
            min="0.01"
            step="0.01"
            required
        /></label>
        <label class="client-field"
          >Método de pago<select v-model="form.payment_method">
            <option value="cash">Efectivo</option>
            <option value="transfer">Transferencia</option>
            <option value="card">Tarjeta</option>
            <option value="other">Otro</option>
          </select></label
        ><label class="client-field"
          >Referencia del comprobante<input
            v-model.trim="form.receipt_reference"
            maxlength="100"
        /></label>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="formOpen = false"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Guardando…" : "Guardar gasto" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  createExpense,
  listExpenses,
  type ExpenseRecord,
} from "../services/transactionsService";
import { useAuthStore } from "../stores/authStore";
const auth = useAuthStore();
const items = ref<ExpenseRecord[]>([]);
const branches = auth.profile?.branch_ids ?? [];
const loading = ref(true);
const saving = ref(false);
const formOpen = ref(false);
const loadError = ref("");
const formError = ref("");
const message = ref("");
const isError = ref(false);
const form = reactive({
  branch_id: branches[0] ?? "",
  category: "",
  description: "",
  amount: "",
  payment_method: "cash" as ExpenseRecord["payment_method"],
  receipt_reference: "",
});
const money = (value: string) =>
  new Intl.NumberFormat("es-EC", { style: "currency", currency: "USD" }).format(
    Number(value),
  );
const date = (value: string) =>
  new Intl.DateTimeFormat("es-EC", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
const method = (value: string) =>
  ({
    cash: "Efectivo",
    transfer: "Transferencia",
    card: "Tarjeta",
    other: "Otro",
  })[value] ?? value;
async function load(): Promise<void> {
  if (!auth.accessToken) return;
  loading.value = true;
  loadError.value = "";
  try {
    items.value = await listExpenses(auth.accessToken);
  } catch (error) {
    loadError.value =
      error instanceof Error ? error.message : "Error inesperado.";
  } finally {
    loading.value = false;
  }
}
async function submit(): Promise<void> {
  if (!auth.accessToken) return;
  saving.value = true;
  formError.value = "";
  try {
    await createExpense(
      auth.accessToken,
      { ...form, receipt_reference: form.receipt_reference || null },
      crypto.randomUUID(),
    );
    formOpen.value = false;
    message.value = "Gasto registrado y reflejado en caja.";
    isError.value = false;
    form.category = "";
    form.description = "";
    form.amount = "";
    form.receipt_reference = "";
    await load();
  } catch (error) {
    formError.value =
      error instanceof Error ? error.message : "No se pudo registrar el gasto.";
  } finally {
    saving.value = false;
  }
}
onMounted(() => void load());
</script>
