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
    <div class="clients-toolbar">
      <label class="client-field"
        >Sucursal<select
          v-model="filterBranch"
          @change="
            page = 1;
            load();
          "
        >
          <option value="">Todas las autorizadas</option>
          <option v-for="(id, i) in branches" :key="id" :value="id">
            Sucursal {{ i + 1 }}
          </option>
        </select></label
      ><label class="client-field"
        >Desde<input
          v-model="from"
          type="date"
          @change="
            page = 1;
            load();
          " /></label
      ><label class="client-field"
        >Hasta<input
          v-model="to"
          type="date"
          @change="
            page = 1;
            load();
          "
      /></label>
    </div>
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
            <th>Estado</th>
            <th></th>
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
            <td>{{ item.status === "void" ? "Anulado" : "Registrado" }}</td>
            <td>
              <button
                v-if="item.status === 'posted'"
                type="button"
                @click="startVoid(item)"
              >
                Anular con compensación
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <nav class="client-pagination">
      <button
        type="button"
        :disabled="page === 1 || loading"
        @click="
          page--;
          load();
        "
      >
        Anterior</button
      ><span>Página {{ page }}</span
      ><button
        type="button"
        :disabled="items.length < 50 || loading"
        @click="
          page++;
          load();
        "
      >
        Siguiente
      </button>
    </nav>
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
    <div v-if="voiding" class="client-modal-backdrop">
      <form class="client-modal" @submit.prevent="voidExpense">
        <h2>Anular gasto</h2>
        <p>{{ voiding.description }} · {{ money(voiding.amount) }}</p>
        <p>
          Registra esta anulación cuando corresponda revertir el pago. La
          compensación se guardará en la caja abierta de la misma sucursal.
        </p>
        <label class="client-field"
          >Motivo<textarea
            v-model.trim="voidReason"
            required
            minlength="5"
            maxlength="240"
          ></textarea>
        </label>
        <p v-if="voidError" class="form-message is-error" role="alert">
          {{ voidError }}
        </p>
        <div class="modal-actions">
          <button type="button" :disabled="saving" @click="voiding = null">
            Cancelar</button
          ><button class="clients-primary" :disabled="saving">
            Confirmar anulación
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { apiRequest } from "../services/apiClient";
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
const expenseKey = ref(crypto.randomUUID());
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
const page = ref(1),
  filterBranch = ref(""),
  from = ref(""),
  to = ref("");
async function load(): Promise<void> {
  if (!auth.accessToken) return;
  loading.value = true;
  loadError.value = "";
  try {
    const query = new URLSearchParams({ page: String(page.value) });
    if (filterBranch.value) query.set("branch_id", filterBranch.value);
    if (from.value)
      query.set("date_from", new Date(`${from.value}T00:00:00`).toISOString());
    if (to.value)
      query.set("date_to", new Date(`${to.value}T23:59:59.999`).toISOString());
    items.value = await listExpenses(auth.accessToken, query);
  } catch (error) {
    loadError.value =
      error instanceof Error ? error.message : "Error inesperado.";
  } finally {
    loading.value = false;
  }
}
async function submit(): Promise<void> {
  if (!auth.accessToken || saving.value) return;
  saving.value = true;
  formError.value = "";
  try {
    await createExpense(
      auth.accessToken,
      { ...form, receipt_reference: form.receipt_reference || null },
      expenseKey.value,
    );
    expenseKey.value = crypto.randomUUID();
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
const voiding = ref<ExpenseRecord | null>(null),
  voidReason = ref(""),
  voidError = ref(""),
  voidKey = ref("");
function startVoid(item: ExpenseRecord) {
  voiding.value = item;
  voidReason.value = "";
  voidError.value = "";
  voidKey.value = crypto.randomUUID();
}
async function voidExpense() {
  if (!voiding.value || saving.value) return;
  saving.value = true;
  voidError.value = "";
  try {
    await apiRequest(`/expenses/${voiding.value.id}/void`, {
      method: "POST",
      accessToken: auth.accessToken!,
      headers: { "Idempotency-Key": voidKey.value },
      body: { reason: voidReason.value },
    });
    voiding.value = null;
    message.value = "Gasto anulado con movimiento compensatorio.";
    isError.value = false;
    await load();
  } catch (e) {
    voidError.value =
      e instanceof Error ? e.message : "No se pudo anular el gasto.";
  } finally {
    saving.value = false;
  }
}
onMounted(() => void load());
</script>
