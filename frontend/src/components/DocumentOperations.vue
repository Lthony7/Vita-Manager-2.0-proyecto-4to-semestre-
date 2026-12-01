<template>
  <div class="client-modal-backdrop" @click.self="!saving && $emit('close')">
    <section
      class="client-modal sale-modal"
      role="dialog"
      aria-modal="true"
      aria-label="Gestión del documento"
    >
      <button
        class="modal-close"
        type="button"
        :disabled="saving"
        @click="$emit('close')"
        aria-label="Cerrar"
      >
        ×
      </button>
      <p v-if="loading" role="status">Consultando documento…</p>
      <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
      <p v-if="message" role="status">{{ message }}</p>
      <template v-if="document"
        ><h2>{{ document.code }}</h2>
        <p>
          Original: {{ document.total }} · Devoluciones:
          {{ document.returned_amount }} · Neto: {{ document.net_total }}
        </p>
        <p>
          Pagado: {{ document.amount_paid }} · Reembolsado:
          {{ document.refunded_amount }} · Saldo pendiente:
          {{ document.balance_due }}
        </p>
        <p>
          <strong
            >{{
              kind === "sales" ? "A favor del cliente" : "A favor del comercio"
            }}: {{ document.credit_balance }}</strong
          >
          · Vencimiento: {{ document.due_date ?? "Sin fecha pactada" }}
        </p>
        <form v-if="document.status !== 'void'" @submit.prevent="submitReturn">
          <h3>Devolución o anulación</h3>
          <label class="client-field"
            >Operación<select v-model="cancel" @change="resetReturnKey">
              <option :value="false">Devolución parcial</option>
              <option :value="true">Anular todo el saldo del documento</option>
            </select></label
          >
          <p>
            {{
              kind === "sales"
                ? "Las unidades devueltas regresan al inventario al costo registrado en la venta."
                : "Las unidades devueltas salen del inventario; deben estar disponibles en la sucursal."
            }}
            Los importes ya pagados quedan como saldo a favor hasta registrar el
            reembolso.
          </p>
          <div class="clients-table-wrap">
            <table class="clients-table">
              <thead>
                <tr>
                  <th>Producto</th>
                  <th>Original</th>
                  <th>Ya devuelto</th>
                  <th v-if="!cancel">Devolver</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="line in document.lines" :key="line.id">
                  <td>{{ line.product_name }}</td>
                  <td>{{ line.quantity }}</td>
                  <td>{{ line.returned_quantity }}</td>
                  <td v-if="!cancel">
                    <input
                      v-model="quantities[line.id]"
                      type="number"
                      min="0"
                      :max="line.quantity - line.returned_quantity"
                      step="0.001"
                      :disabled="line.quantity === line.returned_quantity"
                      :aria-label="`Cantidad a devolver de ${line.product_name}`"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <label class="client-field"
            >Motivo<textarea
              v-model.trim="reason"
              required
              minlength="5"
              maxlength="240"
            ></textarea></label
          ><button class="clients-primary" :disabled="saving">
            {{
              saving
                ? "Guardando…"
                : cancel
                  ? "Confirmar anulación compensatoria"
                  : "Registrar devolución"
            }}
          </button>
        </form>
        <form
          v-if="Number(document.credit_balance) > 0"
          @submit.prevent="refund"
        >
          <h3>
            {{
              kind === "sales"
                ? "Entregar reembolso al cliente"
                : "Registrar reembolso recibido del proveedor"
            }}
          </h3>
          <p>
            Registra únicamente el dinero efectivamente entregado o recibido.
            Necesita caja abierta en la sucursal del documento.
          </p>
          <label class="client-field"
            >Monto<input
              v-model="amount"
              type="number"
              min="0.01"
              :max="document.credit_balance"
              step="0.01"
              required /></label
          ><label class="client-field"
            >Método<select v-model="method">
              <option value="cash">Efectivo</option>
              <option value="transfer">Transferencia</option>
              <option value="card">Tarjeta</option>
              <option value="other">Otro</option>
            </select></label
          ><button class="clients-primary" :disabled="saving">
            Registrar reembolso
          </button>
        </form>
        <h3>Historial</h3>
        <article
          v-for="item in returns"
          :key="item.id"
          class="catalog-list-item"
        >
          <div>
            <strong
              >{{ item.is_cancellation ? "Anulación" : "Devolución" }} ·
              {{ item.amount }}</strong
            ><small>{{ item.reason }} · {{ date(item.created_at) }}</small>
          </div>
        </article>
        <article
          v-for="item in payments"
          :key="item.id"
          class="catalog-list-item"
        >
          <span
            >Pago · {{ item.amount }} ·
            {{ methods[item.method] ?? item.method }} ·
            {{ date(item.created_at) }}</span
          >
        </article>
        <article
          v-for="item in refunds"
          :key="item.id"
          class="catalog-list-item"
        >
          <span
            >Reembolso · {{ item.amount }} ·
            {{ methods[item.method] ?? item.method }} ·
            {{ date(item.created_at) }}</span
          >
        </article>
        <p v-if="!returns.length && !payments.length && !refunds.length">
          No hay movimientos financieros o devoluciones en esta página.
        </p>
        <nav class="client-pagination">
          <button
            type="button"
            :disabled="page === 1 || loading"
            @click="
              page--;
              loadHistory();
            "
          >
            Anterior</button
          ><span>Página {{ page }}</span
          ><button
            type="button"
            :disabled="
              (returns.length < 20 &&
                payments.length < 20 &&
                refunds.length < 20) ||
              loading
            "
            @click="
              page++;
              loadHistory();
            "
          >
            Siguiente
          </button>
        </nav>
      </template>
    </section>
  </div>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { apiRequest } from "../services/apiClient";
