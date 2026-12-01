import { createPinia } from "pinia";
import { createApp } from "vue";

import App from "./App.vue";
import router from "./router";
import "./styles.css";
import { useAuthStore } from "./stores/authStore";
import { usePlatformStore } from "./stores/platformStore";

const pinia = createPinia();
createApp(App).use(pinia).use(router).mount("#app");
window.addEventListener("traceflow:session-expired", () => {
  useAuthStore(pinia).signOut();
  if (!router.currentRoute.value.path.startsWith("/plataforma"))
    void router.replace({ name: "login" });
});
window.addEventListener("traceflow:platform-session-expired", () => {
  usePlatformStore(pinia).clear();
  if (router.currentRoute.value.path.startsWith("/plataforma"))
    void router.replace({ name: "platform-login" });
});
