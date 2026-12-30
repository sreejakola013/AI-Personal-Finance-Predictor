import { useRef, useState } from "react";
import { Pencil, Sparkles, Trash2, Upload } from "lucide-react";
import api, { errorText, money } from "../api";
import { EXPENSE_CATEGORIES, INCOME_CATEGORIES } from "../constants";
import useApi from "../useApi";

// Today's date in the user's own time zone, as YYYY-MM-DD
const today = () => new Date().toLocaleDateString("en-CA");
const emptyForm = () => ({
  type: "expense",
  amount: "",
  category: "Food",
  description: "",
  date: today(),
});

export default function Transactions() {
  const [filters, setFilters] = useState({ type: "", month: "" });
  const query = new URLSearchParams(filters).toString();
  const { data, error, reload } = useApi(`/transactions?${query}`);

  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [message, setMessage] = useState(null); // { ok, text }
  const fileInput = useRef(null);

  const categories = form.type === "income" ? INCOME_CATEGORIES : EXPENSE_CATEGORIES;

  function change(e) {
    const { name, value } = e.target;
    if (name === "type") {
      const list = value === "income" ? INCOME_CATEGORIES : EXPENSE_CATEGORIES;
      setForm({ ...form, type: value, category: list[0] });
    } else {
      setForm({ ...form, [name]: value });
    }
  }

  // Runs a request, then shows the result and refreshes the list
  async function run(request, text) {
    try {
      const response = await request();
      setMessage({ ok: true, text: typeof text === "function" ? text(response.data) : text });
      reload();
      return true;
    } catch (err) {
      setMessage({ ok: false, text: errorText(err) });
      return false;
    }
  }

  function stopEditing() {
    setForm(emptyForm());
    setEditingId(null);
  }

  async function save(e) {
    e.preventDefault();
    const saved = editingId
      ? await run(() => api.put(`/transactions/${editingId}`, form), "Transaction updated.")
      : await run(() => api.post("/transactions", form), "Transaction added.");
    if (saved) stopEditing();
  }

   async function suggest() {
    try {
      const { data: guess } = await api.post("/ai/categorize", {
        description: form.description,
      });
      if (guess.confidence < 0.35) {
        setMessage({ ok: false, text: "AI is not sure about this one. Please choose the category yourself." });
        return;
      }
      setForm((f) => ({ ...f, category: guess.category }));
      const sure = Math.round(guess.confidence * 100);
      setMessage({ ok: true, text: `AI suggests ${guess.category} (${sure}% sure).` });
    } catch (err) {
      setMessage({ ok: false, text: errorText(err) });
    }
  }

  function edit({ id, ...values }) {
    setForm(values);
    setEditingId(id);
    window.scrollTo({ top: 0 });
  }

  async function remove(id) {
    if (!window.confirm("Delete this transaction?")) return;
    if (await run(() => api.delete(`/transactions/${id}`), "Transaction deleted.")) {
      if (id === editingId) stopEditing();
    }
  }

  function importFile(e) {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    run(
      () => api.post("/transactions/import", body),
      (r) => `Imported ${r.imported} transactions, skipped ${r.skipped}. ${r.errors.join(". ")}`,
    );
  }

  return (
    <>
      <header className="topbar row">
        <div>
          <h1>Transactions</h1>
          <p className="muted">Add, edit and import income and expenses</p>
        </div>
        <button className="button secondary" onClick={() => fileInput.current.click()}>
          <Upload size={17} /> Import CSV
        </button>
        <input ref={fileInput} type="file" accept=".csv" hidden onChange={importFile} />
      </header>

      {message && (
        <div className={message.ok ? "success-message" : "error-message"} role="status">
          {message.text}
        </div>
      )}

      <form className="panel form-grid" onSubmit={save}>
        <label>
          Type
          <select name="type" value={form.type} onChange={change}>
            <option value="expense">Expense</option>
            <option value="income">Income</option>
          </select>
        </label>
        <label>
          Amount (₹)
          <input name="amount" type="number" min="0.01" step="0.01" value={form.amount} onChange={change} required />
        </label>
        <label>
          Date
          <input name="date" type="date" max={today()} value={form.date} onChange={change} required />
        </label>
        <label className="wide">
          Description
          <input name="description" maxLength={200} placeholder="For example: Uber to college" value={form.description} onChange={change} />
        </label>
        <label>
          Category
          <select name="category" value={form.category} onChange={change}>
            {categories.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <div className="form-actions">
          <button className="button">{editingId ? "Save changes" : "Add transaction"}</button>
          {form.type === "expense" && (
            <button type="button" className="button secondary" onClick={suggest} disabled={form.description.trim().length < 3}>
              <Sparkles size={17} /> Suggest category
            </button>
          )}
          {editingId && (
            <button type="button" className="link-button" onClick={stopEditing}>Cancel</button>
          )}
        </div>
      </form>

      <section className="panel">
        <div className="filters">
          <label>
            Show
            <select value={filters.type} onChange={(e) => setFilters({ ...filters, type: e.target.value })}>
              <option value="">All types</option>
              <option value="expense">Expenses</option>
              <option value="income">Income</option>
            </select>
          </label>
          <label>
            Month
            <input type="month" value={filters.month} onChange={(e) => setFilters({ ...filters, month: e.target.value })} />
          </label>
        </div>

        {error && <div className="error-message">{error}</div>}
        {data && data.transactions.length === 0 && <p className="muted">No transactions found.</p>}
        {data && data.transactions.length > 0 && (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Description</th>
                  <th>Category</th>
                  <th className="number">Amount</th>
                  <th aria-label="Actions" />
                </tr>
              </thead>
              <tbody>
                {data.transactions.map((t) => (
                  <tr key={t.id}>
                    <td>{t.date}</td>
                    <td>{t.description || "-"}</td>
                    <td><span className="tag">{t.category}</span></td>
                    <td className={`number ${t.type}`}>
                      {t.type === "income" ? "+" : "-"}{money(t.amount)}
                    </td>
                    <td className="actions">
                      <button aria-label={`Edit ${t.description}`} onClick={() => edit(t)}><Pencil size={16} /></button>
                      <button aria-label={`Delete ${t.description}`} onClick={() => remove(t.id)}><Trash2 size={16} /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}