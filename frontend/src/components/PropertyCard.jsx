
import { Link } from 'react-router-dom'
import './PropertyCard.css'
import { formatPrice, getPropertyImageUrl } from '../services/api'

function PropertyCard({ property = {} }) {
  const imagePath =
    property.images?.[0]?.image_url || property.image_url

  const imageUrl = getPropertyImageUrl(imagePath)

  return (
    <div className="property-card">
      {imageUrl ? (
        <img
          src={imageUrl}
          alt={property.title || 'Property'}
          onError={(event) => {
            event.currentTarget.style.display = 'none'
          }}
        />
      ) : (
        <div className="property-image-placeholder">
          Property Image Not Available
        </div>
      )}

      <div className="property-info">
        <h3>{property.title || 'Untitled Property'}</h3>

        <p>
          📍 {property.location || property.city || 'Location not available'}
        </p>

        <p>
          Property Type: {property.property_type || 'Not specified'}
        </p>

        <p>
          Area: {property.area_sqft
            ? `${Number(property.area_sqft).toLocaleString('en-IN')} sq.ft`
            : 'Not specified'}
        </p>

        <p>
          Property Code: {property.property_code || 'N/A'}
        </p>

        <h4>{formatPrice(property.price)}</h4>

        <p>
          Status: {property.status || 'Not specified'}
        </p>

        {property.id ? (
          <Link
            to={`/properties/${property.id}`}
            className="primary-btn"
          >
            View Details
          </Link>
        ) : (
          <span>Property details unavailable</span>
        )}
      </div>
    </div>
  )
}

export default PropertyCard
