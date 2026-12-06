import { useState } from "react";
import { Check, Copy, ExternalLink, Smartphone, X } from "lucide-react";

export default function ShareModal({ onClose, installPrompt, onInstall, isInstalled, notify }) {
  const [url, setUrl] = useState(() => window.location.origin);
  const [copied, setCopied] = useState(false);

  const isLocal = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(url);
  const shareText = `Hi Mom! Open TiffinTrack using this link:\n${url}\n\nLogin:\nEmail: mom@tiffintrack.local\nPassword: tiffin123\n\nTip: Tap "Install App" (or browser menu -> Add to Home Screen) so it works like a phone app!`;
  const whatsappUrl = `https://wa.me/?text=${encodeURIComponent(shareText)}`;

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      notify("Link copied to clipboard");
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      notify("Could not copy automatically — please copy the link from the box", true);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>Share & Install TiffinTrack</h3>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        <div style={{ display: "grid", gap: 14 }}>
          {isLocal && (
            <div
              style={{
                background: "var(--amber-soft)",
                color: "var(--amber)",
                padding: "10px 12px",
                borderRadius: 8,
                fontSize: "0.85rem",
              }}
            >
              You are currently viewing <code>{url}</code> (which only works on this computer). Use the public{" "}
              <strong>HTTPS share link</strong> (from Cloudflare Tunnel or Railway) so Mom can open it on her phone and install it.
            </div>
          )}

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="share-url">App Link to Share with Mom</label>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                id="share-url"
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
              />
              <button type="button" className="btn btn-secondary" onClick={handleCopy}>
                {copied ? <Check size={16} /> : <Copy size={16} />}
                {copied ? "Copied" : "Copy"}
              </button>
            </div>
          </div>

          <div className="toolbar">
            <a
              href={whatsappUrl}
              target="_blank"
              rel="noreferrer"
              className="btn btn-primary"
              style={{ textDecoration: "none" }}
            >
              <ExternalLink size={15} /> Share on WhatsApp
            </a>
            {installPrompt && !isInstalled && (
              <button type="button" className="btn btn-secondary" onClick={onInstall}>
                <Smartphone size={15} /> Install on This Device
              </button>
            )}
          </div>

          <div className="card" style={{ background: "var(--surface-alt)", padding: 14 }}>
            <strong style={{ display: "block", marginBottom: 8, fontSize: "0.92rem" }}>
              How Mom installs it as an app on her phone:
            </strong>
            <div style={{ display: "grid", gap: 8, fontSize: "0.86rem" }}>
              <div>
                <strong>Android (Chrome):</strong> Open the link -&gt; tap the <strong>Install App</strong> button on the screen (or tap <strong>⋮ Menu -&gt; Install app / Add to Home screen</strong>).
              </div>
              <div>
                <strong>iPhone / iPad (Safari):</strong> Open the link in Safari -&gt; tap the <strong>Share</strong> icon (square with arrow) -&gt; tap <strong>Add to Home Screen</strong>.
              </div>
              <div className="muted">
                Default login: <code>mom@tiffintrack.local</code> / <code>tiffin123</code> (stays signed in for 30 days).
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
