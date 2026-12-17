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
      <button
        v-if="canManage"
        class="clients-primary"
        type="button"
        @click="startCreate"
      >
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
        <label class="client-field"
          >Estado<select v-model="productState">
            <option value="active">Activos</option>
            <option value="inactive">Inactivos</option>
            <option value="all">Todos</option>
          </select></label
        >
        <label class="client-search"
          ><span aria-hidden="true">⌕</span
          ><input
            v-model.trim="search"
            type="search"
            placeholder="Buscar producto o código"
        /></label>
        <span class="client-count"
          >{{ paginatedProducts.length }} productos</span
        >
      </div>
      <div v-if="!paginatedProducts.length" class="clients-state clients-empty">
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
          v-if="!search && canManage"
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
            <tr
              v-for="item in paginatedProducts"
              :key="item.id"
              :class="{ 'catalog-target': route.query.product === item.id }"
            >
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
                    !item.is_active
                      ? "Inactivo"
                      : item.minimum_stock > 0 &&
                          item.stock <= item.minimum_stock
                        ? "Stock bajo"
                        : "Disponible"
                  }}</span
                >
              </td>
              <td class="client-actions">
                <button
                  v-if="item.is_active && canManage"
                  type="button"
                  @click="editProduct(item)"
                >
                  Editar</button
                ><button
                  v-if="
                    item.is_active && auth.hasPermission('inventory:manage')
                  "
                  type="button"
                  @click="startMovement(item, 'entry')"
                >
                  Entrada</button
                ><button
                  v-if="
                    item.is_active && auth.hasPermission('inventory:manage')
                  "
                  type="button"
                  @click="startMovement(item, 'exit')"
                >
                  Salida</button
                ><button
                  v-if="auth.hasPermission('inventory:read')"
                  type="button"
                  @click="startHistory(item)"
                >
                  Kardex</button
                ><button
                  type="button"
                  class="danger-action"
                  v-if="item.is_active && canManage"
                  @click="removeProduct(item)"
                >
                  Dar de baja
                </button>
                <button
                  type="button"
                  @click="
                    recordHistory = {
                      kind: 'products',
                      id: item.id,
                      name: item.name,
                    }
                  "
                >
                  Cambios
                </button>
                <button
                  v-if="!item.is_active && canManage"
                  type="button"
                  @click="reactivate('products', item.id)"
                >
                  Reactivar
                </button>
              </td>
            </tr>
          </tbody>
        </table>
        <nav
          class="client-pagination"
          aria-label="Paginación de productos"
        >
          <button
            type="button"
            :disabled="productPage === 1 || loading"
            @click="
              productPage--;
              loadCatalog();
            "
          >
            Anterior</button
          ><span
            >Página {{ productPage }} de {{ Math.max(1, productPageCount) }}</span
          >
          <button
            type="button"
            :disabled="productPage >= productPageCount || loading"
            @click="
              productPage++;
              loadCatalog();
            "
          >
            Siguiente
          </button>
        </nav>
      </div>
    </template>

    <template v-else-if="activeTab === 'categories'">
      <label class="client-field"
        >Estado<select v-model="categoryState">
          <option value="active">Activas</option>
          <option value="inactive">Inactivas</option>
          <option value="all">Todas</option>
        </select></label
      >
      <div v-if="!visibleCategories.length" class="clients-state clients-empty">
        <div class="empty-symbol" aria-hidden="true">◇</div>
        <h2>No hay categorías</h2>
        <p>Organiza el catálogo creando una categoría.</p>
        <button
          v-if="canManage"
          class="clients-primary"
          type="button"
          @click="startCreate"
        >
          Nueva categoría
        </button>
      </div>
      <div v-else class="catalog-list">
        <article
          v-for="category in visibleCategories"
          :key="category.id"
          class="catalog-list-item"
        >
          <div>
            <strong>{{ category.name }}</strong
            ><small>{{ category.is_active ? "Activa" : "Inactiva" }}</small>
          </div>
          <div class="client-actions">
            <button
              v-if="category.is_active && canManage"
              type="button"
              @click="editCategory(category)"
            >
              Renombrar</button
            ><button
              type="button"
              class="danger-action"
              v-if="category.is_active && canManage"
              @click="removeCategory(category)"
            >
              Desactivar
            </button>
            <button
              type="button"
              @click="
                recordHistory = {
                  kind: 'categories',
                  id: category.id,
                  name: category.name,
                }
              "
            >
              Cambios
            </button>
            <button
              v-if="!category.is_active && canManage"
              type="button"
              @click="reactivate('categories', category.id)"
            >
              Reactivar
            </button>
          </div>
        </article>
      </div>
    </template>

    <template v-else>
      <div class="clients-toolbar">
        <label class="client-field"
          >Buscar proveedor<input
            v-model="supplierSearch"
            type="search"
            @input="
              supplierPage = 1;
              loadCatalog();
            " /></label
        ><label class="client-field"
          >Estado<select
            v-model="supplierState"
            @change="
              supplierPage = 1;
              loadCatalog();
            "
          >
            <option value="active">Activos</option>
            <option value="inactive">Inactivos</option>
            <option value="all">Todos</option>
          </select></label
        >
      </div>
      <div v-if="!suppliers.length" class="clients-state clients-empty">
        <div class="empty-symbol" aria-hidden="true">▤</div>
        <h2>No hay proveedores</h2>
        <p>Registra los contactos que abastecen tu comercio.</p>
        <button
          v-if="canManage"
          class="clients-primary"
          type="button"
          @click="startCreate"
        >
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
            <strong
              >{{ supplier.name }} ·
              {{ supplier.is_active ? "Activo" : "Inactivo" }}</strong
            ><small
              >{{ supplier.tax_id || "Sin identificación" }} ·
              {{ supplier.email || supplier.phone || "Sin contacto" }}</small
            >
          </div>
          <div class="client-actions">
            <button
              v-if="supplier.is_active && canManage"
              type="button"
              @click="editSupplier(supplier)"
            >
              Editar</button
            ><button
              type="button"
              class="danger-action"
              v-if="supplier.is_active && canManage"
              @click="removeSupplier(supplier)"
            >
              Dar de baja
            </button>
            <button
              type="button"
              @click="
                recordHistory = {
                  kind: 'suppliers',
                  id: supplier.id,
                  name: supplier.name,
                }
              "
            >
              Historial
            </button>
            <button
              v-if="!supplier.is_active && canManage"
              type="button"
              @click="reactivate('suppliers', supplier.id)"
            >
              Reactivar
            </button>
          </div>
        </article>
      </div>
    </template>

    <nav v-if="activeTab === 'suppliers'" class="client-pagination">
      <button
        :disabled="supplierPage === 1 || loading"
        @click="
          supplierPage--;
          loadCatalog();
        "
      >
        Anterior</button
      ><span>Página {{ supplierPage }}</span
      ><button
        :disabled="suppliers.length < 20 || loading"
        @click="
          supplierPage++;
          loadCatalog();
        "
      >
        Siguiente
      </button>
    </nav>
    <PartnerHistory
      v-if="recordHistory"
      :id="recordHistory.id"
      :name="recordHistory.name"
      :kind="recordHistory.kind"
      @close="recordHistory = null"
    />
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
              >Costo de referencia<input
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
                  v-if="
                    productEditing?.category_id &&
                    !categoryOptions.some(
                      (item) => item.id === productEditing?.category_id,
                    )
                  "
                  :value="productEditing.category_id"
                >
                  {{ productEditing.category_name }} (inactiva; relación
                  existente)
                </option>
                <option
                  v-for="item in categoryOptions"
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
                  v-if="
                    productEditing?.supplier_id &&
                    !supplierOptions.some(
                      (item) => item.id === productEditing?.supplier_id,
                    )
                  "
                  :value="productEditing.supplier_id"
                >
                  {{ productEditing.supplier_name }} (inactivo; relación
                  existente)
                </option>
                <option
                  v-for="item in supplierOptions"
                  :key="item.id"
                  :value="item.id"
                >
                  {{ item.name }}
                </option>
              </select></label
            >
          </div>
          <label class="client-field"
            ><span
              ><input v-model="form.allow_fractional" type="checkbox" />
              Permitir cantidades fraccionarias (hasta 3 decimales)</span
            ></label
          >
          <p class="modal-hint">
            La unidad y esta política no se pueden cambiar después de registrar
            movimientos.
          </p>
          <label class="client-field"
            >Alerta de stock mínimo<input
              v-model.number="form.minimum_stock"
              type="number"
              min="0"
              :step="form.allow_fractional ? 0.001 : 1"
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
          <p v-if="selectedSupplier" class="catalog-supplier-contact">
            Proveedor: <strong>{{ selectedSupplier.name }}</strong>
            <a
              v-if="selectedSupplier.email"
              :href="`mailto:${selectedSupplier.email}`"
              >{{ selectedSupplier.email }}</a
            >
            <a
              v-if="selectedSupplier.phone"
              :href="`tel:${selectedSupplier.phone}`"
              >{{ selectedSupplier.phone }}</a
            >
          </p>
          <p v-else class="catalog-supplier-contact">
            Este producto no tiene un proveedor activo asignado.
          </p>
          <InventoryDetail
            v-if="selectedProduct"
            :product="selectedProduct"
            :initial-branch-id="targetBranch"
          />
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
              :min="selectedProduct?.allow_fractional ? 0.001 : 1"
              :step="selectedProduct?.allow_fractional ? 0.001 : 1"
              required /></label
          ><label v-if="movementKind === 'entry'" class="client-field"
            >Costo unitario de esta entrada (opcional)<input
              v-model="movementCost"
              type="number"
              min="0"
              step="0.01"
            /><small
              >Si no está documentado, deja vacío: la valoración se registrará
              como desconocida.</small
            ></label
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
import PartnerHistory from "../components/PartnerHistory.vue";
import { apiRequest } from "../services/apiClient";
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { ApiError } from "../services/apiClient";
import {
  createMovement,
  deactivateCategory,
  deactivateProduct,
  deactivateSupplier,
  listCategories,
  listProducts,
  listSuppliers,
  listSupplierOptions,
  saveCategory,
  saveProduct,
  saveSupplier,
  type CategoryRecord,
  type ProductInput,
  type ProductPage,
  type ProductRecord,
  type SupplierInput,
  type SupplierRecord,
} from "../services/catalogService";
import InventoryDetail from "../components/InventoryDetail.vue";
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
const route = useRoute();
const recordHistory = ref<{
  kind: "suppliers" | "products" | "categories";
  id: string;
  name: string;
} | null>(null);
const canManage = computed(() => auth.hasPermission("catalog:manage"));
const productState = ref("active"),
  categoryState = ref("active");
