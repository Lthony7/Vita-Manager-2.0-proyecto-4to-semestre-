import { defineStore } from "pinia";
import { ref } from "vue";

import { ApiError } from "../services/apiClient";
import { checkReadiness } from "../services/healthService";

export const useSystemStore = defineStore("system", () => {
  const isLoading = ref(false);
  const isReady = ref<boolean | null>(null);
  const errorMessage = ref<string | null>(null);
  const checkedAt = ref<Date | null>(null);

  async function refreshReadiness(): Promise<void> {
    isLoading.value = true;
    errorMessage.value = null;
    try {
      await checkReadiness();
      isReady.value = true;
      checkedAt.value = new Date();
    } catch (error) {
      isReady.value = false;
      errorMessage.value =
        error instanceof ApiError
          ? error.message
          : "No se pudo verificar el estado del sistema.";
    } finally {
      isLoading.value = false;
    }
  }

  return { isLoading, isReady, errorMessage, checkedAt, refreshReadiness };
});
