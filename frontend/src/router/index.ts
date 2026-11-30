import { createRouter, createWebHistory } from "vue-router";

import { useAuthStore } from "../stores/authStore";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/iniciar-sesion",
      name: "login",
      component: () => import("../views/LoginView.vue"),
      meta: { public: true },
    },
    {
      path: "/configurar-propietarios",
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
          component: () => import("../views/ClientsView.vue"),
        },
        {
          path: "catalogo",
          name: "catalog",
          component: () => import("../views/CatalogView.vue"),
        },
        {
          path: "ventas",
          name: "sales",
          component: () => import("../views/SalesView.vue"),
        },
        {
          path: "caja",
          name: "cash",
          component: () => import("../views/CashView.vue"),
        },
        {
          path: "compras",
          name: "purchases",
          component: () => import("../views/PurchasesView.vue"),
        },
        {
          path: "gastos",
          name: "expenses",
          component: () => import("../views/ExpensesView.vue"),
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
  const auth = useAuthStore();
  if (to.meta.requiresAuth && !auth.accessToken) return { name: "login" };
  if (to.name === "login" && auth.accessToken) return { name: "home" };
});

export default router;
