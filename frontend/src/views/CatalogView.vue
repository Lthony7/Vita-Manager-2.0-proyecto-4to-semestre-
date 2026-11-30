<template>
  <section class="catalog-page">
    <header class="clients-heading">
      <div>
        <p class="eyebrow">PRODUCTOS Y ABASTECIMIENTO</p>
        <h1>Catálogo e inventario</h1>
        <p class="clients-intro">
          Administra productos, categorías, proveedores y existencias del
          comercio.
        </p>
      </div>
      <button class="clients-primary" type="button" @click="startCreate">
        + {{ createLabel }}
      </button>
    </header>

    <nav class="catalog-tabs" aria-label="Secciones del catálogo">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        type="button"
        :class="{ 'is-selected': activeTab === tab.id }"
        @click="selectTab(tab.id)"
      >
        {{ tab.label }}
      </button>
    </nav>

    <p
      v-if="message"
      class="client-message"
      :class="{ 'is-error': messageIsError }"
      role="status"
    >
      {{ message }}
    </p>
    <div v-if="loading" class="clients-state" role="status">
      Cargando catálogo…
    </div>
    <div v-else-if="loadFailed" class="clients-state clients-empty">
      <h2>No se pudo cargar el catálogo</h2>
      <p>{{ message }}</p>
      <button class="clients-primary" type="button" @click="loadCatalog">
        Reintentar
      </button>
    </div>

    <template v-else-if="activeTab === 'products'">
      <div class="clients-toolbar">
        <label class="client-search"
          ><span aria-hidden="true">⌕</span
          ><input
            v-model.trim="search"
            type="search"
            placeholder="Buscar producto o código"
        /></label>
        <span class="client-count"
          >{{ filteredProducts.length }} productos</span
        >
      </div>
      <div v-if="!filteredProducts.length" class="clients-state clients-empty">
        <div class="empty-symbol" aria-hidden="true">▦</div>
        <h2>
          {{ search ? "No hay coincidencias" : "Todavía no hay productos" }}
        </h2>
        <p>
          {{
            search
              ? "Prueba con otro nombre o código."
              : "Crea productos y registra sus entradas para llevar el kardex."
          }}
        </p>
        <button
          v-if="!search"
          class="clients-primary"
          type="button"
          @click="startCreate"
        >
          Agregar producto
        </button>
      </div>
      <div v-else class="clients-table-wrap">
        <table class="clients-table">
          <thead>
            <tr>
              <th>Producto</th>
              <th>Categoría</th>
              <th>Proveedor</th>
              <th>Existencias</th>
              <th>Precio</th>
              <th>Estado</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in filteredProducts" :key="item.id">
              <td>
                <strong>{{ item.name }}</strong
                ><small>{{ item.sku || "Sin código" }} · {{ item.unit }}</small>
              </td>
              <td>{{ item.category_name || "—" }}</td>
              <td>{{ item.supplier_name || "—" }}</td>
              <td>
                <strong>{{ item.stock }}</strong
                ><small>Mínimo {{ item.minimum_stock }}</small>
              </td>
              <td>{{ money(item.sale_price) }}</td>
              <td>
                <span
                  class="stock-status"
                  :class="{
                    'stock-low':
                      item.minimum_stock > 0 &&
                      item.stock <= item.minimum_stock,
                  }"
                  >{{
                    item.minimum_stock > 0 && item.stock <= item.minimum_stock
                      ? "Stock bajo"
                      : "Disponible"
                  }}</span
                >
              </td>
              <td class="client-actions">
                <button type="button" @click="editProduct(item)">Editar</button
                ><button type="button" @click="startMovement(item, 'entry')">
                  Entrada</button
                ><button type="button" @click="startMovement(item, 'exit')">
                  Salida</button
                ><button type="button" @click="startHistory(item)">
                  Kardex</button
                ><button
                  type="button"
                  class="danger-action"
                  @click="removeProduct(item)"
                >
                  Dar de baja
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template v-else-if="activeTab === 'categories'">
      <div v-if="!categories.length" class="clients-state clients-empty">
        <div class="empty-symbol" aria-hidden="true">◇</div>
        <h2>No hay categorías</h2>
        <p>Organiza el catálogo creando una categoría.</p>
        <button class="clients-primary" type="button" @click="startCreate">
          Nueva categoría
        </button>
      </div>
      <div v-else class="catalog-list">
        <article
          v-for="category in categories"
          :key="category.id"
          class="catalog-list-item"
        >
          <div>
            <strong>{{ category.name }}</strong
            ><small>Categoría de productos</small>
          </div>
          <div class="client-actions">
            <button type="button" @click="editCategory(category)">
              Renombrar</button
            ><button
              type="button"
              class="danger-action"
              @click="removeCategory(category)"
            >
              Desactivar
            </button>
          </div>
        </article>
      </div>
    </template>

    <template v-else>
      <div v-if="!suppliers.length" class="clients-state clients-empty">
        <div class="empty-symbol" aria-hidden="true">▤</div>
        <h2>No hay proveedores</h2>
        <p>Registra los contactos que abastecen tu comercio.</p>
        <button class="clients-primary" type="button" @click="startCreate">
          Nuevo proveedor
        </button>
      </div>
      <div v-else class="catalog-list">
        <article
          v-for="supplier in suppliers"
          :key="supplier.id"
          class="catalog-list-item"
        >
          <div>
            <strong>{{ supplier.name }}</strong
            ><small
              >{{ supplier.tax_id || "Sin identificación" }} ·
              {{ supplier.email || supplier.phone || "Sin contacto" }}</small
            >
          </div>
          <div class="client-actions">
            <button type="button" @click="editSupplier(supplier)">Editar</button
            ><button
              type="button"
              class="danger-action"
              @click="removeSupplier(supplier)"
            >
              Dar de baja
            </button>
          </div>
        </article>
      </div>
    </template>

    <div v-if="formKind" class="client-modal-backdrop" @click.self="closeForm">
      <form class="client-modal" @submit.prevent="submitForm">
        <button
          class="modal-close"
          type="button"
          aria-label="Cerrar"
          @click="closeForm"
        >
          ×
        </button>
        <p class="eyebrow">{{ formEyebrow }}</p>
        <h2>{{ formTitle }}</h2>
        <template v-if="formKind === 'product'"
          ><label class="client-field"
            >Nombre del producto<input
              v-model.trim="form.name"
              required
              minlength="2"
              maxlength="180"
          /></label>
          <div class="client-form-row">
            <label class="client-field"
              >Código / SKU<input
                v-model.trim="form.sku"
                maxlength="60" /></label
            ><label class="client-field"
              >Unidad<select v-model="form.unit">
                <option v-for="unit in units" :key="unit">{{ unit }}</option>
              </select></label
            >
          </div>
          <div class="client-form-row">
            <label class="client-field"
              >Precio de venta<input
                v-model="form.sale_price"
                type="number"
                min="0"
                step="0.01"
                required /></label
            ><label class="client-field"
              >Costo unitario<input
                v-model="form.cost_price"
                type="number"
                min="0"
                step="0.01"
            /></label>
          </div>
          <div class="client-form-row">
            <label class="client-field"
              >Categoría<select v-model="form.category_id">
                <option value="">Sin categoría</option>
                <option
                  v-for="item in categories"
                  :key="item.id"
                  :value="item.id"
                >
                  {{ item.name }}
                </option>
              </select></label
            ><label class="client-field"
              >Proveedor<select v-model="form.supplier_id">
                <option value="">Sin proveedor</option>
                <option
                  v-for="item in suppliers"
                  :key="item.id"
                  :value="item.id"
                >
                  {{ item.name }}
                </option>
              </select></label
            >
          </div>
          <label class="client-field"
            >Alerta de stock mínimo<input
              v-model.number="form.minimum_stock"
              type="number"
              min="0"
              step="1"
          /></label>
          <p class="modal-hint">
            El stock empieza en cero. Registra una entrada en el kardex para
            ingresar existencias.
          </p></template
        >
        <template v-else-if="formKind === 'supplier'"
          ><label class="client-field"
            >Nombre del proveedor<input
              v-model.trim="supplierForm.name"
              required
              minlength="2"
              maxlength="180" /></label
          ><label class="client-field"
            >RUC / identificación<input
              v-model.trim="supplierForm.tax_id"
              maxlength="20"
          /></label>
          <div class="client-form-row">
            <label class="client-field"
              >Correo<input
                v-model.trim="supplierForm.email"
                type="email"
                maxlength="254" /></label
            ><label class="client-field"
              >Teléfono<input v-model.trim="supplierForm.phone" maxlength="40"
            /></label>
          </div>
          <label class="client-field"
            >Dirección<input
              v-model.trim="supplierForm.address"
              maxlength="240" /></label
        ></template>
        <template v-else-if="formKind === 'category'"
          ><label class="client-field"
            >Nombre de categoría<input
              v-model.trim="categoryName"
              required
              minlength="2"
              maxlength="100" /></label
        ></template>
        <template v-else-if="formKind === 'history'">
          <p class="modal-description">
            Movimientos del producto {{ selectedProduct?.name }} en las
            sucursales autorizadas.
          </p>
          <div v-if="historyLoading" class="clients-state">
            Consultando historial…
          </div>
          <p
            v-else-if="historyError"
            class="form-message is-error"
            role="alert"
          >
            {{ historyError }}
          </p>
          <p v-else-if="!movements.length" class="modal-description">
            Todavía no existen movimientos para este producto.
          </p>
          <div v-else class="movement-history">
            <article v-for="movement in movements" :key="movement.id">
              <div>
                <strong>{{ movement.reason }}</strong
                ><small
                  >{{ movement.movement_type }} · Sucursal
                  {{ movement.branch_id.slice(0, 8) }} ·
                  {{ formatDate(movement.created_at) }}</small
                >
              </div>
              <span
                :class="
                  movement.quantity_delta > 0
                    ? 'movement-entry'
                    : 'movement-exit'
                "
                >{{ movement.quantity_delta > 0 ? "+" : ""
                }}{{ movement.quantity_delta }}</span
              >
            </article>
          </div>
        </template>
        <template v-else
          ><p class="modal-description">
            {{
              movementKind === "entry"
                ? "Suma unidades a las existencias."
                : "Registra una salida disponible de inventario."
            }}
            El movimiento queda en el kardex de {{ selectedProduct?.name }}.
          </p>
          <label class="client-field"
            >Sucursal<select v-model="movementBranch" required>
              <option
                v-for="(id, index) in auth.profile?.branch_ids ?? []"
                :key="id"
                :value="id"
              >
                Sucursal {{ index + 1 }} · {{ id.slice(0, 8) }}
              </option>
            </select></label
          ><label class="client-field"
            >Cantidad<input
              v-model.number="movementQuantity"
              type="number"
              min="1"
              step="1"
              required /></label
          ><label class="client-field"
            >Motivo<input
              v-model.trim="movementReason"
              minlength="3"
              maxlength="240"
              required /></label
        ></template>
        <p v-if="formError" class="form-message is-error" role="alert">
          {{ formError }}
        </p>
        <div class="modal-actions">
          <button
            class="modal-cancel"
            type="button"
            :disabled="saving"
            @click="closeForm"
          >
            Cancelar</button
          ><button
            v-if="formKind !== 'history'"
            class="clients-primary"
            type="submit"
            :disabled="saving"
          >
            {{ saving ? "Guardando…" : "Guardar" }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { ApiError } from "../services/apiClient";
import {
  createMovement,
  deactivateCategory,
  deactivateProduct,
  deactivateSupplier,
  listCategories,
  listMovements,
  listProducts,
  listSuppliers,
  saveCategory,
  saveProduct,
  saveSupplier,
  type CategoryRecord,
  type MovementRecord,
  type ProductInput,
  type ProductRecord,
  type SupplierInput,
  type SupplierRecord,
} from "../services/catalogService";
import { useAuthStore } from "../stores/authStore";

type TabId = "products" | "categories" | "suppliers";
type FormKind =
  | "product"
  | "category"
  | "supplier"
  | "movement"
  | "history"
  | null;
const tabs: { id: TabId; label: string }[] = [
  { id: "products", label: "Productos e inventario" },
  { id: "categories", label: "Categorías" },
  { id: "suppliers", label: "Proveedores" },
];
const units = [
  "Unidad",
  "Caja",
  "Kg",
  "Litro",
  "Gramo",
  "ml",
  "Paquete",
  "Docena",
];
const auth = useAuthStore();
const activeTab = ref<TabId>("products");
const products = ref<ProductRecord[]>([]);
const categories = ref<CategoryRecord[]>([]);
const suppliers = ref<SupplierRecord[]>([]);
const loading = ref(true);
const loadFailed = ref(false);
const saving = ref(false);
const message = ref("");
const messageIsError = ref(false);
const search = ref("");
const formKind = ref<FormKind>(null);
const formError = ref("");
const productEditing = ref<ProductRecord | null>(null);
const supplierEditing = ref<SupplierRecord | null>(null);
const categoryEditing = ref<CategoryRecord | null>(null);
const selectedProduct = ref<ProductRecord | null>(null);
const movements = ref<MovementRecord[]>([]);
const historyLoading = ref(false);
const historyError = ref("");
const movementKind = ref<"entry" | "exit">("entry");
const movementBranch = ref("");
const movementQuantity = ref(1);
const movementReason = ref("");
const categoryName = ref("");
const form = reactive({
  name: "",
  sku: "",
  unit: "Unidad",
  sale_price: "0.00",
  cost_price: "0.00",
  category_id: "",
  supplier_id: "",
  minimum_stock: 0,
});
const supplierForm = reactive({
  name: "",
  tax_id: "",
  email: "",
  phone: "",
  address: "",
});
const filteredProducts = computed(() => {
  const term = search.value.trim().toLocaleLowerCase();
  return products.value.filter(
    (item) =>
      !term ||
      item.name.toLocaleLowerCase().includes(term) ||
      item.sku?.toLocaleLowerCase().includes(term),
  );
});
const createLabel = computed(() =>
  activeTab.value === "products"
    ? "Nuevo producto"
    : activeTab.value === "categories"
      ? "Nueva categoría"
      : "Nuevo proveedor",
);
const formTitle = computed(() =>
  formKind.value === "history"
    ? `Kardex · ${selectedProduct.value?.name ?? "Producto"}`
    : formKind.value === "product"
      ? productEditing.value
        ? "Editar producto"
        : "Nuevo producto"
      : formKind.value === "supplier"
        ? supplierEditing.value
          ? "Editar proveedor"
          : "Nuevo proveedor"
        : formKind.value === "category"
          ? categoryEditing.value
            ? "Renombrar categoría"
            : "Nueva categoría"
          : movementKind.value === "entry"
            ? "Registrar entrada"
            : "Registrar salida",
);
const formEyebrow = computed(() =>
  formKind.value === "history"
    ? "HISTORIAL DE EXISTENCIAS"
    : formKind.value === "movement"
      ? "KARDEX DE INVENTARIO"
      : formKind.value === "category"
        ? "ORGANIZACIÓN DE PRODUCTOS"
        : formKind.value === "supplier"
          ? "RED DE ABASTECIMIENTO"
          : "CATÁLOGO DEL COMERCIO",
);

onMounted(() => void loadCatalog());
function selectTab(tab: TabId): void {
  activeTab.value = tab;
  message.value = "";
}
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
async function loadCatalog(): Promise<void> {
  const token = auth.accessToken;
  if (!token) return;
  loading.value = true;
  try {
    [categories.value, suppliers.value, products.value] = await Promise.all([
      listCategories(token),
      listSuppliers(token),
      listProducts(token),
    ]);
    loadFailed.value = false;
    message.value = "";
    messageIsError.value = false;
  } catch (error) {
    message.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo cargar el catálogo.";
    messageIsError.value = true;
    loadFailed.value = true;
  } finally {
    loading.value = false;
  }
}
function clearProductForm(): void {
  Object.assign(form, {
    name: "",
    sku: "",
    unit: "Unidad",
    sale_price: "0.00",
    cost_price: "0.00",
    category_id: "",
    supplier_id: "",
    minimum_stock: 0,
  });
}
function startCreate(): void {
  formError.value = "";
  productEditing.value = null;
  supplierEditing.value = null;
  categoryEditing.value = null;
  if (activeTab.value === "products") {
    clearProductForm();
    formKind.value = "product";
  } else if (activeTab.value === "categories") {
    categoryName.value = "";
    formKind.value = "category";
  } else {
    Object.assign(supplierForm, {
      name: "",
      tax_id: "",
      email: "",
      phone: "",
      address: "",
    });
    formKind.value = "supplier";
  }
}
function editProduct(item: ProductRecord): void {
  productEditing.value = item;
  Object.assign(form, {
    name: item.name,
    sku: item.sku ?? "",
    unit: item.unit,
    sale_price: item.sale_price,
    cost_price: item.cost_price,
    category_id: item.category_id ?? "",
    supplier_id: item.supplier_id ?? "",
    minimum_stock: item.minimum_stock,
  });
  formKind.value = "product";
  formError.value = "";
}
function editSupplier(item: SupplierRecord): void {
  supplierEditing.value = item;
  Object.assign(supplierForm, {
    name: item.name,
    tax_id: item.tax_id ?? "",
    email: item.email ?? "",
    phone: item.phone ?? "",
    address: item.address ?? "",
  });
  formKind.value = "supplier";
  formError.value = "";
}
function editCategory(item: CategoryRecord): void {
  categoryEditing.value = item;
  categoryName.value = item.name;
  formKind.value = "category";
  formError.value = "";
}
function startMovement(item: ProductRecord, type: "entry" | "exit"): void {
  selectedProduct.value = item;
  movementKind.value = type;
  movementBranch.value = auth.profile?.branch_ids[0] ?? "";
  movementQuantity.value = 1;
  movementReason.value = "";
  formKind.value = "movement";
  formError.value = "";
}
async function startHistory(item: ProductRecord): Promise<void> {
  selectedProduct.value = item;
  movements.value = [];
  historyError.value = "";
  formKind.value = "history";
  historyLoading.value = true;
  try {
    if (auth.accessToken) {
      movements.value = await listMovements(auth.accessToken, item.id);
    }
  } catch (error) {
    historyError.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo consultar el kardex.";
  } finally {
    historyLoading.value = false;
  }
}
function closeForm(): void {
  if (!saving.value) formKind.value = null;
}
async function submitForm(): Promise<void> {
  const token = auth.accessToken;
  if (!token) return;
  saving.value = true;
  formError.value = "";
  try {
    if (formKind.value === "product") {
      const payload: ProductInput = {
        name: form.name,
        sku: form.sku || null,
        category_id: form.category_id || null,
        supplier_id: form.supplier_id || null,
        unit: form.unit,
        sale_price: form.sale_price,
        cost_price: form.cost_price || "0",
        minimum_stock: form.minimum_stock,
      };
      await saveProduct(token, payload, productEditing.value?.id);
    } else if (formKind.value === "supplier") {
      const payload: SupplierInput = {
        name: supplierForm.name,
        tax_id: supplierForm.tax_id || null,
        email: supplierForm.email || null,
        phone: supplierForm.phone || null,
        address: supplierForm.address || null,
      };
      await saveSupplier(token, payload, supplierEditing.value?.id);
    } else if (formKind.value === "category") {
      await saveCategory(token, categoryName.value, categoryEditing.value?.id);
    } else if (selectedProduct.value) {
      if (!movementBranch.value)
        throw new Error(
          "Tu cuenta no tiene una sucursal habilitada para registrar movimientos.",
        );
      await createMovement(token, selectedProduct.value.id, {
        branch_id: movementBranch.value,
        movement_type: movementKind.value,
        quantity_delta:
          movementKind.value === "entry"
            ? movementQuantity.value
            : -movementQuantity.value,
        reason: movementReason.value,
      });
    }
    formKind.value = null;
    message.value = "Cambios guardados correctamente.";
    messageIsError.value = false;
    await loadCatalog();
  } catch (error) {
    formError.value =
      error instanceof ApiError || error instanceof Error
        ? error.message
        : "No se pudo guardar el registro.";
  } finally {
    saving.value = false;
  }
}
async function removeProduct(item: ProductRecord): Promise<void> {
  if (
    !auth.accessToken ||
    !window.confirm(
      `¿Dar de baja ${item.name}? El historial de inventario se conservará.`,
    )
  )
    return;
  await runAction(() => deactivateProduct(auth.accessToken!, item.id));
}
async function removeSupplier(item: SupplierRecord): Promise<void> {
  if (
    !auth.accessToken ||
    !window.confirm(`¿Dar de baja al proveedor ${item.name}?`)
  )
    return;
  await runAction(() => deactivateSupplier(auth.accessToken!, item.id));
}
async function removeCategory(item: CategoryRecord): Promise<void> {
  if (
    !auth.accessToken ||
    !window.confirm(`¿Desactivar la categoría ${item.name}?`)
  )
    return;
  await runAction(() => deactivateCategory(auth.accessToken!, item.id));
}
async function runAction(action: () => Promise<void>): Promise<void> {
  try {
    await action();
    message.value = "Registro desactivado. El historial se conserva.";
    messageIsError.value = false;
    await loadCatalog();
  } catch (error) {
    message.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo completar la acción.";
    messageIsError.value = true;
  }
}
</script>
