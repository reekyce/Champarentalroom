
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

    // =========================================
    // LOAD PUBLIC BUSINESSES
    // =========================================

    useEffect(() => {
        let cancelled = false;

        async function loadBusinesses() {
            try {
                setLoading(true);
                setError("");

                const data = await getPublicOperators();

                if (!cancelled) {
                    setBusinesses(
                        Array.isArray(data) ? data : []
                    );
                }
            } catch (err) {
                if (!cancelled) {
                    setError(
                        err.message || "Something went wrong."
                    );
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

    // =========================================
    // SEARCH BUSINESSES
    // =========================================

    const filteredBusinesses = useMemo(() => {
        const keyword = search.trim().toLowerCase();

        if (!keyword) {
            return businesses;
        }

        return businesses.filter((business) => {
            const searchableFields = [
                business.business_name,
                business.operator_name,
                business.business_location,
                business.public_description,
            ];

            return searchableFields
                .filter(
                    (value) => typeof value === "string" && value.trim()
                )
                .some((value) =>
                    value.toLowerCase().includes(keyword)
                );
        });
    }, [businesses, search]);

    // =========================================
    // PAGINATION
    // =========================================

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

    // =========================================
    // RENDER
    // =========================================

    return (
        <div className="directory-page">

            {/* ================================= */}
            {/* NAVBAR */}
            {/* ================================= */}

            <header className="directory-navbar">

                <a
                    href="https://champaroom.onrender.com/"
                    className="brand"
                    aria-label="Champaroom Home"
                >
                    <img
                        src="/images/logo_corner_radius.png"
                        alt="Champaroom Logo"
                        className="brand-icon"
                    />

                    <span>Champarentalroom</span>
                </a>

                <a
                    href="#directory"
                    className="navbar-link"
                >
                    Find a rental business
                </a>

            </header>

            <main>

                {/* ================================= */}
                {/* HERO SECTION */}
                {/* ================================= */}

                <section className="directory-hero">

                    <div className="hero-content">

                        <span className="hero-label">
                            BUSINESS DIRECTORY
                        </span>

                        <h1>
                            Find the right rental
                            <br />
                            business for you.
                        </h1>

                        <p>
                            Discover rental businesses and connect
                            directly with their operators.
                        </p>

                        {/* SEARCH */}

                        <div className="directory-search">

                            <span
                                className="search-icon"
                                aria-hidden="true"
                            >
                                ⌕
                            </span>

                            <input
                                type="search"
                                placeholder="Search business, location..."
                                value={search}
                                onChange={(event) =>
                                    handleSearch(event.target.value)
                                }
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

                    {/* HERO DECORATION */}

                    <div className="hero-decoration">
                        <div className="decoration-circle">
                            <span>⌂</span>
                        </div>
                    </div>

                </section>

                {/* ================================= */}
                {/* BUSINESS DIRECTORY */}
                {/* ================================= */}

                <section
                    className="directory-content"
                    id="directory"
                >

                    {/* SECTION HEADER */}

                    <div className="section-heading">

                        <div>
                            <span className="section-label">
                                EXPLORE
                            </span>

                            <h2>Rental Businesses</h2>

                            <p>
                                Browse verified businesses in our directory.
                            </p>
                        </div>

                        {!loading && !error && (
                            <span className="business-count">
                                {filteredBusinesses.length} businesses
                            </span>
                        )}

                    </div>

                    {/* LOADING */}

                    {loading && (
                        <div className="directory-message">

                            <div
                                className="loading-spinner"
                                role="status"
                                aria-label="Loading"
                            ></div>

                            <p>Loading rental businesses...</p>

                        </div>
                    )}

                    {/* ERROR */}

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

                    {/* EMPTY STATE */}

                    {!loading &&
                        !error &&
                        filteredBusinesses.length === 0 && (

                            <div className="directory-message empty-state">

                                <span className="empty-icon">
                                    ⌕
                                </span>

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

                    {/* BUSINESS CARDS */}

                    {!loading &&
                        !error &&
                        currentBusinesses.length > 0 && (

                            <>

                                <div className="business-grid">

                                    {currentBusinesses.map((business) => (
                                        <BusinessCard
                                            key={business.id}
                                            business={business}
                                        />
                                    ))}

                                </div>

                                {/* PAGINATION */}

                                {totalPages > 1 && (

                                    <nav
                                        className="pagination"
                                        aria-label="Directory pages"
                                    >

                                        <button
                                            type="button"
                                            disabled={page === 1}
                                            onClick={() =>
                                                setPage((current) => current - 1)
                                            }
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
                                                className={
                                                    page === number
                                                        ? "active"
                                                        : ""
                                                }
                                                onClick={() =>
                                                    setPage(number)
                                                }
                                                aria-current={
                                                    page === number
                                                        ? "page"
                                                        : undefined
                                                }
                                            >
                                                {number}
                                            </button>

                                        ))}

                                        <button
                                            type="button"
                                            disabled={page === totalPages}
                                            onClick={() =>
                                                setPage((current) => current + 1)
                                            }
                                        >
                                            Next
                                        </button>

                                    </nav>

                                )}

                            </>
                        )}

                </section>

            </main>

            {/* ================================= */}
            {/* FOOTER */}
            {/* ================================= */}

            <footer className="directory-footer">

                <strong>Champarentalroom</strong>

                <span>
                    Connecting people with rental businesses.
                </span>

                <span>
                    © {new Date().getFullYear()} Champarentalroom
                </span>

            </footer>

        </div>
    );
}

export default PublicDirectory;
