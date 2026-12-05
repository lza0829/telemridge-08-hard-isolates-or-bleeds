import { ref } from "vue";

let saved = null;
try {
  saved = JSON.parse(localStorage.getItem("currentDevice") || "null");
} catch (e) {
  saved = null;
}

export const currentDevice = ref(
  saved && saved.id ? saved : { id: 1, name: "脊端甲" }
);

export function setCurrentDevice(d) {
  currentDevice.value = { id: d.id, name: d.name };
  localStorage.setItem("currentDevice", JSON.stringify(currentDevice.value));
}
