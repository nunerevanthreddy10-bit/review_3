export const percent = (v) => `${Math.round(v * 100)}%`;
export const points = (v) => `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(1)}`;
export const count = (v) => v.toLocaleString("en-IN");
export const day = (iso) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
export const plural = (n, word) => `${count(n)} ${word}${n === 1 ? "" : "s"}`;
export const factorValue = (f) => (f.feature === "research" ? (f.value ? "Yes" : "No") : f.value);