import { useAuthStore } from "../stores/authStore";
const props = defineProps<{ kind: "sales" | "purchases"; id: string }>(),
  emit = defineEmits<{ close: []; changed: [] }>(),
  auth = useAuthStore();
interface Document {
  id: string;
  code: string;
  total: string;
  net_total: string;
  returned_amount: string;
  refunded_amount: string;
  amount_paid: string;
  balance_due: string;
  credit_balance: string;
  due_date: string | null;
  status: string;
  lines: {
    id: string;
    product_name: string;
    quantity: number;
    returned_quantity: number;
  }[];
}
interface Return {
  id: string;
  amount: string;
  reason: string;
  is_cancellation: boolean;
  created_at: string;
}
interface Payment {
  id: string;
  amount: string;
  method: string;
  created_at: string;
}
const document = ref<Document | null>(null),
  returns = ref<Return[]>([]),
  payments = ref<Payment[]>([]),
  refunds = ref<Payment[]>([]),
  quantities = ref<Record<string, string>>({});
const loading = ref(false),
  saving = ref(false),
  error = ref(""),
  message = ref(""),
  reason = ref(""),
  cancel = ref(false),
  amount = ref(""),
  method = ref("cash"),
  page = ref(1);
const returnKey = ref(crypto.randomUUID()),
  refundKey = ref(crypto.randomUUID());
const date = (value: string) => new Date(value).toLocaleString("es-EC");
const methods: Record<string, string> = {
  cash: "Efectivo",
  card: "Tarjeta",
  transfer: "Transferencia",
  other: "Otro",
};
function resetReturnKey() {
  returnKey.value = crypto.randomUUID();
}
const path = () => `/${props.kind}/${props.id}`;
async function loadHistory() {
  loading.value = true;
  try {
    const [history, settlements] = await Promise.all([
      apiRequest<Return[]>(`${path()}/returns?page=${page.value}`, {
        accessToken: auth.accessToken!,
      }),
      apiRequest<{ payments: Payment[]; refunds: Payment[] }>(
        `${path()}/settlements?page=${page.value}`,
        { accessToken: auth.accessToken! },
      ),
    ]);
    returns.value = history;
    payments.value = settlements.payments;
    refunds.value = settlements.refunds;
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo consultar el historial.";
  } finally {
    loading.value = false;
  }
}
async function load() {
  loading.value = true;
  try {
    document.value = await apiRequest<Document>(path(), {
      accessToken: auth.accessToken!,
    });
    for (const line of document.value.lines) quantities.value[line.id] = "0";
    amount.value = document.value.credit_balance;
    await loadHistory();
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo consultar el documento.";
  } finally {
    loading.value = false;
  }
}
async function submitReturn() {
  if (saving.value) return;
  saving.value = true;
  error.value = "";
  message.value = "";
  try {
    const lines = cancel.value
      ? []
      : Object.entries(quantities.value)
          .filter(([, qty]) => Number(qty) > 0)
          .map(([line_id, quantity]) => ({ line_id, quantity }));
    await apiRequest(`${path()}/returns`, {
      method: "POST",
      accessToken: auth.accessToken!,
      headers: { "Idempotency-Key": returnKey.value },
      body: { reason: reason.value, is_cancellation: cancel.value, lines },
    });
    returnKey.value = crypto.randomUUID();
    reason.value = "";
    page.value = 1;
    message.value =
      "Documento compensado. Se conservan su historial y los saldos a favor pendientes de reembolso.";
    await load();
    emit("changed");
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo registrar la devolución.";
  } finally {
    saving.value = false;
  }
}
async function refund() {
  if (saving.value) return;
  saving.value = true;
  error.value = "";
  message.value = "";
  try {
    await apiRequest(`${path()}/refunds`, {
      method: "POST",
      accessToken: auth.accessToken!,
      headers: { "Idempotency-Key": refundKey.value },
      body: { amount: amount.value, method: method.value },
    });
    refundKey.value = crypto.randomUUID();
    message.value = "Reembolso registrado en caja.";
    page.value = 1;
    await load();
    emit("changed");
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo registrar el reembolso.";
  } finally {
    saving.value = false;
  }
}
onMounted(load);
</script>
