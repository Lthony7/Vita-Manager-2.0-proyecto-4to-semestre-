import { defineStore } from "pinia";
import { ref } from "vue";
import {
  platformRequest,
  type PlatformProfile,
} from "../services/platformService";
import type { TokenResponse } from "../services/authService";

export const usePlatformStore = defineStore("platform", () => {
  const accessToken = ref<string | null>(null);
  const profile = ref<PlatformProfile | null>(null);
  const loading = ref(false);
  function clear() {
    accessToken.value = null;
    profile.value = null;
  }
  async function signIn(email: string, password: string) {
    loading.value = true;
    try {
      const result = await platformRequest<TokenResponse>(
        "/auth/token",
        undefined,
        {
          method: "POST",
          body: { email, password },
        },
      );
      accessToken.value = result.access_token;
      profile.value = await platformRequest<PlatformProfile>(
        "/auth/me",
        result.access_token,
      );
    } catch (error) {
      clear();
      throw error;
    } finally {
      loading.value = false;
    }
  }
  async function signOut() {
    if (accessToken.value)
      await platformRequest("/auth/logout", accessToken.value, {
        method: "POST",
      });
    clear();
  }
  return { accessToken, profile, loading, signIn, signOut, clear };
});
