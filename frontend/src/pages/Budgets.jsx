import { useState } from "react";
import { Trash2 } from "lucide-react";
import api, { errorText, money } from "../api";
import { EXPENSE_CATEGORIES } from "../constants";
import useApi from "../useApi";

const statusText = { ok: "On track", near: "Almost used", over: "Over budget" };

export default function Budgets() {
  const { data, error, reload } = useApi("/budgets");
  const [category, setCategory] = useState("Food");
  const [limit, setLimit] = useState("");
  const [saveError, setSaveError] = useState("");
const [saved, setSaved] = useState("");

   async function run(request, text = "") {
    try {
      await request();
      setSaveError("");
      setSaved(text);
      setLimit("");
      reload();
    } catch (err) {
      setSaved("");
      setSaveError(errorText(err));
    }
  }

  function save(e) {
    e.preventDefault();
    run(() => api.put(`/budgets/${category}`, { limit }), `${category} budget saved: ${money(limit)} a month.`);
  }

  function save(e) {
    e.preventDefault();
    run(() => api.put(`/budgets/${category}`, { limit }));
  }

  return (
    <>
      <header className="topbar">
        <h1>Budgets</h1>
        <p className="muted">Set a monthly limit for each category</p>
      </header>

      {(error || saveError) && <div className="error-message">{error || saveError}</div>}
            {saved && <div className="success-message" role="status">{saved}</div>}

      <form className="panel form-grid" onSubmit={save}>
        <label>
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {EXPENSE_CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <label>
          Monthly limit (₹)
          <input type="number" min="1" step="0.01" value={limit} onChange={(e) => setLimit(e.target.value)} required />
        </label>
        <div className="form-actions">
          <button className="button">Save budget</button>
        </div>
      </form>

      <section className="panel">
        <h3>This month</h3>
        {data && data.budgets.length === 0 && <p className="muted">No budgets yet.</p>}
        {data?.budgets.map((b) => (
          <div className="budget" key={b.category}>
            <div className="row">
              <strong>{b.category}</strong>
              <span className={`status ${b.status}`}>{statusText[b.status]}</span>
              <button aria-label={`Delete ${b.category} budget`} onClick={() => run(() => api.delete(`/budgets/${b.category}`))}>
                <Trash2 size={16} />
              </button>
            </div>
            <div className="progress">
              <div className={b.status} style={{ width: `${Math.min(b.percent, 100)}%` }} />
            </div>
            <p className="muted">
              {money(b.spent)} of {money(b.limit)} used ({b.percent}%)
            </p>
          </div>
        ))}
      </section>
    </>
  );
}