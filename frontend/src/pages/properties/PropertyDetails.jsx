import { Link, useParams } from 'react-router-dom'

const properties = [
  {
    id: 1,
    name: 'Luxury Family House',
    location: 'Hyderabad, Telangana',
    price: '₹85,00,000',
    type: 'Independent House',
    bedrooms: 3,
    bathrooms: 2,
    area: '1800 sq.ft',
    description: 'A spacious family home with modern interiors and comfortable living spaces.',
  },
  {
    id: 2,
    name: 'Modern Apartment',
    location: 'Vijayawada, Andhra Pradesh',
    price: '₹55,00,000',
    type: 'Apartment',
    bedrooms: 2,
    bathrooms: 2,
    area: '1200 sq.ft',
    description: 'A modern apartment suitable for families and professionals.',
  },
  {
    id: 3,
    name: 'Premium Villa',
    location: 'Bangalore, Karnataka',
    price: '₹1,20,00,000',
    type: 'Villa',
    bedrooms: 4,
    bathrooms: 3,
    area: '2500 sq.ft',
    description: 'A premium villa offering spacious rooms and elegant design.',
  },
]

function PropertyDetails() {
  const { id } = useParams()
  const property = properties.find((item) => item.id === Number(id))

  if (!property) {
    return (
      <main className="page-container">
        <h1>Property Not Found</h1>
        <Link to="/properties" className="primary-btn">
          Back to Properties
        </Link>
      </main>
    )
  }

  return (
    <main className="page-container">
      <div className="property-detail-card">
        <h1 className="page-heading">{property.name}</h1>
        <p>📍 {property.location}</p>
        <h2>{property.price}</h2>
        <hr />
        <h3>Property Information</h3>
        <p>Type: {property.type}</p>
        <p>Bedrooms: {property.bedrooms}</p>
        <p>Bathrooms: {property.bathrooms}</p>
        <p>Area: {property.area}</p>
        <h3>Description</h3>
        <p>{property.description}</p>

        <Link to="/login" className="primary-btn">
          Login to Enquire
        </Link>
        {' '}
        <Link to="/properties" className="primary-btn">
          Back to Properties
        </Link>
      </div>
    </main>
  )
}

export default PropertyDetails