import { useEffect, useMemo, useState } from "react";
import { fetchFeeQuote, fetchStorefrontHome } from "./api/client";
import { CartDrawer } from "./components/CartDrawer";
import { CategoryGrid } from "./components/CategoryGrid";
import { CategorySplitView } from "./components/CategorySplitView";
import { HeroAndPromos } from "./components/HeroAndPromos";
import { LocationModal } from "./components/LocationModal";
import { LoginModal } from "./components/LoginModal";
import { Navbar } from "./components/Navbar";
import { ProductCard } from "./components/ProductCard";
import type {
  CartEntry,
  FeeQuote,
  StorefrontHomeResponse,
  StorefrontProductCard,
} from "./types/storefront";

export function App() {
  const [postalCode, setPostalCode] = useState("400001");
  const [storefront, setStorefront] = useState<StorefrontHomeResponse | null>(null);
  const [activeCategorySlug, setActiveCategorySlug] = useState<string | null>(() =>
    new URLSearchParams(window.location.search).get("category")
  );
  const [searchQuery, setSearchQuery] = useState("");
  const [cart, setCart] = useState<Record<string, CartEntry>>({});
  const [feeQuote, setFeeQuote] = useState<FeeQuote | null>(null);
  const [loggedInPhone, setLoggedInPhone] = useState<string | null>(null);

  const [loginOpen, setLoginOpen] = useState(false);
  const [locationOpen, setLocationOpen] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);

  useEffect(() => {
    void fetchStorefrontHome(postalCode).then(setStorefront);
  }, [postalCode]);

  useEffect(() => {
    const onPopState = () => {
      setActiveCategorySlug(new URLSearchParams(window.location.search).get("category"));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const openCategoryInNewTab = (slug: string) => {
    const url = `${window.location.pathname}?category=${encodeURIComponent(slug)}`;
    window.open(url, "_blank", "noopener,noreferrer");
  };

  const selectCategoryInCurrentTab = (slug: string) => {
    setActiveCategorySlug(slug);
    const url = `${window.location.pathname}?category=${encodeURIComponent(slug)}`;
    window.history.pushState({ category: slug }, "", url);
  };

  const goBackHome = () => {
    setActiveCategorySlug(null);
    setSearchQuery("");
    window.history.pushState({}, "", window.location.pathname);
  };

  const allProducts = useMemo(
    () => storefront?.sections.flatMap((s) => s.items) ?? [],
    [storefront]
  );

  const cartEntries = useMemo(() => Object.values(cart), [cart]);
  const cartCount = useMemo(
    () => cartEntries.reduce((sum, e) => sum + e.qty, 0),
    [cartEntries]
  );
  const cartSubtotalMinor = useMemo(
    () => cartEntries.reduce((sum, e) => sum + (e.item.price_minor ?? 0) * e.qty, 0),
    [cartEntries]
  );

  useEffect(() => {
    if (cartSubtotalMinor <= 0) {
      setFeeQuote(null);
      return;
    }
    void fetchFeeQuote(cartSubtotalMinor, postalCode).then(setFeeQuote);
  }, [cartSubtotalMinor, postalCode]);

  const updateQty = (item: StorefrontProductCard, delta: number) => {
    setCart((prev) => {
      const nextQty = (prev[item.variant_id]?.qty ?? 0) + delta;
      if (nextQty <= 0) {
        const copy = { ...prev };
        delete copy[item.variant_id];
        return copy;
      }
      return { ...prev, [item.variant_id]: { item, qty: nextQty } };
    });
  };

  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return null;
    return allProducts.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        (p.brand && p.brand.toLowerCase().includes(q))
    );
  }, [allProducts, searchQuery]);

  const etaMinutes = storefront?.eta.eta_minutes ?? 12;
  const grandTotalMinor = cartSubtotalMinor + (feeQuote?.total_fees_minor ?? 0);

  const handleCheckout = () => {
    if (cartEntries.length === 0) return;
    if (!loggedInPhone) {
      setCartOpen(false);
      setLoginOpen(true);
      return;
    }
    window.alert("Order confirmed! Dark store is packing your items for 12-minute delivery.");
    setCart({});
    setCartOpen(false);
  };

  return (
    <>
      <Navbar
        eta={storefront?.eta ?? null}
        postalCode={postalCode}
        searchQuery={searchQuery}
        onSearchChange={(q) => {
          setSearchQuery(q);
          if (q.trim()) setActiveCategorySlug(null);
        }}
        onLogoClick={goBackHome}
        onOpenLocation={() => setLocationOpen(true)}
        onOpenLogin={() => setLoginOpen(true)}
        onOpenCart={() => setCartOpen(true)}
        loggedInPhone={loggedInPhone}
        cartCount={cartCount}
        cartGrandTotalMinor={grandTotalMinor}
      />

      <main className="container">
        {searchResults ? (
          <section>
            <div className="section-head">
              <h2>Search results for &ldquo;{searchQuery}&rdquo;</h2>
            </div>
            <div className="product-row">
              {searchResults.length > 0 ? (
                searchResults.map((item) => (
                  <ProductCard
                    key={item.variant_id}
                    item={item}
                    etaMinutes={etaMinutes}
                    qty={cart[item.variant_id]?.qty ?? 0}
                    onUpdateQty={updateQty}
                  />
                ))
              ) : (
                <p>No products found.</p>
              )}
            </div>
          </section>
        ) : activeCategorySlug && storefront ? (
          <CategorySplitView
            categories={storefront.categories}
            activeSlug={activeCategorySlug}
            products={allProducts}
            etaMinutes={etaMinutes}
            cart={cart}
            onSelectCategory={selectCategoryInCurrentTab}
            onUpdateQty={updateQty}
            onBackHome={goBackHome}
          />
        ) : (
          <>
            <HeroAndPromos onSelectCategory={openCategoryInNewTab} />

            {storefront && (
              <>
                <CategoryGrid
                  categories={storefront.categories}
                  onSelectCategory={openCategoryInNewTab}
                />

                {storefront.sections.map((sec) => (
                  <section key={sec.key}>
                    <div className="section-head">
                      <h2>{sec.title}</h2>
                      <button
                        className="see-all"
                        onClick={() =>
                          openCategoryInNewTab(
                            sec.key === "smokes_and_cigars"
                              ? "cigarettes-smokes"
                              : sec.key === "hangover_ice_and_mixers"
                                ? "hangover-recovery"
                                : "spirits-whiskey"
                          )
                        }
                      >
                        see all
                      </button>
                    </div>
                    <div className="product-row">
                      {sec.items.slice(0, 6).map((item) => (
                        <ProductCard
                          key={item.variant_id}
                          item={item}
                          etaMinutes={etaMinutes}
                          qty={cart[item.variant_id]?.qty ?? 0}
                          onUpdateQty={updateQty}
                        />
                      ))}
                    </div>
                  </section>
                ))}
              </>
            )}
          </>
        )}
      </main>

      <LoginModal
        open={loginOpen}
        onClose={() => setLoginOpen(false)}
        onLogin={(phone) => {
          setLoggedInPhone(phone);
          setLoginOpen(false);
        }}
      />

      <LocationModal
        open={locationOpen}
        currentPostal={postalCode}
        onClose={() => setLocationOpen(false)}
        onSelectPostal={(code) => {
          setPostalCode(code);
          setLocationOpen(false);
        }}
      />

      <CartDrawer
        open={cartOpen}
        etaLabel={storefront?.eta.eta_label ?? "Delivery in 12 minutes"}
        entries={cartEntries}
        quote={feeQuote}
        onClose={() => setCartOpen(false)}
        onUpdateQty={updateQty}
        onCheckout={handleCheckout}
      />
    </>
  );
}
