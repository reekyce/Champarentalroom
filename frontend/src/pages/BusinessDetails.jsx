
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  getPublicOperatorById,
  getPublicOperatorRooms,
} from "../services/directoryService";

function BusinessDetails() {
  const { id } = useParams();

  const [business, setBusiness] = useState(null);
  const [rooms, setRooms] = useState([]);

  const [loading, setLoading] = useState(true);
  const [roomsLoading, setRoomsLoading] = useState(false);

  const [error, setError] = useState("");
  const [roomsError, setRoomsError] = useState("");
  const [imageError, setImageError] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function loadBusiness() {
      try {
        setLoading(true);
        setError("");
        setBusiness(null);
        setRooms([]);
        setRoomsError("");
        setImageError(false);

        const data = await getPublicOperatorById(id);

        if (cancelled) return;

        if (!data) {
          setBusiness(null);
          return;
        }

        setBusiness(data);

        // Load rooms using the source operator ID.
        if (data.source_operator_id) {
          setRoomsLoading(true);

          try {
            const roomData = await getPublicOperatorRooms(
              data.source_operator_id
            );

            if (!cancelled) {
              setRooms(roomData);
            }
          } catch (err) {
            if (!cancelled) {
              setRoomsError(
                err.message || "Unable to load public rooms."
              );
            }
          } finally {
            if (!cancelled) {
              setRoomsLoading(false);
            }
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Unable to load business details.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadBusiness();

    return () => {
      cancelled = true;
    };
  }, [id]);

  const availableRooms = rooms.filter(
    (room) => room.status?.toLowerCase() === "available"
  );

  const occupiedRooms = rooms.filter(
    (room) => room.status?.toLowerCase() === "occupied"
  );

  if (loading) {
    return (
      <div className="detail-message">
        <div className="loading-spinner"></div>
        <p>Loading business details...</p>
      </div>
    );
  }

  if (error || !business) {
    return (
      <div className="detail-message">
        <h2>{error ? "Unable to load business" : "Business not found"}</h2>

        <p>
          {error ||
            "This business may no longer be available in the directory."}
        </p>

        <Link to="/" className="detail-back-button">
          Back to directory
        </Link>
      </div>
    );
  }

  return (
    <div className="directory-page">
      <header className="directory-navbar">
        <Link to="/" className="brand">
          <span className="brand-icon">C</span>
          <span>Champarentalroom</span>
        </Link>

        <Link to="/" className="navbar-link">
          Browse businesses
        </Link>
      </header>

      <main className="business-detail-page">
        <Link to="/" className="detail-back-link">
          ← Back to directory
        </Link>

        {/* Business Profile */}
        <section className="business-profile-section">
          <div className="detail-profile-header">
            <div className="detail-logo">
              {business.profile_image_url && !imageError ? (
                <img
                  src={business.profile_image_url}
                  alt={`${business.business_name} logo`}
                  onError={() => setImageError(true)}
                />
              ) : (
                <span>
                  {business.business_name?.charAt(0)?.toUpperCase() || "B"}
                </span>
              )}
            </div>

            <div className="detail-heading">
              <span className="detail-status">
                <span className="status-dot"></span>
                Active business
              </span>

              <h1>{business.business_name}</h1>

              <p>
                Managed by {business.operator_name || "Unknown operator"}
              </p>
            </div>
          </div>

          {/* About */}
          <div className="detail-section">
            <h2>About this business</h2>

            <p>
              {business.public_description ||
                "No business description available."}
            </p>
          </div>

          {/* Business Information */}
          <div className="detail-section">
            <h2>Business information</h2>

            <div className="detail-information-grid">
              <div className="detail-information-item">
                <span className="detail-information-icon">⌖</span>

                <div>
                  <small>Business location</small>
                  <p>{business.business_location || "Not provided"}</p>
                </div>
              </div>

              <div className="detail-information-item">
                <span className="detail-information-icon">♙</span>

                <div>
                  <small>Business operator</small>
                  <p>{business.operator_name || "Not provided"}</p>
                </div>
              </div>

              {business.phone && (
                <div className="detail-information-item">
                  <span className="detail-information-icon">☎</span>

                  <div>
                    <small>Phone number</small>
                    <p>{business.phone}</p>
                  </div>
                </div>
              )}

              {business.email && (
                <div className="detail-information-item">
                  <span className="detail-information-icon">✉</span>

                  <div>
                    <small>Email address</small>
                    <p>{business.email}</p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Public Room Listings */}
          <div className="detail-section public-rooms-section">
            <div className="public-rooms-heading">
              <div>
                <h2>Available Rental Rooms</h2>
                <p>Explore rooms published by this business.</p>
              </div>

              {!roomsLoading && !roomsError && (
                <span className="public-room-count">
                  {rooms.length} {rooms.length === 1 ? "Room" : "Rooms"}
                </span>
              )}
            </div>

            {/* Room Statistics */}
            {!roomsLoading && !roomsError && rooms.length > 0 && (
              <div className="public-room-statistics">
                <div className="public-room-stat available">
                  <span>Available</span>
                  <strong>{availableRooms.length}</strong>
                </div>

                <div className="public-room-stat occupied">
                  <span>Occupied</span>
                  <strong>{occupiedRooms.length}</strong>
                </div>
              </div>
            )}

            {/* Loading */}
            {roomsLoading && (
              <div className="public-rooms-message">
                <div className="loading-spinner"></div>
                <p>Loading rental rooms...</p>
              </div>
            )}

            {/* Error */}
            {!roomsLoading && roomsError && (
              <div className="public-rooms-message error">
                <p>{roomsError}</p>
              </div>
            )}

            {/* Empty */}
            {!roomsLoading &&
              !roomsError &&
              rooms.length === 0 && (
                <div className="public-rooms-message">
                  <p>No public rental rooms available at the moment.</p>
                </div>
              )}

            {/* Room Cards */}
            {!roomsLoading && !roomsError && rooms.length > 0 && (
              <div className="public-room-grid">
                {rooms.map((room) => {
                  const isAvailable =
                    room.status?.toLowerCase() === "available";

                  return (
                    <article
                      className="public-room-card"
                      key={room.source_room_id || room.id}
                    >
                      <div className="public-room-card-header">
                        <div className="public-room-icon">⌂</div>

                        <span
                          className={`public-room-status ${
                            isAvailable ? "available" : "occupied"
                          }`}
                        >
                          <span></span>
                          {room.status}
                        </span>
                      </div>

                      <div className="public-room-card-body">
                        <h3>{room.room_name || room.room_number}</h3>

                        <p className="public-room-number">
                          Room {room.room_number}
                        </p>

                        <div className="public-room-details">
                          <div>
                            <span>Floor</span>
                            <strong>{room.floor ?? "N/A"}</strong>
                          </div>

                          <div>
                            <span>Capacity</span>
                            <strong>{room.capacity ?? "N/A"}</strong>
                          </div>
                        </div>

                        <div className="public-room-price">
                          <strong>
                            ${Number(room.monthly_rent || 0).toFixed(2)}
                          </strong>
                          <span>/ month</span>
                        </div>

                        {room.description && (
                          <p className="public-room-description">
                            {room.description}
                          </p>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </div>

          {/* Contact */}
          <div className="detail-contact-section">
            <div>
              <h2>Contact this business</h2>
              <p>Get in touch with the business operator directly.</p>
            </div>

            <div className="detail-contact-actions">
              {business.phone && (
                <a
                  href={`tel:${business.phone}`}
                  className="detail-contact-button primary"
                >
                  ☎ Call business
                </a>
              )}

              {business.email && (
                <a
                  href={`mailto:${business.email}`}
                  className="detail-contact-button secondary"
                >
                  ✉ Send email
                </a>
              )}

              {!business.phone && !business.email && (
                <span className="no-contact">
                  Contact information unavailable
                </span>
              )}
            </div>
          </div>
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

export default BusinessDetails;
