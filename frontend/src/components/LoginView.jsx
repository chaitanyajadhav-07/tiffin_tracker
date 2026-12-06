import { useState } from "react";
import { Download, UtensilsCrossed } from "lucide-react";
import { api, setToken } from "../api";

export default function LoginView({ onLoggedIn, installPrompt, onInstall, isInstalled }) {
  const [email, setEmail] = useState("mom@tiffintrack.local");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showInstallTip, setShowInstallTip] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.login(email, password);
      setToken(res.token);
      const user = await api.me();
      onLoggedIn(user);
    } catch (err) {
      setError(err.message || "Could not log in");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="brand-mark">
          <span className="brand-icon">
            <UtensilsCrossed size={20} />
          </span>
          <span>TiffinTrack</span>
        </div>
        <p className="auth-sub">Sign in to manage daily tiffin deliveries, monthly bills, and payments.</p>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="login-email">Email</label>
            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoFocus
            />
          </div>
          <div className="form-group">
            <label htmlFor="login-password">Password</label>
            <input
              id="login-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
            />
          </div>
          <button className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        {!isInstalled && (
          <div style={{ marginTop: 12 }}>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ width: "100%" }}
              onClick={() => {
                if (installPrompt) onInstall();
                else setShowInstallTip((v) => !v);
              }}
            >
              <Download size={15} /> Install TiffinTrack App
            </button>
            {showInstallTip && !installPrompt && (
              <div className="muted" style={{ fontSize: "0.8rem", marginTop: 8, lineHeight: 1.4 }}>
                On <strong>Android Chrome</strong>: tap <strong>⋮ Menu -&gt; Install app</strong>. On{" "}
                <strong>iPhone Safari</strong>: tap <strong>Share -&gt; Add to Home Screen</strong>.
              </div>
            )}
          </div>
        )}

        <div className="demo-hint">
          <div>
            <strong>Default login:</strong> mom@tiffintrack.local / <code>tiffin123</code>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              setEmail("mom@tiffintrack.local");
              setPassword("tiffin123");
            }}
          >
            Fill
          </button>
        </div>
      </div>
    </div>
  );
}
