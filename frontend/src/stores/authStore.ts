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
  const subscriptionModules = new Set([
    "clients",
    "catalog",
    "inventory",
    "sales",
    "purchases",
    "cash",
    "expenses",
    "reports",
  ]);

  function hasPermission(code: string): boolean {
    const feature = code.split(":", 1)[0];
    if (
      subscriptionModules.has(feature) &&
      profile.value?.features !== null &&
      profile.value?.features !== undefined &&
      !profile.value.features.includes(feature)
    )
      return false;
    if (code === "users:manage" || code === "roles:manage")
      return Boolean(
        profile.value?.role_codes.some((role) =>
          ["owner", "manager", "administrador"].includes(role),
        ),
      );
    return Boolean(
      profile.value?.role_codes.includes("owner") ||
      profile.value?.role_codes.includes("manager") ||
      profile.value?.role_codes.includes("administrador") ||
      profile.value?.permissions.includes(code) ||
      (code.endsWith(":read") &&
        profile.value?.permissions.includes(code.replace(":read", ":manage"))),
    );
  }

  function canAccessModule(module: string): boolean {
    if (
      subscriptionModules.has(module) &&
      profile.value?.features !== null &&
      profile.value?.features !== undefined &&
      !profile.value.features.includes(module)
    )
      return false;
    const requirements: Record<string, string[]> = {
      clients: ["clients:read"],
      catalog: ["catalog:read"],
      sales: ["sales:manage", "clients:read", "catalog:read"],
      purchases: ["purchases:manage", "catalog:read"],
      cash: ["cash:manage"],
      expenses: ["expenses:manage"],
      users: ["users:manage"],
      roles: ["roles:manage"],
    };
    return requirements[module]?.every(hasPermission) ?? false;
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
    canAccessModule,
  };
});
