const NEXT = { todo: "doing", doing: "done" };

async function render() {
  const cards = await (await fetch("/api/cards")).json();
  for (const col of ["todo", "doing", "done"]) document.getElementById(col).innerHTML = "";
  for (const c of cards) {
    const el = document.createElement("div");
    el.className = "card";
    el.dataset.id = c.id;
    const t = document.createElement("span");
    t.textContent = c.title;
    el.appendChild(t);
    if (NEXT[c.column]) {
      const b = document.createElement("button");
      b.className = "move-right";
      b.textContent = "→";
      b.onclick = async () => {
        await fetch(`/api/cards/${c.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ column: NEXT[c.column] }) });
        render();
      };
      el.appendChild(b);
    }
    document.getElementById(c.column).appendChild(el);
  }
}

document.getElementById("new-card").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("card-title");
  const title = input.value.trim();
  if (!title) return;
  await fetch("/api/cards", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title }) });
  input.value = "";
  render();
});

render();
