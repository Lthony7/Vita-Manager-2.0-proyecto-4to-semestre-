<template>
  <section class="cash-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">CONTROL DE EFECTIVO</p>
        <h1>Caja</h1>
        <p class="clients-intro">
          Abre una caja por sucursal, registra ingresos y egresos y cierra con
          arqueo.
        </p>
      </div>
      <span v-if="session" class="sale-status sale-paid">Caja abierta</span>
      <span v-else class="sale-status sale-pending">Caja cerrada</span>
    </header>

    <p
      v-if="message"
      class="client-message"
      :class="{ 'is-error': messageIsError }"
      role="status"
    >
      {{ message }}
    </p>
    <label class="client-field branch-picker"
      >Sucursal<select v-model="branchId">
        <option value="" disabled>Selecciona sucursal</option>
        <option v-for="(id, index) in branches" :key="id" :value="id">
          Sucursal {{ index + 1 }} · {{ id.slice(0, 8) }}
        </option>
      </select></label
    >
    <div v-if="loading" class="clients-state" role="status">
      Consultando caja…
    </div>
    <div v-else-if="!branchId" class="clients-state clients-empty">
      <h2>Tu cuenta no tiene sucursales asignadas</h2>
      <p>Solicita al administrador del comercio que revise tu membresía.</p>
    </div>
    <template v-else-if="session">
      <div class="cash-summary-grid">
        <article>
          <span>Fondo inicial</span
          ><strong>{{ money(session.opening_cash) }}</strong>
        </article>
        <article>
          <span>Efectivo esperado</span
          ><strong>{{
            money(session.expected_cash ?? session.opening_cash)
          }}</strong>
        </article>
        <article>
          <span>Sesión iniciada</span
          ><strong>{{ formatDate(session.opened_at) }}</strong>
        </article>
      </div>
      <div class="cash-actions">
        <button
          class="clients-primary"
          type="button"
          @click="startMovement('income')"
        >
          + Ingreso / retiro</button
        ><button class="modal-cancel" type="button" @click="startClose">
          Cerrar caja
        </button>
      </div>
      <section class="cash-movements">
        <div class="section-heading">
          <div>
            <p class="eyebrow">TRAZABILIDAD</p>
            <h2>Movimientos de caja</h2>
          </div>
          <button class="text-button" type="button" @click="refresh">
            Actualizar
          </button>
        </div>
        <div v-if="!movements.length" class="clients-state">
          Todavía no hay movimientos en esta sesión.
        </div>
        <div v-else class="clients-table-wrap">
          <table class="clients-table">
            <thead>
              <tr>
                <th>Descripción</th>
                <th>Fecha</th>
                <th>Método</th>
                <th>Tipo</th>
                <th>Monto</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in movements" :key="item.id">
                <td>{{ item.description }}</td>
                <td>{{ formatDate(item.created_at) }}</td>
                <td>
                  {{
                    item.method === "cash"
                      ? "Efectivo"
                      : item.method === "transfer"
                        ? "Transferencia"
                        : item.method === "card"
                          ? "Tarjeta"
                          : "Otro"
                  }}
                </td>
                <td>
                  {{ item.movement_type === "income" ? "Ingreso" : "Egreso" }}
                </td>
                <td
                  :class="
                    item.movement_type === 'income'
                      ? 'movement-entry'
                      : 'movement-exit'
                  "
                >
                  {{ item.movement_type === "income" ? "+" : "−"
                  }}{{ money(item.amount) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
    <div v-else class="clients-state clients-empty">
      <div class="empty-symbol" aria-hidden="true">▣</div>
      <h2>No hay una caja abierta</h2>
      <p>
        Abre la caja de esta sucursal para recibir pagos y registrar
        movimientos.
      </p>
      <button class="clients-primary" type="button" @click="openForm = true">
        Abrir caja
      </button>
    </div>

    <div
      v-if="openForm"
      class="client-modal-backdrop"
      @click.self="openForm = false"
    >
      <form class="client-modal" @submit.prevent="submitOpen">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="openForm = false"
        >
          ×
        </button>
        <p class="eyebrow">INICIO DE SESIÓN DE CAJA</p>
        <h2>Abrir caja</h2>
        <p class="modal-description">
          El fondo inicial de efectivo se usará para calcular el saldo esperado
          al cierre.
        </p>
        <label class="client-field"
          >Fondo inicial<input
            v-model="openingCash"
            type="number"
            min="0"
            step="0.01"
            required
        /></label>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="openForm = false"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Abriendo…" : "Abrir caja" }}
          </button>
        </div>
      </form>
    </div>

    <div
      v-if="movementType"
      class="client-modal-backdrop"
      @click.self="movementType = null"
    >
      <form class="client-modal" @submit.prevent="submitMovement">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="movementType = null"
        >
          ×
        </button>
        <p class="eyebrow">MOVIMIENTO MANUAL</p>
        <h2>
          {{
            movementType === "income" ? "Registrar ingreso" : "Registrar egreso"
          }}
        </h2>
        <label class="client-field"
          >Monto<input
            v-model="movementAmount"
            type="number"
            min="0.01"
            step="0.01"
            required /></label
        ><label class="client-field"
          >Descripción<input
            v-model.trim="movementDescription"
            minlength="3"
            maxlength="240"
            required
        /></label>
        <p class="modal-hint">
          Los pagos de ventas se agregan automáticamente desde su factura. Usa
          este formulario para otros ingresos o egresos.
        </p>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="movementType = null"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Guardando…" : "Guardar movimiento" }}
          </button>
        </div>
      </form>
    </div>

    <div
      v-if="closeForm"
      class="client-modal-backdrop"
      @click.self="closeForm = false"
    >
      <form class="client-modal" @submit.prevent="submitClose">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="closeForm = false"
        >
          ×
        </button>
        <p class="eyebrow">ARQUEO DE CAJA</p>
        <h2>Cerrar caja</h2>
        <p class="modal-description">
          Efectivo esperado:
          <strong>{{
            money(session?.expected_cash ?? session?.opening_cash ?? "0")
          }}</strong
          >. Ingresa el efectivo contado.
        </p>
        <label class="client-field"
          >Efectivo contado<input
            v-model="countedCash"
            type="number"
            min="0"
            step="0.01"
            required
        /></label>
        <label class="client-field"
          >Explicación del arqueo (obligatoria si hay diferencia)<textarea
            v-model="closingNote"
            maxlength="500"
          ></textarea>
        </label>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="closeForm = false"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Cerrando…" : "Confirmar cierre" }}
          </button>
        </div>
      </form>
    </div>

    <div
      v-if="closedResult"
      class="client-modal-backdrop"
      @click.self="closedResult = null"
    >
      <section class="client-modal">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="closedResult = null"
        >
          ×
        </button>
        <p class="eyebrow">CIERRE COMPLETADO</p>
        <h2>Arqueo de caja</h2>
        <div class="invoice-totals">
          <p>
            <span>Efectivo esperado</span
            ><strong>{{ money(closedResult.expected_cash ?? "0") }}</strong>
          </p>
          <p>
            <span>Efectivo contado</span
            ><strong>{{ money(closedResult.counted_cash ?? "0") }}</strong>
          </p>
          <p>
            <span>Diferencia</span
            ><strong>{{ money(closedResult.difference ?? "0") }}</strong>
          </p>
        </div>
        <div class="modal-actions">
          <button
            class="clients-primary"
            type="button"
            @click="closedResult = null"
          >
            Aceptar
          </button>
        </div>
      </section>
    </div>
    <CashHistory
      v-if="branchId"
      :key="branchId + historyVersion"
      :branch-id="branchId"
      @changed="refresh"
    />
  </section>
</template>

<script setup lang="ts">
import CashHistory from "../components/CashHistory.vue";
import { onMounted, ref, watch } from "vue";
import { ApiError } from "../services/apiClient";
import {
  addCashMovement,
  closeCashSession,
  currentCashSession,
  listCashMovements,
  openCashSession,
  type CashMovementRecord,
  type CashSessionRecord,
} from "../services/transactionsService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const branches = auth.profile?.branch_ids ?? [];
const branchId = ref(branches[0] ?? "");
const session = ref<CashSessionRecord | null>(null);
const movements = ref<CashMovementRecord[]>([]);
const loading = ref(true);
const saving = ref(false);
const message = ref("");
const messageIsError = ref(false);
const formError = ref("");
const openForm = ref(false);
const closeForm = ref(false);
const movementType = ref<"income" | "expense" | null>(null);
const openingCash = ref("0.00");
const countedCash = ref("");
const closingNote = ref("");
const historyVersion = ref(0);
const movementAmount = ref("");
const movementDescription = ref("");
const movementKey = ref("");
const closedResult = ref<CashSessionRecord | null>(null);

onMounted(() => void refresh());
watch(branchId, () => void refresh());
function money(value: string): string {
  return new Intl.NumberFormat("es-EC", {
    style: "currency",
    currency: "USD",
  }).format(Number(value));
}
function formatDate(value: string): string {
  return new Intl.DateTimeFormat("es-EC", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}
async function refresh(): Promise<void> {
  if (!auth.accessToken || !branchId.value) {
    loading.value = false;
    return;
  }
  loading.value = true;
  try {
    session.value = await currentCashSession(auth.accessToken, branchId.value);
    movements.value = session.value
      ? await listCashMovements(auth.accessToken, session.value.id)
      : [];
    message.value = "";
    messageIsError.value = false;
  } catch (error) {
    message.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo consultar la caja.";
    messageIsError.value = true;
  } finally {
    loading.value = false;
  }
}
async function submitOpen(): Promise<void> {
  if (!auth.accessToken || !branchId.value) return;
  saving.value = true;
  formError.value = "";
  try {
    session.value = await openCashSession(
      auth.accessToken,
      branchId.value,
      openingCash.value,
    );
    openForm.value = false;
    message.value = "Caja abierta para esta sucursal.";
    messageIsError.value = false;
    await refresh();
  } catch (error) {
    formError.value =
      error instanceof ApiError ? error.message : "No se pudo abrir la caja.";
  } finally {
    saving.value = false;
  }
}
function startMovement(type: "income" | "expense"): void {
  movementType.value = type;
  movementAmount.value = "";
  movementDescription.value = "";
  movementKey.value = crypto.randomUUID();
  formError.value = "";
}
async function submitMovement(): Promise<void> {
  if (!auth.accessToken || !session.value || !movementType.value) return;
  saving.value = true;
  formError.value = "";
  try {
    await addCashMovement(
      auth.accessToken,
      session.value.id,
      {
        movement_type: movementType.value,
        amount: movementAmount.value,
        description: movementDescription.value,
      },
      movementKey.value,
    );
    movementType.value = null;
    message.value = "Movimiento agregado a la caja.";
    messageIsError.value = false;
    await refresh();
  } catch (error) {
    formError.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo registrar el movimiento.";
  } finally {
    saving.value = false;
  }
}
function startClose(): void {
  countedCash.value =
    session.value?.expected_cash ?? session.value?.opening_cash ?? "0.00";
  formError.value = "";
  closeForm.value = true;
}
async function submitClose(): Promise<void> {
  if (!auth.accessToken || !session.value) return;
  saving.value = true;
  formError.value = "";
  try {
    closedResult.value = await closeCashSession(
      auth.accessToken,
      session.value.id,
      countedCash.value,
      closingNote.value,
    );
    closeForm.value = false;
    historyVersion.value++;
    message.value = "Caja cerrada y diferencia de arqueo calculada.";
    messageIsError.value = false;
    await refresh();
  } catch (error) {
    formError.value =
      error instanceof ApiError ? error.message : "No se pudo cerrar la caja.";
  } finally {
    saving.value = false;
  }
}
</script>
