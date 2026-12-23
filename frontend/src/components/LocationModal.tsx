import { useEffect, useRef, useState } from "react";

interface LocationModalProps {
  open: boolean;
  currentPostal: string;
  onClose: () => void;
  onSelectPostal: (postal: string) => void;
}

export function LocationModal({
  open,
  currentPostal,
  onClose,
  onSelectPostal,
}: LocationModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [customPostal, setCustomPostal] = useState(currentPostal);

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
      aria-labelledby="locModalTitle"
      onClose={onClose}
    >
      <div className="login-modal-body" style={{ textAlign: "left" }}>
        <button
          className="modal-back"
          style={{ left: "auto", right: 18 }}
          aria-label="Close location picker"
          onClick={onClose}
        >
          ✕
        </button>
        <h3 id="locModalTitle" style={{ margin: "0 0 12px" }}>
          Change Location
        </h3>
        <p style={{ fontSize: 13, color: "#666", margin: "0 0 12px" }}>
          Select a serviceable dark-store postal code:
        </p>
        <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <button
            className="add-btn"
            style={{ padding: "0 12px" }}
            onClick={() => onSelectPostal("400001")}
          >
            400001 (Mumbai Central)
          </button>
          <button
            className="add-btn"
            style={{ padding: "0 12px" }}
            onClick={() => onSelectPostal("400050")}
          >
            400050 (Bandra)
          </button>
        </div>

        <div className="phone-input-wrap" style={{ margin: "8px 0" }}>
          <input
            type="text"
            value={customPostal}
            placeholder="Enter postal code"
            onChange={(e) => setCustomPostal(e.target.value)}
          />
        </div>
        <button
          className="continue-btn"
          onClick={() => onSelectPostal(customPostal.trim() || "400001")}
        >
          Update Delivery Location
        </button>
      </div>
    </dialog>
  );
}
