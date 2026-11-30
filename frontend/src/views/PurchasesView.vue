<template>
  <section class="clients-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">ABASTECIMIENTO Y SALDOS</p>
        <h1>Compras y proveedores</h1>
        <p class="clients-intro">
          Registra ingresos de mercadería y controla pagos pendientes a
          proveedores.
        </p>
      </div>
      <button class="clients-primary" type="button" @click="openForm">
        + Nueva compra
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
      Cargando compras…
    </div>
    <div v-else-if="loadError" class="clients-state clients-empty">
      <h2>No se pudieron cargar las compras</h2>
      <p>{{ loadError }}</p>
      <button class="clients-primary" type="button" @click="load">
        Reintentar
      </button>
    </div>
    <div v-else-if="!purchases.length" class="clients-state clients-empty">
      <div class="empty-symbol" aria-hidden="true">▤</div>
      <h2>Aún no hay compras</h2>
      <p>Las compras confirmadas aumentan el inventario mediante el kardex.</p>
      <button class="clients-primary" type="button" @click="openForm">
        Registrar primera compra
      </button>
    </div>
    <div v-else class="clients-table-wrap">
      <table class="clients-table">
        <thead>
          <tr>
            <th>Documento</th>
            <th>Proveedor</th>
            <th>Fecha</th>
            <th>Total</th>
            <th>Saldo</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="purchase in purchases" :key="purchase.id">
            <td>{{ purchase.code }}</td>
            <td>{{ purchase.supplier_name }}</td>
            <td>{{ formatDate(purchase.created_at) }}</td>
            <td>{{ money(purchase.total) }}</td>
            <td>{{ money(purchase.balance_due) }}</td>
            <td>
              <span class="sale-status" :class="`sale-${purchase.status}`">{{
                purchase.status === "paid"
                  ? "Pagada"
                  : purchase.status === "pending"
                    ? "Pendiente"
                    : "Anulada"
              }}</span>
            </td>
            <td class="client-actions">
              <button
                v-if="purchase.status === 'pending'"
                type="button"
                @click="startPayment(purchase)"
              >
                Registrar pago
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div
      v-if="formOpen"
      class="client-modal-backdrop"
      @click.self="formOpen = false"
    >
      <form class="client-modal sale-modal" @submit.prevent="submitPurchase">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="formOpen = false"
        >
          ×
        </button>
        <p class="eyebrow">ENTRADA DE INVENTARIO</p>
        <h2>Registrar compra</h2>
        <p class="modal-description">
          El costo y las cantidades se guardan con el documento; el stock y el
          kardex se actualizan juntos.
        </p>
        <label class="client-field"
          >Sucursal<select v-model="form.branch_id" required>
            <option value="" disabled>Selecciona sucursal</option>
            <option v-for="(id, i) in branches" :key="id" :value="id">
              Sucursal {{ i + 1 }} · {{ id.slice(0, 8) }}
            </option>
          </select></label
        >
        <label class="client-field"
          >Proveedor<select v-model="form.supplier_id" required>
            <option value="" disabled>Selecciona proveedor</option>
            <option
              v-for="supplier in suppliers"
              :key="supplier.id"
              :value="supplier.id"
            >
              {{ supplier.name }}
            </option>
          </select></label
        >
        <div class="sale-lines-heading">
          <span>Productos</span
          ><button class="text-button" type="button" @click="addLine">
            + Agregar producto
          </button>
        </div>
        <div v-for="(line, i) in form.lines" :key="i" class="sale-line-editor">
          <select v-model="line.product_id" required aria-label="Producto">
            <option value="" disabled>Selecciona producto</option>
            <option
              v-for="product in products"
              :key="product.id"
              :value="product.id"
            >
              {{ product.name }} · stock {{ product.stock }}
            </option>
          </select>
          <input
            v-model.number="line.quantity"
            type="number"
            min="1"
            step="1"
            required
            aria-label="Cantidad"
          />
          <input
            v-model="line.unit_cost"
            type="number"
            min="0"
            step="0.01"
            required
            aria-label="Costo unitario"
            placeholder="Costo"
          />
          <button
            v-if="form.lines.length > 1"
            class="remove-line"
            type="button"
            aria-label="Quitar línea"
            @click="form.lines.splice(i, 1)"
          >
            ×
          </button>
        </div>
        <label class="client-field"
          >Nota opcional<input v-model.trim="form.notes" maxlength="500"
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
            {{ saving ? "Guardando…" : "Confirmar compra" }}
          </button>
        </div>
      </form>
    </div>

    <div
      v-if="paymentTarget"
      class="client-modal-backdrop"
      @click.self="paymentTarget = null"
    >
      <form class="client-modal" @submit.prevent="submitPayment">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="paymentTarget = null"
        >
          ×
        </button>
        <p class="eyebrow">CUENTAS POR PAGAR</p>
        <h2>Registrar pago</h2>
        <p class="modal-description">
          {{ paymentTarget.code }} · saldo
          {{ money(paymentTarget.balance_due) }}
        </p>
        <label class="client-field"
          >Monto<input
            v-model="paymentAmount"
            type="number"
            min="0.01"
            step="0.01"
            :max="paymentTarget.balance_due"
            required
        /></label>
        <label class="client-field"
          >Método<select v-model="paymentMethod">
            <option value="cash">Efectivo</option>
            <option value="transfer">Transferencia</option>
            <option value="card">Tarjeta</option>
            <option value="other">Otro</option>
          </select></label
        >
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="paymentTarget = null"
          >
            Cancelar</button
          ><button class="clients-primary" type="submit" :disabled="saving">
            {{ saving ? "Guardando…" : "Guardar pago" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  listProducts,
  listSuppliers,
  type ProductRecord,
  type SupplierRecord,
} from "../services/catalogService";
import {
  createPurchase,
  createPurchasePayment,
  listPurchases,
  type PurchaseRecord,
} from "../services/transactionsService";
import { useAuthStore } from "../stores/authStore";

const auth = useAuthStore();
const purchases = ref<PurchaseRecord[]>([]);
const products = ref<ProductRecord[]>([]);
const suppliers = ref<SupplierRecord[]>([]);
const branches = auth.profile?.branch_ids ?? [];
const loading = ref(true);
const saving = ref(false);
const loadError = ref("");
const message = ref("");
const isError = ref(false);
const formError = ref("");
const formOpen = ref(false);
const paymentTarget = ref<PurchaseRecord | null>(null);
const paymentAmount = ref("");
const paymentMethod = ref<"cash" | "card" | "transfer" | "other">("cash");
const form = reactive({
  branch_id: branches[0] ?? "",
  supplier_id: "",
  notes: "",
  lines: [{ product_id: "", quantity: 1, unit_cost: "0.00" }],
});
const money = (value: string) =>
  new Intl.NumberFormat("es-EC", { style: "currency", currency: "USD" }).format(
    Number(value),
  );
const formatDate = (value: string) =>
  new Intl.DateTimeFormat("es-EC", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));

