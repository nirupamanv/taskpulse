const body = document.getElementById("task-body");
const empty = document.getElementById("empty");

async function api(url, options) {
  const res = await fetch(url, options);
  return res.status === 204 ? null : res.json();
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

async function load() {
  const tasks = await api("/api/tasks");
  body.innerHTML = tasks.map(t => `
    <tr>
      <td class="${t.status === "done" ? "done-text" : ""}">${escapeHtml(t.title)}</td>
      <td><span class="badge p-${t.priority}">${t.priority}</span></td>
      <td><span class="badge s-${t.status}">${t.status === "done" ? "Completed" : "Open"}</span></td>
      <td class="right">
        <button class="icon-btn" onclick="toggle(${t.id})">${t.status === "done" ? "Reopen" : "Complete"}</button>
        <button class="icon-btn danger" onclick="remove(${t.id})">Delete</button>
      </td>
    </tr>`).join("");
  empty.hidden = tasks.length > 0;

  const done = tasks.filter(t => t.status === "done").length;
  const pct = tasks.length ? Math.round((done / tasks.length) * 100) : 0;
  document.getElementById("stat-total").textContent = tasks.length;
  document.getElementById("stat-open").textContent = tasks.length - done;
  document.getElementById("stat-done").textContent = done;
  document.getElementById("stat-pct").textContent = pct + "%";
  document.getElementById("bar-fill").style.width = pct + "%";
}

async function toggle(id) { await api(`/api/tasks/${id}/toggle`, { method: "PUT" }); load(); }
async function remove(id) { await api(`/api/tasks/${id}`, { method: "DELETE" }); load(); }

document.getElementById("task-form").addEventListener("submit", async e => {
  e.preventDefault();
  const title = document.getElementById("title");
  await api("/api/tasks", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: title.value, priority: document.getElementById("priority").value })
  });
  title.value = "";
  load();
});

load();
