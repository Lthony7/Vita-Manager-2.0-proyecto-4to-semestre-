<template>
  <div class="client-modal-backdrop" @click.self="$emit('close')">
    <section
      class="client-modal sale-modal"
      role="dialog"
      aria-modal="true"
      aria-label="Historial comercial"
      @keydown.esc="$emit('close')"
    >
      <button
        class="modal-close"
        aria-label="Cerrar historial"
        @click="$emit('close')"
      >
        ×
      </button>
      <h2>Historial de {{ name }}</h2>
      <label class="client-field"
        >Vista<select
          v-model="mode"
          @change="
            page = 1;
            load();
          "
        >
          <option value="audit">Cambios del registro</option>
          <option v-if="canReadDocuments" value="history">
            Documentos comerciales
          </option>
        </select></label
      >
      <p v-if="loading" role="status">Cargando…</p>
      <p v-else-if="error" class="form-message is-error" role="alert">
        {{ error }}
      </p>
      <template v-else>
        <p v-if="!items.length">
          No hay registros disponibles en tu ámbito de acceso.
        </p>
        <article v-for="item in items" :key="item.id" class="catalog-list-item">
          <div>
            <strong>{{
              item.code || labels[item.action || ""] || item.action
            }}</strong
            ><small>{{
              new Date(item.created_at).toLocaleString("es-EC")
            }}</small>
            <template v-if="item.code"
              ><p>
                Original: {{ item.total }} · Neto: {{ item.net_total }} ·
                Pagado: {{ item.amount_paid }} · Saldo: {{ item.balance_due }}
              </p>
              <p>
                Reembolsado: {{ item.refunded_amount }} · Saldo a favor:
                {{ item.credit_balance }}
              </p>
              <p>
                Estado: {{ states[item.status || ""] || item.status }}
              </p></template
            >
            <button
              v-if="item.code"
              type="button"
              @click="openDocument(item.id)"
            >
              Ver detalle del documento
            </button>
            <p v-else>{{ auditDetails(item) }}</p>
          </div>
        </article>
        <section v-if="document" aria-label="Detalle del documento">
          <h3>{{ document.code }}</h3>
          <p>
            Original: {{ document.total }} · Neto: {{ document.net_total }} ·
            Saldo: {{ document.balance_due }} · Saldo a favor:
            {{ document.credit_balance }}
          </p>
          <table class="clients-table">
            <thead>
              <tr>
                <th>Producto</th>
                <th>Cantidad</th>
                <th>Total</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in document.lines" :key="line.id">
                <td>{{ line.product_name }}</td>
                <td>{{ line.quantity }}</td>
                <td>{{ line.line_total }}</td>
              </tr>
            </tbody>
          </table>
        </section>
        <nav class="client-pagination">
          <button
            :disabled="page === 1"
            @click="
              page--;
              load();
            "
          >
            Anterior</button
          ><span>Página {{ page }} · {{ total }} registros</span
          ><button
            :disabled="page * 20 >= total"
            @click="
              page++;
              load();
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
import { computed, onMounted, ref } from "vue";
import { apiRequest } from "../services/apiClient";
import { useAuthStore } from "../stores/authStore";
const props = defineProps<{
  kind: "clients" | "suppliers" | "products" | "categories";
  id: string;
  name: string;
}>();
defineEmits<{ close: [] }>();
const auth = useAuthStore();
interface Document {
  code: string;
  total: string;
  net_total: string;
  credit_balance: string;
  balance_due: string;
  lines: {
    id: string;
    product_name: string;
    quantity: number;
    line_total: string;
  }[];
}
const document = ref<Document | null>(null);
async function openDocument(id: string) {
  if (!auth.accessToken) return;
  error.value = "";
  try {
    document.value = await apiRequest<Document>(
      `/${props.kind === "clients" ? "sales" : "purchases"}/${id}`,
      { accessToken: auth.accessToken },
    );
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo cargar el documento.";
  }
}
const canReadDocuments = computed(
  () =>
    ["clients", "suppliers"].includes(props.kind) &&
    auth.hasPermission(
      props.kind === "clients" ? "sales:manage" : "purchases:manage",
    ),
);
interface Entry {
  id: string;
  created_at: string;
  code?: string;
  action?: string;
  total?: string;
  amount_paid?: string;
  net_total?: string;
  refunded_amount?: string;
  credit_balance?: string;
  balance_due?: string;
  status?: string;
  details?: {
    fields?: string[];
    before?: boolean | string | null;
    after?: boolean | string | null;
    changes?: Record<string, { before: string; after: string }>;
  };
}
const items = ref<Entry[]>([]),
  total = ref(0),
  page = ref(1),
  mode = ref("audit"),
  loading = ref(false),
  error = ref("");
const labels: Record<string, string> = {
  created: "Registro creado",
  updated: "Datos actualizados",
  state_changed: "Estado actualizado",
  minimum_stock_changed: "Stock mínimo actualizado",
};
const states: Record<string, string> = {
  pending: "Pendiente",
  paid: "Pagado",
  void: "Anulado",
};
const fields: Record<string, string> = {
  full_name: "nombre",
  name: "nombre",
  document_number: "identificación",
  document_type: "tipo de identificación",
  tax_id: "identificación",
  phone: "teléfono",
  email: "correo",
  address: "dirección",
  sale_price: "precio de venta",
  cost_price: "costo de referencia",
  unit: "unidad",
  minimum_stock: "stock mínimo",
  category_id: "categoría",
  supplier_id: "proveedor",
  sku: "código",
  allow_fractional: "cantidades fraccionarias",
};
function auditDetails(item: Entry) {
  if (item.action === "minimum_stock_changed")
    return `Mínimo: ${item.details?.before ?? "Heredado del catálogo"} → ${item.details?.after ?? "Heredado del catálogo"}`;
  if (item.details?.changes)
    return Object.entries(item.details.changes)
      .map(
        ([field, change]) =>
          `${fields[field] || field}: ${change.before} → ${change.after}`,
      )
      .join("; ");
  return item.details?.fields
    ? `Campos modificados: ${item.details.fields.map((f) => fields[f] || f).join(", ")}`
    : item.details?.after !== undefined
      ? `Estado: ${item.details.after ? "Activo" : "Inactivo"}`
      : "Cambio registrado por el sistema.";
}
async function load() {
  if (!auth.accessToken) return;
  document.value = null;
  loading.value = true;
  error.value = "";
  try {
    const result = await apiRequest<{ items: Entry[]; total: number }>(
      `/${props.kind}/${props.id}/${mode.value}?page=${page.value}`,
      { accessToken: auth.accessToken },
    );
    items.value = result.items;
    total.value = result.total;
  } catch (e) {
    error.value =
      e instanceof Error ? e.message : "No se pudo cargar el historial.";
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>