const supplierPage = ref(1),
  supplierSearch = ref(""),
  supplierState = ref("active");
const productPage = ref(1);
const activeTab = ref<TabId>("products");
const products = ref<ProductPage | null>(null);
const categories = ref<CategoryRecord[]>([]);
const suppliers = ref<SupplierRecord[]>([]);
const supplierOptions = ref<SupplierRecord[]>([]);
const visibleCategories = computed(() =>
  categories.value.filter(
    (item) =>
      categoryState.value === "all" ||
      item.is_active === (categoryState.value === "active"),
  ),
);
const categoryOptions = computed(() =>
  categories.value.filter((item) => item.is_active),
);
const loading = ref(true);
const loadFailed = ref(false);
const saving = ref(false);
const movementKey = ref(crypto.randomUUID());
const message = ref("");
const messageIsError = ref(false);
const search = ref("");
const formKind = ref<FormKind>(null);
const formError = ref("");
const productEditing = ref<ProductRecord | null>(null);
const supplierEditing = ref<SupplierRecord | null>(null);
const categoryEditing = ref<CategoryRecord | null>(null);
const selectedProduct = ref<ProductRecord | null>(null);
const selectedSupplier = computed(() =>
  supplierOptions.value.find(
    (item) => item.id === selectedProduct.value?.supplier_id,
  ),
);
const targetBranch = computed(() =>
  typeof route.query.branch === "string" &&
  auth.profile?.branch_ids.includes(route.query.branch)
    ? route.query.branch
    : "",
);
const revealedTarget = ref("");
const movementKind = ref<"entry" | "exit">("entry");
const movementBranch = ref("");
const movementQuantity = ref(1);
const movementReason = ref("");
const movementCost = ref("");
const categoryName = ref("");
const form = reactive({
  name: "",
  sku: "",
  unit: "Unidad",
  allow_fractional: false,
  sale_price: "0.00",
  cost_price: "0.00",
  category_id: "",
  supplier_id: "",
  minimum_stock: 10,
});
const supplierForm = reactive({
  name: "",
  tax_id: "",
  email: "",
  phone: "",
  address: "",
});
const paginatedProducts = computed(() => {
  const items = products.value?.items ?? [];
  const term = search.value.trim().toLocaleLowerCase();
  const stateFilter = productState.value;
  return items.filter(
    (item: ProductRecord) =>
      (stateFilter === "all" ||
        item.is_active === (stateFilter === "active")) &&
      (!term ||
        item.name.toLocaleLowerCase().includes(term) ||
        item.sku?.toLocaleLowerCase().includes(term)),
  );
});
const productPageCount = computed(() => {
  const total = products.value?.total ?? 0;
  return Math.ceil(total / 15);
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
watch(
  () => route.query.product,
  () => {
    revealedTarget.value = "";
    revealTarget();
  },
);
watch(
  [productState, search],
  () => {
    productPage.value = 1;
    void loadCatalog();
  },
);
function revealTarget(): void {
  const id = route.query.product;
  if (
    typeof id !== "string" ||
    !products.value?.items?.length ||
    id === revealedTarget.value
  )
    return;
  const product = products.value?.items.find(
    (item: ProductRecord) => item.id === id,
  );
  if (!product) return;
  revealedTarget.value = id;
  activeTab.value = "products";
  productState.value = "all";
  search.value = product.sku || product.name;
  if (auth.hasPermission("inventory:read")) startHistory(product);
}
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
let loadSequence = 0;
async function loadCatalog(): Promise<void> {
  const token = auth.accessToken;
  if (!token) return;
  const sequence = ++loadSequence;
  loading.value = true;
  try {
    const result = await Promise.all([
      listCategories(token, "all"),
      listSuppliers(
        token,
        supplierSearch.value,
        supplierPage.value,
        supplierState.value,
      ),
      listProducts(token, search.value, productPage.value, 15, productState.value),
      listSupplierOptions(token),
    ]);
    if (sequence !== loadSequence) return;
    [categories.value, suppliers.value, products.value, supplierOptions.value] =
      result;
    productPage.value = Math.min(productPage.value, productPageCount.value || 1);
    loadFailed.value = false;
    revealTarget();
  } catch (error) {
    if (sequence !== loadSequence) return;
    message.value =
      error instanceof ApiError
        ? error.message
        : "No se pudo cargar el catálogo.";
    messageIsError.value = true;
    loadFailed.value = true;
  } finally {
    if (sequence === loadSequence) loading.value = false;
  }
}
function clearProductForm(): void {
  Object.assign(form, {
    name: "",
    sku: "",
    unit: "Unidad",
    allow_fractional: false,
    sale_price: "0.00",
    cost_price: "0.00",
    category_id: "",
    supplier_id: "",
    minimum_stock: 10,
  });
}
function startCreate(): void {
  productPage.value = 1;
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
    allow_fractional: item.allow_fractional,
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
  movementCost.value = "";
  movementKey.value = crypto.randomUUID();
  formKind.value = "movement";
  formError.value = "";
}
function startHistory(item: ProductRecord): void {
  selectedProduct.value = item;
  formKind.value = "history";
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
        allow_fractional: form.allow_fractional,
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
      await createMovement(
        token,
        selectedProduct.value.id,
        {
          branch_id: movementBranch.value,
          movement_type: movementKind.value,
          quantity_delta:
            movementKind.value === "entry"
              ? movementQuantity.value
              : -movementQuantity.value,
          reason: movementReason.value,
          unit_cost:
            movementKind.value === "entry" && movementCost.value !== ""
              ? movementCost.value
              : null,
        },
        movementKey.value,
      );
      movementKey.value = crypto.randomUUID();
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
async function reactivate(
  kind: "suppliers" | "products" | "categories",
  id: string,
): Promise<void> {
  if (!auth.accessToken) return;
  await runAction(() =>
    apiRequest<void>(`/${kind}/${id}/state`, {
      method: "PATCH",
      accessToken: auth.accessToken!,
      body: { is_active: true },
    }),
  );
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
    message.value = "Estado actualizado. El historial se conserva.";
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
