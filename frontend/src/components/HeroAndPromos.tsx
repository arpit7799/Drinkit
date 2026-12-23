interface HeroAndPromosProps {
  onSelectCategory: (slug: string) => void;
}

export function HeroAndPromos({ onSelectCategory }: HeroAndPromosProps) {
  return (
    <>
      <section className="hero-banner">
        <img
          src="/static/images/hero_banner.jpg"
          alt="Chilled spirits, mixers, and party snacks"
          fetchPriority="high"
        />
        <div className="hero-scrim" />
        <div className="hero-content">
          <h1>Stock up on party essentials</h1>
          <p>
            Get chilled whisky, daru, cigarettes, cigars, hangover relief &amp; ice bags in minutes
          </p>
          <button
            className="hero-cta"
            onClick={() => onSelectCategory("spirits-whiskey")}
          >
            Shop Now
          </button>
        </div>
      </section>

      <section className="promo-row">
        <div
          className="promo-card"
          style={{ background: "#00a896", color: "#fff" }}
          onClick={() => onSelectCategory("spirits-whiskey")}
        >
          <div>
            <h3>Whisky &amp; Daru at your door!</h3>
            <p>21+ chilled Scotch, Single Malts, Bourbon &amp; Rum</p>
            <button
              className="promo-cta"
              style={{ background: "#fff", color: "#111" }}
            >
              Order Now
            </button>
          </div>
          <img
            className="promo-img"
            src="/static/images/prod_whiskey.jpg"
            alt="Whisky"
          />
        </div>

        <div
          className="promo-card"
          style={{ background: "#ffc629", color: "#1c1c1c" }}
          onClick={() => onSelectCategory("cigarettes-smokes")}
        >
          <div>
            <h3>Cigarettes, Cigars &amp; Rolling</h3>
            <p>18+ classic packs, Cuban cigars &amp; rolling papers</p>
            <button
              className="promo-cta"
              style={{ background: "#1f2937", color: "#fff" }}
            >
              Order Now
            </button>
          </div>
          <img
            className="promo-img"
            src="/static/images/prod_cigar.jpg"
            alt="Cigars"
          />
        </div>

        <div
          className="promo-card"
          style={{ background: "#c5d8e8", color: "#1c1c1c" }}
          onClick={() => onSelectCategory("hangover-recovery")}
        >
          <div>
            <h3>Hangover Relief &amp; Ice Bags</h3>
            <p>PartySmart, ORS shots, 2kg ice bags &amp; mixers</p>
            <button
              className="promo-cta"
              style={{ background: "#1f2937", color: "#fff" }}
            >
              Order Now
            </button>
          </div>
          <img
            className="promo-img"
            src="/static/images/prod_hangover.svg"
            alt="Hangover Relief"
          />
        </div>
      </section>
    </>
  );
}
