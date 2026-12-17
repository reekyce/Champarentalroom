
import { useState } from "react";
import { Link } from "react-router-dom";

function BusinessCard({ business }) {
  const [imageError, setImageError] = useState(false);

  const location =
    business.business_location || "Location not provided";

  return (
    <article className="business-card">
      <div className="business-card-header">
        <div className="business-logo">
          {business.profile_image_url && !imageError ? (
            <img
              src={business.profile_image_url}
              alt={`${business.business_name} logo`}
              onError={() => setImageError(true)}
            />
          ) : (
            <span className="business-logo-fallback">
              {business.business_name?.charAt(0)?.toUpperCase() || "B"}
            </span>
          )}
        </div>

        <div className="business-status">
          <span className="status-dot"></span>
          Active
        </div>
      </div>

      <div className="business-card-body">
        <h3>{business.business_name}</h3>

        <p className="operator-name">
          Managed by {business.operator_name || "Unknown operator"}
        </p>

        <div className="business-location">
          <span className="detail-icon">⌖</span>
          <span>{location}</span>
        </div>

        <p className="business-description">
          {business.public_description ||
            "No business description available."}
        </p>
      </div>

      <div className="business-card-footer">
        {business.phone && (
          <a
            href={`tel:${business.phone}`}
            className="contact-button"
          >
            <span>☎</span>
            Call
          </a>
        )}

        {business.email && (
          <a
            href={`mailto:${business.email}`}
            className="contact-button"
          >
            <span>✉</span>
            Email
          </a>
        )}

        <Link
          to={`/business/${business.id}`}
          className="contact-button"
        >
          View profile →
        </Link>
      </div>
    </article>
  );
}

export default BusinessCard;
