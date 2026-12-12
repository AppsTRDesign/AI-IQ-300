const KEY = "counter";
const el = document.getElementById("count");
let value = Math.max(0, parseInt(localStorage.getItem(KEY) || "0", 10) || 0);

function show() {
  el.textContent = String(value);
  localStorage.setItem(KEY, String(value));
}

document.getElementById("inc").addEventListener("click", () => { value += 1; show(); });
document.getElementById("dec").addEventListener("click", () => { value = Math.max(0, value - 1); show(); });
document.getElementById("reset").addEventListener("click", () => { value = 0; show(); });
show();
