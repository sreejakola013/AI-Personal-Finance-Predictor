import { Link } from "react-router-dom";
import { ArrowDownCircle, ArrowUpCircle, PiggyBank, Wallet } from "lucide-react";
import { money } from "../api";
import { CategoryChart, TrendChart } from "../components/charts";
import useApi from "../useApi";

export default function Dashboard() {
  const { data, error } = useApi("/analytics/summary");

  if (error) return <div className="error-message">{error}</div>;
  if (!data) return <p className="muted">Loading...</p>;

  const cards = [
    { label: "Total balance", value: data.balance, icon: Wallet, note: "All time" },
    { label: "Income", value: data.income, icon: ArrowUpCircle, note: data.month },
    { label: "Expenses", value: data.expenses, icon: ArrowDownCircle, note: data.month },
    { label: "Savings", value: data.savings, icon: PiggyBank, note: data.month },
  ];
  const isEmpty = data.trend.every((t) => t.income === 0 && t.expenses === 0);

  return (
    <>
      <header className="topbar">
        <h1>Dashboard</h1>
        <p className="muted">Your money in {data.month}</p>
      </header>

      <section className="stats-grid">
        {cards.map(({ label, value, icon: Icon, note }) => (
          <div className="stat-card" key={label}>
            <div className="stat-top">
              <span>{label}</span>
              <Icon size={20} />
            </div>
            <h2>{money(value)}</h2>
            <p className="muted">{note}</p>
          </div>
        ))}
      </section>

      {isEmpty ? (
        <section className="panel empty">
          <h3>No transactions yet</h3>
          <p className="muted">Add your first one, or import a CSV file.</p>
          <Link className="button" to="/transactions">Go to transactions</Link>
        </section>
      ) : (
        <section className="content-grid">
          <div className="panel">
            <h3>Income and expenses</h3>
            <p className="muted">Last six months</p>
            <TrendChart trend={data.trend} />
          </div>
          <div className="panel">
            <h3>Spending by category</h3>
            <p className="muted">{data.month}</p>
            {data.by_category.length ? (
              <CategoryChart items={data.by_category} label="Spending by category" />
            ) : (
              <p className="muted">No expenses this month.</p>
            )}
          </div>
        </section>
      )}
    </>
  );
}