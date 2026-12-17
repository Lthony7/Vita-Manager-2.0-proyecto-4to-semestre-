<template>
  <section class="sales-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">OPERACIÓN DIARIA</p>
        <h1>Ventas y facturas</h1>
        <p class="clients-intro">
          Registra ventas y consulta saldos y pagos del comercio.
        </p>
      </div>
      <button class="clients-primary" type="button" @click="startSale">
        + Nueva venta
      </button>
    </header>
    <div class="clients-toolbar">
      <label class="client-field"
        >Sucursal<select
          v-model="filterBranch"
          @change="
            page = 1;
            loadSales();
          "
        >
          <option value="">Todas las autorizadas</option>
          <option
            v-for="(id, i) in auth.profile?.branch_ids ?? []"
            :key="id"
            :value="id"
          >
            Sucursal {{ i + 1 }}
          </option>
        </select></label
      ><label class="client-field"
        >Desde<input
          v-model="from"
          type="date"
          @change="
            page = 1;
            loadSales();
          " /></label
      ><label class="client-field"
        >Hasta<input
          v-model="to"
          type="date"
          @change="
            page = 1;
            loadSales();
          "
      /></label>
    </div>

    <p
      v-if="message"
      class="client-message"
      :class="{ 'is-error': messageIsError }"
      role="status"
    >
      {{ message }}
    </p>
    <div v-if="loading" class="clients-state" role="status">
      Cargando ventas…
    </div>
    <div v-else-if="loadError" class="clients-state clients-empty">
      <h2>No se pudieron cargar las ventas</h2>
      <p>{{ loadError }}</p>
      <button class="clients-primary" type="button" @click="loadSales">
        Reintentar
      </button>
    </div>
    <div v-else-if="!sales.length" class="clients-state clients-empty">
      <div class="empty-symbol" aria-hidden="true">＄</div>
      <h2>Aún no hay ventas</h2>
      <p>
        Al registrar una venta, las existencias de la sucursal se descuentan en
        la misma transacción.
      </p>
      <button class="clients-primary" type="button" @click="startSale">
        Registrar primera venta
      </button>
    </div>
    <div v-else class="clients-table-wrap">
      <table class="clients-table sales-table">
        <thead>
          <tr>
            <th>Factura</th>
            <th>Cliente</th>
            <th>Fecha</th>
            <th>Total</th>
            <th>Saldo</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="sale in sales" :key="sale.id">
            <td>
              <button
                class="invoice-code"
                type="button"
                @click="showSale(sale.id)"
              >
                {{ sale.code }}
              </button>
            </td>
            <td>{{ sale.client_name }}</td>
            <td>{{ formatDate(sale.created_at) }}</td>
            <td>
              {{ money(sale.net_total)
              }}<small>Original: {{ money(sale.total) }}</small>
            </td>
            <td>
              {{ money(sale.balance_due)
              }}<small v-if="Number(sale.credit_balance) > 0"
                >A favor: {{ money(sale.credit_balance) }}</small
              ><small>Vence: {{ sale.due_date || "Sin fecha" }}</small>
            </td>
            <td>
              <span class="sale-status" :class="`sale-${sale.status}`">{{
                statusLabel(sale.status)
              }}</span>
            </td>
            <td class="client-actions">
              <button type="button" @click="operationsId = sale.id">
                Historial y devoluciones
              </button>
              <button type="button" @click="showSale(sale.id)">Detalle</button
              ><button
                v-if="sale.status === 'pending'"
                type="button"
                @click="startPayment(sale)"
              >
                Registrar pago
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
          loadSales();
        "
      >
        Anterior</button
      ><span>Página {{ page }}</span
      ><button
        type="button"
        :disabled="sales.length < 50 || loading"
        @click="
          page++;
          loadSales();
        "
      >
        Siguiente
      </button>
    </nav>
    <div
      v-if="saleFormOpen"
      class="client-modal-backdrop"
      @click.self="closeSaleForm"
    >
      <form class="client-modal sale-modal" @submit.prevent="submitSale">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="closeSaleForm"
        >
          ×
        </button>
        <p class="eyebrow">NUEVA OPERACIÓN</p>
        <h2>Registrar venta</h2>
        <p class="modal-description">
          El precio sale del catálogo vigente. El servidor verifica el stock y
          registra la salida en el kardex.
        </p>
        <label class="client-field"
          >Sucursal<select v-model="saleForm.branch_id" required>
            <option v-for="(id, index) in branchIds" :key="id" :value="id">
              Sucursal {{ index + 1 }} · {{ id.slice(0, 8) }}
            </option>
          </select></label
        >
        <label class="client-field"
          >Cliente<select v-model="saleForm.client_id" required>
            <option value="" disabled>Selecciona un cliente</option>
            <option v-for="item in clients" :key="item.id" :value="item.id">
              {{ item.full_name }}
            </option>
          </select></label
        >
        <div class="sale-lines-heading">
          <span>Productos</span
          ><button type="button" class="text-button" @click="addLine">
            + Agregar producto
          </button>
        </div>
        <div
          v-for="(line, index) in saleForm.lines"
          :key="index"
          class="sale-line-editor"
        >
          <select v-model="line.product_id" required aria-label="Producto">
            <option value="" disabled>Selecciona producto</option>
            <option v-for="item in products" :key="item.id" :value="item.id">
              {{ item.name }} · stock {{ item.stock }} ·
              {{ money(item.sale_price) }}
            </option></select
          ><input
            v-model.number="line.quantity"
            type="number"
            :min="
              products.find((p) => p.id === line.product_id)?.allow_fractional
                ? 0.001
                : 1
            "
            :step="
              products.find((p) => p.id === line.product_id)?.allow_fractional
                ? 0.001
                : 1
            "
            required
            aria-label="Cantidad"
          /><button
            v-if="saleForm.lines.length > 1"
            type="button"
            class="remove-line"
            aria-label="Quitar producto"
            @click="removeLine(index)"
          >
            ×
          </button>
        </div>
        <label class="client-field"
          >Fecha de vencimiento (opcional)<input
            v-model="saleForm.due_date"
            type="date"
        /></label>
        <label class="client-field"
          >Nota opcional<input v-model.trim="saleForm.notes" maxlength="500"
        /></label>
        <div class="sale-total-preview">
          <span>Total calculado por servidor</span
          ><strong>{{ money(estimatedTotal) }}</strong>
        </div>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="closeSaleForm"
          >
            Cancelar</button
          ><button
            class="clients-primary"
            type="submit"
            :disabled="saving || !clients.length || !products.length"
          >
            {{ saving ? "Registrando…" : "Confirmar venta" }}
          </button>
        </div>
      </form>
    </div>

    <div
      v-if="paymentSale"
      class="client-modal-backdrop"
      @click.self="closePayment"
    >
      <form class="client-modal" @submit.prevent="submitPayment">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="closePayment"
        >
          ×
        </button>
        <p class="eyebrow">PAGO DE FACTURA</p>
        <h2>{{ paymentSale.code }}</h2>
        <p class="modal-description">
          Saldo pendiente: <strong>{{ money(paymentSale.balance_due) }}</strong
          >. La caja de la sucursal debe estar abierta.
        </p>
        <label class="client-field"
          >Monto<input
            v-model="paymentForm.amount"
            type="number"
            min="0.01"
            :max="paymentSale.balance_due"
            step="0.01"
            required /></label
        ><label class="client-field"
          >Método de pago<select v-model="paymentForm.method">
            <option value="cash">Efectivo</option>
            <option value="card">Tarjeta</option>
            <option value="transfer">Transferencia</option>
            <option value="other">Otro</option>
          </select></label
        >
        <p v-if="paymentError" class="form-message is-error" role="alert">
          {{ paymentError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="closePayment"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Guardando…" : "Registrar pago" }}
          </button>
        </div>
      </form>
    </div>

    <div
      v-if="detail"
      class="client-modal-backdrop"
      @click.self="detail = null"
    >
      <section class="client-modal invoice-detail">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="detail = null"
        >
          ×
        </button>
        <p class="eyebrow">COMPROBANTE INTERNO</p>
        <h2>{{ detail.code }}</h2>
        <p class="modal-description">
          {{ detail.client_name }} · {{ formatDate(detail.created_at) }}
        </p>
        <div class="invoice-lines">
          <article v-for="line in detail.lines" :key="line.id">
            <span
              >{{ line.quantity }} × {{ line.product_name
              }}<small>{{ money(line.unit_price) }} c/u</small></span
            ><strong>{{ money(line.line_total) }}</strong>
          </article>
        </div>
        <div class="invoice-totals">
          <p>
            <span>Subtotal</span><strong>{{ money(detail.subtotal) }}</strong>
          </p>
          <p>
            <span>Impuestos</span><strong>{{ money(detail.tax_total) }}</strong>
          </p>
          <p>
            <span>Total</span><strong>{{ money(detail.total) }}</strong>
          </p>
          <p>
            <span>Pagado</span><strong>{{ money(detail.amount_paid) }}</strong>
          </p>
          <p>
            <span>Saldo</span><strong>{{ money(detail.balance_due) }}</strong>
          </p>
        </div>
        <p v-if="detail.notes" class="modal-description">{{ detail.notes }}</p>
      </section>
    </div>
    <DocumentOperations
      v-if="operationsId"
      :id="operationsId"
      kind="sales"
      @close="operationsId = null"
      @changed="loadSales"
    />
  </section>
</template>

<script setup lang="ts">
import DocumentOperations from "../components/DocumentOperations.vue";
import { computed, onMounted, reactive, ref } from "vue";
import { ApiError } from "../services/apiClient";
import { listClients, type ClientRecord } from "../services/clientsService";
import {
  listProducts,
  type ProductPage,
  type ProductRecord,
} from "../services/catalogService";
import {
  createSale,
  createSalePayment,
  getSale,
  listSales,
  type SaleInput,
  type SaleRecord,
} from "../services/transactionsService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const sales = ref<SaleRecord[]>([]);
const clients = ref<ClientRecord[]>([]);
const products = ref<ProductRecord[]>([]);
const operationsId = ref<string | null>(null);
const page = ref(1),
  filterBranch = ref(""),
  from = ref(""),
  to = ref("");
function listQuery() {
  const q = new URLSearchParams({ page: String(page.value) });
  if (filterBranch.value) q.set("branch_id", filterBranch.value);
  if (from.value)
    q.set("date_from", new Date(`${from.value}T00:00:00`).toISOString());
  if (to.value)
    q.set("date_to", new Date(`${to.value}T23:59:59.999`).toISOString());
  return q;
}
const loading = ref(true);
const saving = ref(false);
const loadError = ref("");
const formError = ref("");
const paymentError = ref("");
const message = ref("");
const messageIsError = ref(false);
const saleFormOpen = ref(false);
const saleKey = ref("");
const paymentKey = ref("");
const paymentSale = ref<SaleRecord | null>(null);
const detail = ref<SaleRecord | null>(null);
const paymentForm = reactive({
  amount: "",
  method: "cash" as "cash" | "card" | "transfer" | "other",
});
const saleForm = reactive({
  branch_id: "",
  client_id: "",
  notes: "",
  due_date: "",
  lines: [{ product_id: "", quantity: 1 }],
});
const branchIds = computed(() => auth.profile?.branch_ids ?? []);
const estimatedTotal = computed(() =>
  saleForm.lines.reduce(
    (sum, line) =>
      sum +
      Number(
        products.value.find((item) => item.id === line.product_id)
          ?.sale_price ?? 0,
      ) *
        line.quantity,
    0,
  ),
);

onMounted(() => void loadSales());
function money(value: string | number): string {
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
function statusLabel(status: string): string {
  return status === "paid"
    ? "Pagada"
    : status === "void"
      ? "Anulada"
      : "Pendiente";
}
async function loadSales(): Promise<void> {
  if (!auth.accessToken) return;
  loading.value = true;
  try {
    const productResult = await listProducts(
      auth.accessToken,
      "",
      1,
      15,
      "all",
    );
    [sales.value, clients.value, products.value] = await Promise.all([
      listSales(auth.accessToken, listQuery()),
      listClients(auth.accessToken).then((result) => result.items),
      Promise.resolve(productResult.items),
    ]);
    loadError.value = "";
  } catch (error) {
    loadError.value =
      error instanceof ApiError
        ? error.message
        : "No se pudieron consultar las ventas.";
  } finally {
    loading.value = false;
  }
}
function startSale(): void {
  saleForm.branch_id = branchIds.value[0] ?? "";
  saleForm.client_id = "";
  saleForm.notes = "";
  saleForm.due_date = "";
  saleForm.lines.splice(0, saleForm.lines.length, {
    product_id: "",
    quantity: 1,
  });
  saleKey.value = crypto.randomUUID();
  formError.value = "";
  saleFormOpen.value = true;
}
function addLine(): void {
  saleForm.lines.push({ product_id: "", quantity: 1 });
}
function removeLine(index: number): void {
  saleForm.lines.splice(index, 1);
}
function closeSaleForm(): void {
  if (!saving.value) saleFormOpen.value = false;
}
async function submitSale(): Promise<void> {
  if (!auth.accessToken) return;
  saving.value = true;
  formError.value = "";
  const payload: SaleInput = {
    branch_id: saleForm.branch_id,
    client_id: saleForm.client_id,
    lines: saleForm.lines.map(({ product_id, quantity }) => ({
      product_id,
      quantity,
    })),
    notes: saleForm.notes || null,
    due_date: saleForm.due_date || null,
  };
  try {
    await createSale(auth.accessToken, payload, saleKey.value);
    saleFormOpen.value = false;
    message.value = "Venta registrada y stock descontado en el kardex.";
    messageIsError.value = false;
    await loadSales();
  } catch (error) {
    formError.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo registrar la venta.";
  } finally {
    saving.value = false;
  }
}
function startPayment(sale: SaleRecord): void {
  paymentSale.value = sale;
  paymentForm.amount = sale.balance_due;
  paymentForm.method = "cash";
  paymentKey.value = crypto.randomUUID();
  paymentError.value = "";
}
function closePayment(): void {
  if (!saving.value) paymentSale.value = null;
}
async function submitPayment(): Promise<void> {
  if (!auth.accessToken || !paymentSale.value) return;
  saving.value = true;
  paymentError.value = "";
  try {
    await createSalePayment(
      auth.accessToken,
      paymentSale.value.id,
      { amount: paymentForm.amount, method: paymentForm.method },
      paymentKey.value,
    );
    paymentSale.value = null;
    message.value = "Pago registrado en la factura y la caja.";
    messageIsError.value = false;
    await loadSales();
  } catch (error) {
    paymentError.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo registrar el pago.";
  } finally {
    saving.value = false;
  }
}
async function showSale(saleId: string): Promise<void> {
  if (!auth.accessToken) return;
  try {
    detail.value = await getSale(auth.accessToken, saleId);
  } catch (error) {
    message.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo consultar la factura.";
    messageIsError.value = true;
  }
}
</script>
