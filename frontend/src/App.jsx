
import { useEffect, useState } from "react";
import axios from "axios";
import {
  Wallet,
  TrendingUp,
  TrendingDown,
  PiggyBank,
  BrainCircuit,
  Activity,
  ArrowUpRight,
  ArrowDownRight,
  CircleDollarSign
} from "lucide-react";

import "./App.css";

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [error, setError] = useState("");

  useEffect(() => {
    axios
      .get("http://127.0.0.1:5000/api/health")
      .then((response) => {
        if (response.data.success) {
          setBackendStatus("Connected");
        }
      })
      .catch(() => {
        setBackendStatus("Disconnected");
        setError("Start the Flask backend to connect the application.");
      });
  }, []);

  return (
    <div className="app-container">

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">
            <Wallet size={25} />
          </div>

          <div>
            <h2>FinSight AI</h2>
            <span>Smart Finance</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="menu-heading">MAIN MENU</p>

          <div className="menu-item active">
            <Activity size={19} />
            Dashboard
          </div>

          <div className="menu-item">
            <Wallet size={19} />
            Transactions
          </div>

          <div className="menu-item">
            <TrendingUp size={19} />
            Analytics
          </div>

          <div className="menu-item">
            <PiggyBank size={19} />
            Budgets
          </div>

          <div className="menu-item">
            <BrainCircuit size={19} />
            AI Predictions
          </div>

        </div>

        <div className="sidebar-bottom">
          <div className="connection-status">
            <span className={`status-dot ${
              backendStatus === "Connected" ? "online" : ""
            }`}></span>

            Backend: {backendStatus}
          </div>
        </div>

      </aside>


      <main className="main-content">

        <header className="topbar">
          <div>
            <h1>Financial Dashboard</h1>
            <p>Monitor your income, expenses and financial health.</p>
          </div>

          <div className="profile">
            <div className="profile-avatar">U</div>

            <div>
              <strong>My Account</strong>
              <span>Personal Finance</span>
            </div>
          </div>
        </header>


        {error && (
          <div className="error-message">
            {error}
          </div>
        )}


        <section className="welcome-section">
          <div>
            <h2>Welcome to FinSight AI 👋</h2>

            <p>
              Your intelligent personal finance management
              and expense prediction platform.
            </p>
          </div>

          <div className="date-label">
            AI-Powered Finance
          </div>
        </section>


        <section className="stats-grid">

          <div className="stat-card">
            <div className="stat-top">
              <span>Total Balance</span>
              <CircleDollarSign size={22} />
            </div>

            <h2>₹45,000</h2>

            <p className="stat-description">
              <ArrowUpRight size={15} />
              Demo data
            </p>
          </div>


          <div className="stat-card">
            <div className="stat-top">
              <span>Monthly Income</span>
              <TrendingUp size={22} />
            </div>

            <h2>₹60,000</h2>

            <p className="stat-description">
              Demo data
            </p>
          </div>


          <div className="stat-card">
            <div className="stat-top">
              <span>Monthly Expenses</span>
              <TrendingDown size={22} />
            </div>

            <h2>₹15,000</h2>

            <p className="stat-description">
              Demo data
            </p>
          </div>


          <div className="stat-card">
            <div className="stat-top">
              <span>Monthly Savings</span>
              <PiggyBank size={22} />
            </div>

            <h2>₹45,000</h2>

            <p className="stat-description">
              Demo data
            </p>
          </div>

        </section>


        <section className="content-grid">

          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>Expense Overview</h3>
                <p>Your monthly spending analysis</p>
              </div>

              <TrendingUp size={22} />
            </div>

            <div className="chart-placeholder">
              <div className="chart-icon">
                <Activity size={35} />
              </div>

              <h3>Expense Analytics</h3>

              <p>
                Interactive monthly expense charts
                will appear here.
              </p>
            </div>
          </div>


          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>AI Expense Prediction</h3>
                <p>Machine learning insights</p>
              </div>

              <BrainCircuit size={23} />
            </div>

            <div className="prediction-content">

              <div className="prediction-icon">
                <BrainCircuit size={30} />
              </div>

              <h3>AI Predictions Coming Soon</h3>

              <p>
                Our machine learning models will analyze
                your historical expenses and estimate
                your future spending.
              </p>

              <span className="prediction-tag">
                Random Forest · Isolation Forest
              </span>

            </div>
          </div>

        </section>


        <section className="panel recent-panel">

          <div className="panel-heading">
            <div>
              <h3>Recent Transactions</h3>
              <p>Your latest financial activities</p>
            </div>

            <Wallet size={22} />
          </div>

          <div className="empty-transactions">
            <CircleDollarSign size={35} />

            <h3>No transactions yet</h3>

            <p>
              Your actual transactions will appear
              here after we implement expense management.
            </p>
          </div>

        </section>

        <footer>
          FinSight AI · Personal Finance Intelligence Platform
        </footer>

      </main>

    </div>
  );
}

export default App;
