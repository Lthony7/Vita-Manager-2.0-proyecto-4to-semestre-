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
