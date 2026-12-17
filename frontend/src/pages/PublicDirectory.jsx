
import { useEffect, useMemo, useState } from "react";
import { getPublicOperators } from "../services/directoryService";
import BusinessCard from "../components/BusinessCard";

const ITEMS_PER_PAGE = 9;

function PublicDirectory() {
  const [businesses, setBusinesses] = useState([]);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadBusinesses() {
      try {
        setLoading(true);
        setError("");

        const data = await getPublicOperators();

        if (!cancelled) {
          setBusinesses(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Something went wrong.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadBusinesses();

    return () => {
      cancelled = true;
    };
  }, []);

  const filteredBusinesses = useMemo(() => {
    const keyword = search.trim().toLowerCase();

    if (!keyword) return businesses;

    return businesses.filter((business) => {
      return [
        business.business_name,
        business.operator_name,
        business.business_location,
        business.public_description,
      ]
        .filter(Boolean)
        .some((value) => value.toLowerCase().includes(keyword));
    });
  }, [businesses, search]);

  const totalPages = Math.ceil(
    filteredBusinesses.length / ITEMS_PER_PAGE
  );

  const currentBusinesses = filteredBusinesses.slice(
    (page - 1) * ITEMS_PER_PAGE,
    page * ITEMS_PER_PAGE
  );

  function handleSearch(value) {
    setSearch(value);
    setPage(1);
  }

  return (
    <div className="directory-page">
      <header className="directory-navbar">
        <a href="/" className="brand">
          <span className="brand-icon">C</span>
          <span>Champarentalroom</span>
        </a>

        <a href="#directory" className="navbar-link">
          Find a rental business
        </a>
      </header>

      <main>
        <section className="directory-hero">
          <div className="hero-content">
            <span className="hero-label">BUSINESS DIRECTORY</span>

            <h1>
              Find the right rental
              <br />
              business for you.
            </h1>

            <p>
              Discover rental businesses and connect directly
              with their operators.
            </p>

            <div className="directory-search">
              <span className="search-icon">⌕</span>

              <input
                type="search"
                placeholder="Search business, location..."
                value={search}
                onChange={(event) => handleSearch(event.target.value)}
                aria-label="Search rental businesses"
              />

              {search && (
                <button
                  type="button"
                  className="clear-search"
                  onClick={() => handleSearch("")}
                  aria-label="Clear search"
                >
                  ×
                </button>
              )}
            </div>
          </div>

          <div className="hero-decoration">
            <div className="decoration-circle">
              <span>⌂</span>
            </div>
          </div>
        </section>

        <section className="directory-content" id="directory">
          <div className="section-heading">
            <div>
              <span className="section-label">EXPLORE</span>
              <h2>Rental Businesses</h2>
              <p>Browse verified businesses in our directory.</p>
            </div>

            {!loading && !error && (
              <span className="business-count">
                {filteredBusinesses.length} businesses
              </span>
            )}
          </div>

          {loading && (
            <div className="directory-message">
              <div className="loading-spinner"></div>
              <p>Loading rental businesses...</p>
            </div>
          )}

          {!loading && error && (
            <div className="directory-error">
              <h3>Unable to load directory</h3>
              <p>{error}</p>
              <button
                type="button"
                onClick={() => window.location.reload()}
              >
                Try again
              </button>
            </div>
          )}

          {!loading && !error && filteredBusinesses.length === 0 && (
            <div className="directory-message empty-state">
              <span className="empty-icon">⌕</span>
              <h3>No businesses found</h3>
              <p>
                {businesses.length === 0
                  ? "There are currently no approved rental businesses."
                  : "Try searching with another business name or location."}
              </p>
              {search && (
                <button
                  type="button"
                  onClick={() => handleSearch("")}
                >
                  Clear search
                </button>
              )}
            </div>
          )}

          {!loading && !error && currentBusinesses.length > 0 && (
            <>
              <div className="business-grid">
                {currentBusinesses.map((business) => (
                  <BusinessCard
                    key={business.id}
                    business={business}
                  />
                ))}
              </div>

              {totalPages > 1 && (
                <nav className="pagination" aria-label="Directory pages">
                  <button
                    type="button"
                    disabled={page === 1}
                    onClick={() => setPage((current) => current - 1)}
                  >
                    Previous
                  </button>

                  {Array.from(
                    { length: totalPages },
                    (_, index) => index + 1
                  ).map((number) => (
                    <button
                      type="button"
                      key={number}
                      className={page === number ? "active" : ""}
                      onClick={() => setPage(number)}
                      aria-current={page === number ? "page" : undefined}
                    >
                      {number}
                    </button>
                  ))}

                  <button
                    type="button"
                    disabled={page === totalPages}
                    onClick={() => setPage((current) => current + 1)}
                  >
                    Next
                  </button>
                </nav>
              )}
            </>
          )}
        </section>
      </main>

      <footer className="directory-footer">
        <strong>Champarentalroom</strong>
        <span>Connecting people with rental businesses.</span>
        <span>© {new Date().getFullYear()} Champarentalroom</span>
      </footer>
    </div>
  );
}

export default PublicDirectory;
