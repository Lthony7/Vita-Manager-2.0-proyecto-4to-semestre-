<template>
  <div class="client-modal-backdrop" @click.self="!busy && emit('close')">
    <form
      ref="dialog"
      class="client-modal"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      @submit.prevent="emit('save', { ...values })"
      @keydown.esc="!busy && emit('close')"
      @keydown.tab="trapFocus"
    >
      <button
        type="button"
        class="modal-close"
        aria-label="Cerrar"
        :disabled="busy"
        @click="emit('close')"
      >
        ×
      </button>
      <h2 :id="titleId">{{ title }}</h2>
      <p v-if="description">{{ description }}</p>
      <label v-for="field in fields" :key="field.name" class="client-field">
        {{ field.label }}
        <select
          v-if="field.type === 'select' || field.type === 'multiple'"
          v-model="values[field.name]"
          :multiple="field.type === 'multiple'"
          :required="field.required"
          :disabled="busy || field.disabled"
        >
          <option
            v-for="option in field.options"
            :key="option.value"
            :value="option.value"
          >
            {{ option.label }}
          </option>
        </select>
        <textarea
          v-else-if="field.type === 'textarea'"
          v-model="values[field.name] as string"
          :required="field.required"
          :minlength="field.min"
          :maxlength="field.max || 240"
          :disabled="busy"
        />
        <input
          v-else
          v-model="values[field.name]"
          :type="field.type || 'text'"
          :required="field.required"
          :min="field.type === 'number' ? field.min : undefined"
          :max="field.type === 'number' ? field.max : undefined"
          :step="field.step"
          :minlength="field.type !== 'number' ? field.min : undefined"
          :maxlength="field.type !== 'number' ? field.max : undefined"
          :disabled="busy || field.disabled"
          :autocomplete="field.type === 'password' ? 'new-password' : 'off'"
        />
        <small v-if="field.hint">{{ field.hint }}</small>
      </label>
      <p v-if="error" class="form-message is-error" role="alert">{{ error }}</p>
      <div class="modal-actions">
        <button
          type="button"
          class="modal-cancel"
          :disabled="busy"
          @click="emit('close')"
        >
          Cancelar</button
        ><button class="clients-primary" :disabled="busy">
          {{ busy ? "Guardando…" : "Guardar cambios" }}
        </button>
      </div>
    </form>
  </div>
</template>
<script setup lang="ts">
import { onMounted, onUnmounted, reactive, ref, useId } from "vue";
export interface FormField {
  name: string;
  label: string;
  type?:
    | "text"
    | "email"
    | "password"
    | "number"
    | "date"
    | "select"
    | "multiple"
    | "textarea";
  required?: boolean;
  disabled?: boolean;
  min?: number;
  max?: number;
  step?: string;
  hint?: string;
  options?: { value: string; label: string }[];
}
const props = defineProps<{
  title: string;
  description?: string;
  fields: FormField[];
  initial: Record<string, unknown>;
  busy: boolean;
  error: string;
}>();
const emit = defineEmits<{
  save: [values: Record<string, unknown>];
  close: [];
}>();
const titleId = useId(),
  dialog = ref<HTMLFormElement | null>(null);
const values = reactive<Record<string, any>>(structuredClone(props.initial));
let previous: HTMLElement | null = null;
function focusable() {
  return Array.from(
    dialog.value?.querySelectorAll<HTMLElement>(
      "input:not(:disabled), select:not(:disabled), textarea:not(:disabled), button:not(:disabled)",
    ) ?? [],
  );
}
function trapFocus(event: KeyboardEvent) {
  const nodes = focusable(),
    first = nodes[0],
    last = nodes[nodes.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last?.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first?.focus();
  }
}
onMounted(() => {
  previous = document.activeElement as HTMLElement;
  focusable()[1]?.focus();
});
onUnmounted(() => previous?.focus());
</script>
