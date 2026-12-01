<template>
  <section class="cash-movements">
    <h2>Historial y conciliación de caja</h2>
    <p>
      Los cierres conservan sus importes originales. Una compensación se
      registra en la caja actualmente abierta de la misma sucursal.
    </p>
    <button type="button" class="text-button" @click="load">
      Actualizar historial
    </button>
    <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
    <p v-if="message" role="status">{{ message }}</p>
    <p v-if="loading" role="status">Cargando historial…</p>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Apertura</th>
            <th>Estado</th>
            <th>Esperado</th>
            <th>Contado</th>
            <th>Diferencia</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in sessions" :key="item.id">
            <td>{{ date(item.opened_at) }}</td>
            <td>{{ item.status === "closed" ? "Cerrada" : "Abierta" }}</td>
            <td>{{ item.expected_cash }}</td>
            <td>{{ item.counted_cash ?? "Sin arqueo" }}</td>
            <td>{{ item.difference ?? "—" }}</td>
            <td>
              <button type="button" @click="selectSession(item)">
                Ver movimientos
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="!sessions.length">No hay sesiones en esta sucursal.</p>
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
        :disabled="sessions.length < 20 || loading"
        @click="
          page++;
          load();
        "
      >
        Siguiente
      </button>
    </nav>
    <template v-if="selected"
      ><h3>Movimientos del {{ date(selected.opened_at) }}</h3>
      <p v-if="selected.closing_note">
        Explicación del cierre: {{ selected.closing_note }}
      </p>
      <article
        v-for="item in movements"
        :key="item.id"
        class="catalog-list-item"
      >
        <div>
          <strong
            >{{ item.description }} ·
            {{ item.movement_type === "income" ? "+" : "−"
            }}{{ item.amount }}</strong
          ><small
            >{{ date(item.created_at) }} ·
            {{ methods[item.method] ?? item.method }} ·
            {{
              item.affects_cash ? "Afecta efectivo" : "No afecta efectivo"
            }}</small
          ><small v-if="item.reversal_of_id"
            >Compensa el movimiento {{ item.reversal_of_id }}</small
          >
        </div>
        <button
          v-if="!item.source_type && !item.reversal_of_id"
          type="button"
          @click="startReversal(item)"
        >
          Compensar movimiento manual
        </button>
      </article></template
    >
    <div
      v-if="reversing"
      class="client-modal-backdrop"
      @click.self="!saving && (reversing = null)"
    >
      <form class="client-modal" @submit.prevent="reverse">
        <h2>Compensar movimiento</h2>
        <p>{{ reversing.description }} · {{ reversing.amount }}</p>
        <p>
          El original se conservará. Se registrará el importe contrario en la
          caja abierta de esta sucursal.
        </p>
        <label class="client-field"
          >Motivo<textarea
            v-model.trim="reason"
            required
            minlength="5"
            maxlength="240"
          ></textarea>
        </label>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button type="button" :disabled="saving" @click="reversing = null">
            Cancelar</button
          ><button class="clients-primary" :disabled="saving">
            {{ saving ? "Guardando…" : "Registrar compensación" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { apiRequest } from "../services/apiClient";
import {
  listCashMovements,
  type CashSessionRecord,
  type CashMovementRecord,
} from "../services/transactionsService";
import { useAuthStore } from "../stores/authStore";
const props = defineProps<{ branchId: string }>(),
  emit = defineEmits<{ changed: [] }>(),
  auth = useAuthStore();
const sessions = ref<CashSessionRecord[]>([]),
  movements = ref<CashMovementRecord[]>([]),
  selected = ref<CashSessionRecord | null>(null),
  reversing = ref<CashMovementRecord | null>(null);
const page = ref(1),
  loading = ref(false),
  saving = ref(false),
  error = ref(""),
  message = ref(""),
  formError = ref(""),
  reason = ref(""),
  key = ref("");
const date = (value: string) => new Date(value).toLocaleString("es-EC");
const methods: Record<string, string> = {
  cash: "Efectivo",
  card: "Tarjeta",
  transfer: "Transferencia",
  other: "Otro",
};
async function load() {
  loading.value = true;
  error.value = "";
  try {
    sessions.value = await apiRequest<CashSessionRecord[]>(
      `/cash-sessions/history?${new URLSearchParams({ branch_id: props.branchId, page: String(page.value) })}`,
      { accessToken: auth.accessToken! },
    );
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo cargar el historial.";
  } finally {
    loading.value = false;
  }
}
async function selectSession(item: CashSessionRecord) {
  error.value = "";
  selected.value = item;
  movements.value = [];
  try {
    movements.value = await listCashMovements(auth.accessToken!, item.id);
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudieron cargar los movimientos.";
  }
}
function startReversal(item: CashMovementRecord) {
  reversing.value = item;
  reason.value = "";
  formError.value = "";
  key.value = crypto.randomUUID();
}
async function reverse() {
  if (!reversing.value || saving.value) return;
  saving.value = true;
  formError.value = "";
  try {
    await apiRequest(`/cash-movements/${reversing.value.id}/reverse`, {
      method: "POST",
      accessToken: auth.accessToken!,
      headers: { "Idempotency-Key": key.value },
      body: { reason: reason.value },
    });
    reversing.value = null;
    message.value = "Compensación registrada. El cierre histórico se conserva.";
    await load();
    if (selected.value) await selectSession(selected.value);
    emit("changed");
  } catch (e) {
    formError.value = e instanceof Error ? e.message : "No se pudo compensar.";
  } finally {
    saving.value = false;
  }
}
onMounted(load);
</script>
