import { useEffect, useState } from "react";
import {
  CalendarDays,
  CreditCard,
  Download,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Receipt,
  Share2,
  Users,
  UtensilsCrossed,
} from "lucide-react";
import { api, getToken, setToken } from "./api";
import BillingView from "./components/BillingView";
import ChangePasswordModal from "./components/ChangePasswordModal";
import CustomersView from "./components/CustomersView";
import DailyEntryView from "./components/DailyEntryView";
import DashboardView from "./components/DashboardView";
import LoginView from "./components/LoginView";
import PaymentModal from "./components/PaymentModal";
import PaymentsView from "./components/PaymentsView";
import ShareModal from "./components/ShareModal";

const TABS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "daily", label: "Daily Entry", icon: CalendarDays },
  { id: "customers", label: "Customers", icon: Users },
  { id: "billing", label: "Monthly Bills", icon: Receipt },
  { id: "payments", label: "Payments", icon: CreditCard },
];

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [tab, setTab] = useState("overview");
  const [customers, setCustomers] = useState([]);
  const [paymentModal, setPaymentModal] = useState(null);
  const [showPasswordModal, setShowPasswordModal] = useState(false);
  const [showShareModal, setShowShareModal] = useState(false);
  const [installPrompt, setInstallPrompt] = useState(null);
  const [isInstalled, setIsInstalled] = useState(() =>
    window.matchMedia?.("(display-mode: standalone)").matches || Boolean(window.navigator.standalone)
  );
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [toast, setToast] = useState(null);

  function notify(message, isError = false) {
    setToast({ message, isError });
    window.clearTimeout(window.__ttToastTimer);
    window.__ttToastTimer = window.setTimeout(() => setToast(null), 3500);
  }

  async function loadCustomers() {
    try {
      const list = await api.listCustomers();
      setCustomers(list);
    } catch {
      // handled globally if 401
    }
  }

  useEffect(() => {
    const onUnauth = () => setUser(null);
    const onBeforeInstall = (e) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    const onInstalled = () => {
      setInstallPrompt(null);
      setIsInstalled(true);
      notify("TiffinTrack app installed!");
    };

    window.addEventListener("tiffintrack:unauthorized", onUnauth);
    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("tiffintrack:unauthorized", onUnauth);
      window.removeEventListener("beforeinstallprompt", onBeforeInstall);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setCheckingAuth(false);
      return;
    }
    api
      .me()
      .then((u) => {
        setUser(u);
        loadCustomers();
      })
      .catch(() => setToken(null))
      .finally(() => setCheckingAuth(false));
  }, []);

  async function handleInstallClick() {
    if (!installPrompt) {
      setShowShareModal(true);
      return;
    }
    installPrompt.prompt();
    const { outcome } = await installPrompt.userChoice;
    if (outcome === "accepted") {
      setInstallPrompt(null);
    }
  }

  function handleLoggedIn(u) {
    setUser(u);
    loadCustomers();
  }

  function handleLogout() {
    setToken(null);
    setUser(null);
  }

  function openRecordPayment(prefill = {}) {
    if (customers.length === 0) {
      notify("Add a customer before recording a payment", true);
      setTab("customers");
      return;
    }
    setPaymentModal(prefill);
  }

  if (checkingAuth) {
    return (
      <div className="auth-page">
        <div className="card">Loading TiffinTrack...</div>
      </div>
    );
  }

  if (!user) {
    return (
      <LoginView
        onLoggedIn={handleLoggedIn}
        installPrompt={installPrompt}
        onInstall={handleInstallClick}
        isInstalled={isInstalled}
      />
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-mark">
            <span className="brand-icon">
              <UtensilsCrossed size={20} />
            </span>
            <span>TiffinTrack</span>
          </div>

          <div className="toolbar">
            <span className="muted" style={{ fontSize: "0.88rem" }}>
              Signed in as <strong>{user.name}</strong>
            </span>
            {!isInstalled && (
              <button className="btn btn-primary btn-sm" onClick={handleInstallClick}>
                <Download size={14} /> Install App
              </button>
            )}
            <button className="btn btn-secondary btn-sm" onClick={() => setShowShareModal(true)}>
              <Share2 size={14} /> Share
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => setShowPasswordModal(true)}>
              <KeyRound size={14} /> Password
            </button>
            <button className="btn btn-secondary btn-sm" onClick={handleLogout}>
              <LogOut size={14} /> Logout
            </button>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Primary navigation">
          {TABS.map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                className={`nav-tab ${tab === t.id ? "active" : ""}`}
                onClick={() => setTab(t.id)}
              >
                <Icon size={16} />
                {t.label}
              </button>
            );
          })}
        </nav>
      </header>

      <main className="main-content">
        {tab === "overview" && (
          <DashboardView
            onNavigate={setTab}
            onRecordPayment={openRecordPayment}
            notify={notify}
          />
        )}
        {tab === "daily" && <DailyEntryView notify={notify} onNavigate={setTab} />}
        {tab === "customers" && (
          <CustomersView notify={notify} onCustomersChanged={loadCustomers} />
        )}
        {tab === "billing" && (
          <BillingView
            onRecordPayment={openRecordPayment}
            notify={notify}
            refreshSignal={refreshSignal}
          />
        )}
        {tab === "payments" && (
          <PaymentsView
            customers={customers}
            onRecordPayment={openRecordPayment}
            onEditPayment={(p) => setPaymentModal(p)}
            notify={notify}
            refreshSignal={refreshSignal}
            onChanged={() => setRefreshSignal((n) => n + 1)}
          />
        )}
      </main>

      {paymentModal !== null && (
        <PaymentModal
          customers={customers}
          initial={paymentModal}
          onClose={() => setPaymentModal(null)}
          onSaved={() => setRefreshSignal((n) => n + 1)}
          notify={notify}
        />
      )}

      {showPasswordModal && (
        <ChangePasswordModal onClose={() => setShowPasswordModal(false)} notify={notify} />
      )}

      {showShareModal && (
        <ShareModal
          onClose={() => setShowShareModal(false)}
          installPrompt={installPrompt}
          onInstall={handleInstallClick}
          isInstalled={isInstalled}
          notify={notify}
        />
      )}

      {toast && <div className={`toast ${toast.isError ? "error" : ""}`}>{toast.message}</div>}
    </div>
  );
}
