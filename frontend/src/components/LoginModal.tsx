import { useEffect, useRef, useState } from "react";

interface LoginModalProps {
  open: boolean;
  onClose: () => void;
  onLogin: (phone: string) => void;
}

export function LoginModal({ open, onClose, onLogin }: LoginModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [phone, setPhone] = useState("");

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (open && !dlg.open) dlg.showModal();
    if (!open && dlg.open) dlg.close();
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      {...({ closedby: "any" } as Record<string, string>)}
      aria-labelledby="loginModalTitle"
      onClose={onClose}
    >
      <div className="login-modal-body">
        <button className="modal-back" aria-label="Close login" onClick={onClose}>
          ←
        </button>
        <div className="blink-app-badge">
          <span style={{ color: "#111" }}>drink</span>
          <span style={{ color: "#0c831f" }}>it</span>
        </div>
        <h2 id="loginModalTitle" style={{ margin: "0 0 4px", fontSize: 22, fontWeight: 800 }}>
          India&apos;s last minute app
        </h2>
        <p style={{ margin: 0, fontSize: 14, color: "#4b5563" }}>
          Log in or Sign up (21+ Prank Demo)
        </p>

        <div className="phone-input-wrap">
          <span>+91</span>
          <input
            type="tel"
            maxLength={10}
            value={phone}
            placeholder="Enter mobile number"
            onChange={(e) => setPhone(e.target.value)}
          />
        </div>

        <button
          className="continue-btn"
          onClick={() => onLogin(phone.trim() || "9876543210")}
        >
          Continue &amp; Verify 21+
        </button>

        <p style={{ fontSize: 11, color: "#6b7280", marginTop: 14 }}>
          By continuing, you confirm you are 21+ and acknowledge this is a Blinkit-style
          prank/parody demo.
        </p>
      </div>
    </dialog>
  );
}
