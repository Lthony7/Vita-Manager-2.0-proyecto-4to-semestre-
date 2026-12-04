import { createRouter, createWebHistory } from "vue-router";

import { useAuthStore } from "../stores/authStore";
import { usePlatformStore } from "../stores/platformStore";

// Solo se habilita el registro de negocios; el resto del panel SaaS queda para otra fase.
const platformUiEnabled = false;

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/plataforma/iniciar-sesion",
      name: "platform-login",
      component: () => import("../views/PlatformLoginView.vue"),
    },
    {
      path: "/plataforma",
      component: () => import("../layouts/PlatformShell.vue"),
      meta: { requiresPlatformAuth: true },
      children: [
        {
          path: "",
          name: "platform-overview",
          component: () => import("../views/PlatformView.vue"),
          meta: { platformSection: "overview" },
        },
        {
          path: "empresas",
          name: "platform-companies",
          component: () => import("../views/PlatformCompaniesView.vue"),
          meta: { platformSection: "companies" },
        },
        {
          path: "planes",
          name: "platform-plans",
          component: () => import("../views/PlatformPlansView.vue"),
          meta: { platformSection: "plans" },
        },
        {
          path: "suscripciones",
          name: "platform-subscriptions",
          component: () => import("../views/PlatformSubscriptionsView.vue"),
          meta: { platformSection: "subscriptions" },
        },
        {
          path: "accesos",
          name: "platform-access",
          component: () => import("../views/PlatformView.vue"),
          meta: { platformSection: "access" },
        },
        {
          path: "auditoria",
          name: "platform-audit",
          component: () => import("../views/PlatformView.vue"),
          meta: { platformSection: "audit" },
        },
      ],
    },
    {
      path: "/iniciar-sesion",
      name: "login",
      component: () => import("../views/LoginView.vue"),
      meta: { public: true },
    },
    {
      path: "/configurar-plataforma",
      name: "initial-setup",
      component: () => import("../views/InitialSetupView.vue"),
      meta: { public: true },
    },
    {
      path: "/",
      component: () => import("../layouts/AppShell.vue"),
      meta: { requiresAuth: true },
      children: [
        {
          path: "",
          name: "home",
          component: () => import("../views/HomeView.vue"),
        },
        {
          path: "clientes",
          name: "clients",
          meta: { module: "clients" },
          component: () => import("../views/ClientsView.vue"),
        },
        {
          path: "catalogo",
          name: "catalog",
          meta: { module: "catalog" },
          component: () => import("../views/CatalogView.vue"),
        },
        {
          path: "ventas",
          name: "sales",
          meta: { module: "sales" },
          component: () => import("../views/SalesView.vue"),
        },
        {
          path: "caja",
          name: "cash",
          meta: { module: "cash" },
          component: () => import("../views/CashView.vue"),
        },
        {
          path: "compras",
          name: "purchases",
          meta: { module: "purchases" },
          component: () => import("../views/PurchasesView.vue"),
        },
        {
          path: "gastos",
          name: "expenses",
          meta: { module: "expenses" },
          component: () => import("../views/ExpensesView.vue"),
        },
        {
          path: "usuarios",
          name: "users",
          component: () => import("../views/UsersView.vue"),
          meta: { permission: "users:manage" },
        },
        {
          path: "reportes",
          name: "reports",
          component: () => import("../views/ReportsView.vue"),
          meta: { permission: "reports:read" },
        },
        {
          path: "roles",
          name: "roles",
          component: () => import("../views/RolesView.vue"),
          meta: { permission: "roles:manage" },
        },
        {
          path: ":pathMatch(.*)*",
          name: "not-found",
          component: () => import("../views/NotFoundView.vue"),
        },
      ],
    },
  ],
});

router.beforeEach((to) => {
  if (
    !platformUiEnabled &&
    (to.path === "/plataforma" || to.path.startsWith("/plataforma/")) &&
    to.name !== "platform-login" &&
    to.name !== "platform-companies"
  )
    return { name: "platform-companies" };
  const platform = usePlatformStore();
  if (to.meta.requiresPlatformAuth && !platform.accessToken)
    return { name: "platform-login" };
  if (to.name === "platform-login" && platform.accessToken)
    return { name: "platform-companies" };
  const auth = useAuthStore();
  if (to.meta.requiresAuth && !auth.accessToken) return { name: "login" };
  const module = to.meta.module;
  if (typeof module === "string" && !auth.canAccessModule(module))
    return { name: "home" };
  const permission = to.meta.permission;
  if (typeof permission === "string" && !auth.hasPermission(permission))
    return { name: "home" };
  if (to.name === "login" && auth.accessToken) return { name: "home" };
});

export default router;
