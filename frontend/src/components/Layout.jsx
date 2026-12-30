import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BrainCircuit,
  LayoutDashboard,
  LogOut,
  PiggyBank,
  ReceiptText,
  Wallet,
} from "lucide-react";

const links = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/transactions", label: "Transactions", icon: ReceiptText },
  { to: "/budgets", label: "Budgets", icon: PiggyBank },
  { to: "/insights", label: "AI Insights", icon: BrainCircuit },
];

export default function Layout() {
  const navigate = useNavigate();
  const name = localStorage.getItem("name") || "User";

  function logout() {
    localStorage.clear();
    navigate("/login");
  }

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Wallet size={24} />
          </div>
          <div>
            <h2>FinSight AI</h2>
            <span>Personal Finance</span>
          </div>
        </div>

        <nav>
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"} className="menu-item">
              <Icon size={19} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <p className="user-name">{name}</p>
          <button className="menu-item" onClick={logout}>
            <LogOut size={19} />
            <span>Log out</span>
          </button>
        </div>
      </aside>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}