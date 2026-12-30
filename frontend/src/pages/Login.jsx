import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Wallet } from "lucide-react";
import api, { errorText } from "../api";

export default function Login() {
  const navigate = useNavigate();
  const [isNew, setIsNew] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (localStorage.getItem("token")) return <Navigate to="/" replace />;

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(isNew ? "/auth/register" : "/auth/login", form);
      localStorage.setItem("token", data.token);
      localStorage.setItem("name", data.user.name);
      navigate("/");
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <form className="panel login-card" onSubmit={submit}>
        <div className="login-brand">
          <div className="brand-icon">
            <Wallet size={24} />
          </div>
          <h1>FinSight AI</h1>
        </div>
        <p className="muted">
          {isNew ? "Create your account" : "Log in to see your finances"}
        </p>

        {error && <div className="error-message" role="alert">{error}</div>}

        {isNew && (
          <label>
            Name
            <input name="name" value={form.name} onChange={change} autoComplete="name" required />
          </label>
        )}
        <label>
          Email
          <input name="email" type="email" value={form.email} onChange={change} autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            minLength={isNew ? 8 : undefined}
            value={form.password}
            onChange={change}
            autoComplete={isNew ? "new-password" : "current-password"}
            required
          />
        </label>

        <button className="button" disabled={busy}>
          {busy ? "Please wait..." : isNew ? "Create account" : "Log in"}
        </button>
        <button
          type="button"
          className="link-button"
          onClick={() => {
            setIsNew(!isNew);
            setError("");
          }}
        >
          {isNew ? "I already have an account" : "Create a new account"}
        </button>
      </form>
    </div>
  );
}