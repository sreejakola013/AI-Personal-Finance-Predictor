import { useState } from "react";
import { CircleCheck, Info, TriangleAlert } from "lucide-react";
import api, { errorText, money } from "../api";
import { CategoryChart } from "../components/charts";
import useApi from "../useApi";

const icons = { good: CircleCheck, warning: TriangleAlert, info: Info };

export default function Insights() {
  const { data, error } = useApi("/ai/report");
  const [budgetMessage, setBudgetMessage] = useState("");

  if (error) return <div className="error-message">{error}</div>;
  if (!data) return <p className="muted">Analysing your spending...</p>;

  const { prediction, anomalies, patterns, insights, suggested_budgets, model } = data;

  async function applyBudgets() {
    try {
      await Promise.all(
        suggested_budgets.map((b) => api.put(`/budgets/${b.category}`, { limit: b.limit })),
      );
      setBudgetMessage("Saved. See the Budgets page.");
    } catch (err) {
      setBudgetMessage(errorText(err));
    }
  }

  return (
    <>
      <header className="topbar">
        <h1>AI Insights</h1>
        <p className="muted">Estimates from your own spending history. Not financial advice.</p>
      </header>

      <section className="panel">
        <h3>Expense prediction</h3>
        {prediction ? (
          <>
            <div className="prediction-totals">
              <div>
                <p className="muted">{prediction.next_month}, predicted</p>
                <h2>{money(prediction.next_month_total)}</h2>
              </div>
              <div>
                <p className="muted">{prediction.this_month}, predicted for the full month</p>
                <h2>{money(prediction.this_month_total)}</h2>
                <p className="muted">{money(prediction.spent_so_far)} spent so far</p>
              </div>
            </div>
            <CategoryChart
              items={prediction.categories.map((c) => ({ category: c.category, amount: c.next_month }))}
              label={`Predicted spending in ${prediction.next_month}`}
            />
          </>
        ) : (
          <p className="muted">
            Needs expenses from at least three full months. Add older transactions or import a CSV.
          </p>
        )}
      </section>

      <section className="content-grid even">
        <div className="panel">
          <h3>What stands out</h3>
          {insights.length === 0 && <p className="muted">Nothing yet. Add more transactions.</p>}
          <ul className="insights">
            {insights.map(({ kind, text }) => {
              const Icon = icons[kind];
              return (
                <li key={text} className={kind}>
                  <Icon size={19} />
                  <span>{text}</span>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="panel">
          <h3>Unusual expenses</h3>
          {anomalies === null && <p className="muted">Needs at least 20 expenses.</p>}
          {anomalies?.length === 0 && <p className="muted">No unusual expenses found.</p>}
          {anomalies?.map((a) => (
            <div className="anomaly" key={a.id}>
              <div className="row">
                <strong>{a.description || a.category}</strong>
                <strong>{money(a.amount)}</strong>
              </div>
              <p className="muted">
                {a.date}, {a.category}. {a.times} times your usual {money(a.usual)}.
              </p>
            </div>
          ))}
        </div>
      </section>

      <section className="content-grid even">
        <div className="panel">
          <h3>Weekly spending pattern</h3>
          {patterns ? (
            <table>
              <thead>
                <tr>
                  <th>Level</th>
                  <th className="number">Weeks</th>
                  <th className="number">Average spent</th>
                  <th className="number">Purchases</th>
                </tr>
              </thead>
              <tbody>
                {patterns.map((p) => (
                  <tr key={p.level}>
                    <td>{p.level}</td>
                    <td className="number">{p.weeks}</td>
                    <td className="number">{money(p.average)}</td>
                    <td className="number">{p.purchases}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="muted">Needs at least six weeks of expenses.</p>
          )}
        </div>

        <div className="panel">
          <h3>Suggested budgets</h3>
          {suggested_budgets.length === 0 ? (
            <p className="muted">Needs at least one full month of expenses.</p>
          ) : (
            <>
              <div className="tags">
                {suggested_budgets.map((b) => (
                  <span className="tag" key={b.category}>{b.category} {money(b.limit)}</span>
                ))}
              </div>
              <button className="button secondary" onClick={applyBudgets}>Use these budgets</button>
              {budgetMessage && <p className="muted" role="status">{budgetMessage}</p>}
            </>
          )}
        </div>
      </section>

      <section className="panel">
        <h3>Model comparison</h3>
        <p className="muted">
          Tested on {model.test_rows.toLocaleString("en-IN")} synthetic monthly records from users
          the models never saw. In use: {model.best_model}. Lower is better.
        </p>
        <table>
          <thead>
            <tr>
              <th>Model</th>
              <th className="number">MAE</th>
              <th className="number">RMSE</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(model.scores).map(([name, s]) => (
              <tr key={name}>
                <td>{name}</td>
                <td className="number">{money(s.MAE)}</td>
                <td className="number">{money(s.RMSE)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}