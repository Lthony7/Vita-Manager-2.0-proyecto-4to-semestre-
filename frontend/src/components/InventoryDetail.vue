<template>
  <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
  <p v-if="message" role="status">{{ message }}</p>
  <p v-if="loading" role="status">Consultando inventario…</p>
  <template v-else>
    <h3>Existencias y valoración por sucursal</h3>
    <p>
      Los costos sin respaldo histórico aparecen como desconocidos. El costo de
      referencia del catálogo no reemplaza la valoración.
    </p>
    <article
      v-for="row in stocks"
      :key="row.branch_id"
      class="catalog-list-item"
    >
      <div>
        <strong
          >{{ row.branch_name }}: {{ row.quantity }} {{ product.unit }}</strong
        >
        <p>
          {{
            row.low_stock ? "Stock mínimo alcanzado" : "Existencias disponibles"
          }}
        </p>
        <small
          >Costo promedio: {{ row.average_cost ?? "Desconocido" }} · Valor:
          {{ row.inventory_value ?? "Desconocido" }}</small
        >
        <label class="client-field"
          >Mínimo de esta sucursal (vacío: usar {{ product.minimum_stock }})
          <input
            v-model="minimums[row.branch_id]"
            type="number"
            min="0"
            :step="product.allow_fractional ? '0.001' : '1'"
          />
        </label>
        <button
          type="button"
          :disabled="saving"
          @click="saveMinimum(row.branch_id)"
        >
          Guardar mínimo
        </button>
      </div>
    </article>
    <h3>Kardex</h3>
    <div class="client-form-row">
      <label class="client-field"
        >Sucursal<select v-model="branch" @change="refreshHistory">
          <option value="">Todas las autorizadas</option>
          <option
            v-for="row in stocks"
            :key="row.branch_id"
            :value="row.branch_id"
          >
            {{ row.branch_name }}
          </option>
        </select></label
      >
      <label class="client-field"
        >Desde<input v-model="from" type="date" @change="refreshHistory"
      /></label>
      <label class="client-field"
        >Hasta<input v-model="to" type="date" @change="refreshHistory"
      /></label>
    </div>
    <p v-if="historyLoading" role="status">Cargando movimientos…</p>
    <p v-else-if="!movements.length">
      No hay movimientos en el intervalo seleccionado.
    </p>
    <article
      v-for="movement in movements"
      :key="movement.id"
      class="catalog-list-item"
    >
      <div>
        <strong
          >{{ movement.quantity_delta > 0 ? "+" : ""
          }}{{ movement.quantity_delta }} · {{ movement.reason }}</strong
        >
        <small
          >{{
            stocks.find((row) => row.branch_id === movement.branch_id)
              ?.branch_name
          }}
          · {{ new Date(movement.created_at).toLocaleString("es-EC") }}</small
        >
        <small
          >Costo unitario: {{ movement.unit_cost ?? "Desconocido" }} ·
          {{
            sources[movement.source_type ?? "manual"] ?? movement.source_type
          }}</small
        >
      </div>
    </article>
    <nav class="client-pagination">
      <button
        type="button"
        :disabled="page === 1 || historyLoading"
        @click="
          page--;
          loadHistory();
        "
      >
        Anterior</button
      ><span>Página {{ page }}</span
      ><button
        type="button"
        :disabled="movements.length < 50 || historyLoading"
        @click="
          page++;
          loadHistory();
        "
      >
        Siguiente
      </button>
    </nav>
  </template>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { apiRequest } from "../services/apiClient";
import type { ProductRecord, MovementRecord } from "../services/catalogService";
import { useAuthStore } from "../stores/authStore";
const props = defineProps<{
  product: ProductRecord;
  initialBranchId?: string;
}>();
const auth = useAuthStore();
interface Stock {
  branch_id: string;
  branch_name: string;
  quantity: number;
  minimum_stock: number;
  minimum_override: number | null;
  average_cost: string | null;
  inventory_value: string | null;
  low_stock: boolean;
}
const stocks = ref<Stock[]>([]),
  movements = ref<MovementRecord[]>([]),
  minimums = ref<Record<string, string>>({});
const loading = ref(true),
  saving = ref(false),
  historyLoading = ref(false),
  error = ref(""),
  message = ref("");
const branch = ref(props.initialBranchId ?? ""),
  from = ref(""),
  to = ref(""),
  page = ref(1);
const sources: Record<string, string> = {
  manual: "Movimiento manual",
  purchase: "Compra",
  sale: "Venta",
  sale_return: "Devolución de venta",
  purchase_return: "Devolución a proveedor",
};
async function loadStock() {
  stocks.value = await apiRequest<Stock[]>(
    `/products/${props.product.id}/stock`,
    { accessToken: auth.accessToken! },
  );
  for (const row of stocks.value)
    minimums.value[row.branch_id] =
      row.minimum_override === null ? "" : String(row.minimum_override);
}
let sequence = 0;
async function loadHistory() {
  const request = ++sequence;
  historyLoading.value = true;
  error.value = "";
  try {
    const query = new URLSearchParams({ page: String(page.value) });
    if (branch.value) query.set("branch_id", branch.value);
    if (from.value)
      query.set("date_from", new Date(`${from.value}T00:00:00`).toISOString());
    if (to.value)
      query.set("date_to", new Date(`${to.value}T23:59:59.999`).toISOString());
    const result = await apiRequest<MovementRecord[]>(
      `/products/${props.product.id}/movements?${query}`,
      { accessToken: auth.accessToken! },
    );
    if (request === sequence) movements.value = result;
  } catch (e) {
    if (request === sequence) {
      movements.value = [];
      error.value =
        e instanceof Error ? e.message : "No se pudo consultar el kardex.";
    }
  } finally {
    if (request === sequence) historyLoading.value = false;
  }
}
function refreshHistory() {
  page.value = 1;
  void loadHistory();
}
async function saveMinimum(id: string) {
  saving.value = true;
  error.value = "";
  message.value = "";
  try {
    const value = minimums.value[id]?.trim() ?? "";
    await apiRequest(`/products/${props.product.id}/stock/${id}`, {
      method: "PATCH",
      accessToken: auth.accessToken!,
      body: { minimum_stock: value === "" ? null : value },
    });
    await loadStock();
    message.value = "Mínimo de sucursal actualizado.";
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo guardar el mínimo.";
  } finally {
    saving.value = false;
  }
}
onMounted(async () => {
  try {
    await loadStock();
    await loadHistory();
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo consultar el inventario.";
  } finally {
    loading.value = false;
  }
});
</script>
