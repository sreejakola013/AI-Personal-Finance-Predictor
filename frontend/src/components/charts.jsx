import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import { Bar } from "react-chartjs-2";
import { money } from "../api";

ChartJS.register(BarElement, CategoryScale, LinearScale, Legend, Tooltip);

const BLUE = "#257de0";
const ORANGE = "#f47230";
const barStyle = { borderRadius: 4, maxBarThickness: 26 };
const moneyTicks = { callback: (value) => money(value), maxTicksLimit: 6 };
const grid = { color: "#e5eaf2" };

export function TrendChart({ trend }) {
  return (
    <div className="chart-box">
      <Bar
        role="img"
        aria-label="Income and expenses for the last six months"
        data={{
          labels: trend.map((t) => t.month),
          datasets: [
            { label: "Income", data: trend.map((t) => t.income), backgroundColor: BLUE, ...barStyle },
            { label: "Expenses", data: trend.map((t) => t.expenses), backgroundColor: ORANGE, ...barStyle },
          ],
        }}
        options={{
          maintainAspectRatio: false,
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: { position: "bottom" },
            tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${money(c.raw)}` } },
          },
          scales: { x: { grid: { display: false } }, y: { ticks: moneyTicks, grid } },
        }}
      />
    </div>
  );
}

// items: [{ category, amount }]
export function CategoryChart({ items, label }) {
  return (
    <div className="chart-box" style={{ height: 60 + items.length * 32 }}>
      <Bar
        role="img"
        aria-label={label}
        data={{
          labels: items.map((i) => i.category),
          datasets: [{ label, data: items.map((i) => i.amount), backgroundColor: BLUE, ...barStyle }],
        }}
        options={{
          indexAxis: "y",
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (c) => money(c.raw) } },
          },
          scales: { x: { ticks: moneyTicks, grid }, y: { grid: { display: false } } },
        }}
      />
    </div>
  );
}