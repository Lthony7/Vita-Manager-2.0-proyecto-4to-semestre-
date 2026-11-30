import { defineStore } from "pinia";
import { ref } from "vue";

import {
  getProfile,
  isMembershipChoice,
  login,
  type MembershipOption,
  type TenantProfile,
} from "../services/authService";

export const useAuthStore = defineStore("auth", () => {
  const accessToken = ref<string | null>(null);
  const profile = ref<TenantProfile | null>(null);
  const memberships = ref<MembershipOption[]>([]);
  const loading = ref(false);

  function hasPermission(code: string): boolean {
    return Boolean(
      profile.value?.role_codes.includes("owner") ||
      profile.value?.role_codes.includes("administrador") ||
      profile.value?.permissions.includes(code),
    );
  }

  async function signIn(
    email: string,
    password: string,
    membershipId?: string,
  ): Promise<"choose-membership" | "signed-in"> {
    loading.value = true;
    try {
      const result = await login(email, password, membershipId);
      if (isMembershipChoice(result)) {
        memberships.value = result;
        return "choose-membership";
      }

      accessToken.value = result.access_token;
      profile.value = await getProfile(result.access_token);
      memberships.value = [];
      return "signed-in";
    } catch (error) {
      accessToken.value = null;
      profile.value = null;
      throw error;
    } finally {
      loading.value = false;
    }
  }

  function signOut(): void {
    accessToken.value = null;
    profile.value = null;
    memberships.value = [];
  }

  return {
    accessToken,
    profile,
    memberships,
    loading,
    signIn,
    signOut,
    hasPermission,
  };
});
