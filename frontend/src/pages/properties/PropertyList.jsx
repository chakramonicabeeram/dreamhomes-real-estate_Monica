import { Link } from 'react-router-dom'

const properties = [
  {
    id: 1,
    name: 'Luxury Family House',
    location: 'Hyderabad, Telangana',
    price: '₹85,00,000',
    type: 'Independent House',
    bedrooms: 3,
  },
  {
    id: 2,
    name: 'Modern Apartment',
    location: 'Vijayawada, Andhra Pradesh',
    price: '₹55,00,000',
    type: 'Apartment',
    bedrooms: 2,
  },
  {
    id: 3,
    name: 'Premium Villa',
    location: 'Bangalore, Karnataka',
    price: '₹1,20,00,000',
    type: 'Villa',
    bedrooms: 4,
  },
]

function PropertyList() {
  return (
    <main className="page-container">
      <h1 className="page-heading">Explore Properties</h1>
      <p className="page-description">
        Find a property that matches your lifestyle and budget.
      </p>

      <div className="property-grid">
        {properties.map((property) => (
          <div className="property-detail-card" key={property.id}>
            <h3>{property.name}</h3>
            <p>📍 {property.location}</p>
            <p>Property Type: {property.type}</p>
            <p>Bedrooms: {property.bedrooms}</p>
            <h3>{property.price}</h3>

            <Link
              to={`/properties/${property.id}`}
              className="primary-btn"
            >
              View Details
            </Link>
          </div>
        ))}
      </div>
    </main>
  )
}

export default PropertyList