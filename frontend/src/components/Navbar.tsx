import { Search, ShoppingCart, ChevronDown } from "lucide-react";
import type { StorefrontETAResponse } from "../types/storefront";

interface NavbarProps {
  eta: StorefrontETAResponse | null;
  postalCode: string;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  onLogoClick: () => void;
  onOpenLocation: () => void;
  onOpenLogin: () => void;
  onOpenCart: () => void;
  loggedInPhone: string | null;
  cartCount: number;
  cartGrandTotalMinor: number;
}

export function Navbar({
  eta,
  postalCode,
  searchQuery,
  onSearchChange,
  onLogoClick,
  onOpenLocation,
  onOpenLogin,
  onOpenCart,
  loggedInPhone,
  cartCount,
  cartGrandTotalMinor,
}: NavbarProps) {
  const etaTitle = eta
    ? eta.serviceable
      ? `Delivery in ${eta.eta_minutes} minutes`
      : "Not serviceable"
    : "Checking ETA...";

  const addrLabel = eta?.dark_store_name
    ? `${eta.dark_store_name}, ${postalCode}`
    : `Postal ${postalCode}`;

  return (
    <header className="navbar">
      <div className="nav-left">
        <button className="logo" onClick={onLogoClick} aria-label="Drinkit Home">
          <span className="y">drink</span>
          <span className="g">it</span>
        </button>
        <div className="nav-divider" />
        <button className="location-btn" onClick={onOpenLocation}>
          <div className="loc-eta">{etaTitle}</div>
          <div className="loc-addr">
            <span>{addrLabel}</span>
            <ChevronDown size={14} />
          </div>
        </button>
      </div>

      <div className="search-wrap">
        <Search size={18} strokeWidth={2.3} />
        <input
          type="text"
          value={searchQuery}
          placeholder='Search "whiskey", "cigars", "oregano"...'
          onChange={(e) => onSearchChange(e.target.value)}
        />
      </div>

      <div className="nav-right">
        <button className="login-btn" onClick={onOpenLogin}>
          {loggedInPhone ? `Account (${loggedInPhone.slice(-4)}) ✓` : "Login"}
        </button>
        <button
          className={`cart-btn ${cartCount > 0 ? "active" : ""}`}
          onClick={onOpenCart}
        >
          <ShoppingCart size={20} />
          <span>
            {cartCount > 0 ? (
              <>
                {cartCount} item{cartCount > 1 ? "s" : ""}
                <br />₹{Math.round(cartGrandTotalMinor / 100)}
              </>
            ) : (
              "My Cart"
            )}
          </span>
        </button>
      </div>
    </header>
  );
}