async function load(): Promise<void> {
  if (!auth.accessToken) return;
  loading.value = true;
  loadError.value = "";
  try {
    [purchases.value, products.value, suppliers.value] = await Promise.all([
      listPurchases(auth.accessToken),
      listProducts(auth.accessToken),
      listSuppliers(auth.accessToken),
    ]);
  } catch (error) {
    loadError.value =
      error instanceof Error ? error.message : "Error inesperado.";
  } finally {
    loading.value = false;
  }
}
function openForm(): void {
  formError.value = "";
  form.branch_id = branches[0] ?? "";
  form.supplier_id = "";
  form.notes = "";
  form.lines = [{ product_id: "", quantity: 1, unit_cost: "0.00" }];
  formOpen.value = true;
}
function addLine(): void {
  form.lines.push({ product_id: "", quantity: 1, unit_cost: "0.00" });
}
async function submitPurchase(): Promise<void> {
  if (!auth.accessToken) return;
  saving.value = true;
  formError.value = "";
  try {
    await createPurchase(
      auth.accessToken,
      {
        branch_id: form.branch_id,
        supplier_id: form.supplier_id,
        notes: form.notes || null,
        lines: form.lines.map(({ product_id, quantity, unit_cost }) => ({
          product_id,
          quantity,
          unit_cost,
        })),
      },
      crypto.randomUUID(),
    );
    formOpen.value = false;
    isError.value = false;
    message.value =
      "Compra registrada; el inventario y el kardex fueron actualizados.";
    await load();
  } catch (error) {
    formError.value =
      error instanceof Error ? error.message : "No se pudo guardar la compra.";
  } finally {
    saving.value = false;
  }
}
function startPayment(purchase: PurchaseRecord): void {
  paymentTarget.value = purchase;
  paymentAmount.value = purchase.balance_due;
  paymentMethod.value = "cash";
  formError.value = "";
}
async function submitPayment(): Promise<void> {
  if (!auth.accessToken || !paymentTarget.value) return;
  saving.value = true;
  formError.value = "";
  try {
    await createPurchasePayment(
      auth.accessToken,
      paymentTarget.value.id,
      { amount: paymentAmount.value, method: paymentMethod.value },
      crypto.randomUUID(),
    );
    paymentTarget.value = null;
    isError.value = false;
    message.value = "Pago registrado y egreso reflejado en caja.";
    await load();
  } catch (error) {
    formError.value =
      error instanceof Error ? error.message : "No se pudo registrar el pago.";
  } finally {
    saving.value = false;
  }
}
onMounted(() => void load());
</script>
