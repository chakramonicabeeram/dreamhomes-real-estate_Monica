import './FeaturedProperties.css'
import PropertyCard from './PropertyCard'

function FeaturedProperties() {

  const properties = [
    {
      id: 1,
      name: 'Luxury Family House',
      location: 'Hyderabad, Telangana',
      price: '₹85,00,000'
    },
    {
      id: 2,
      name: 'Modern Apartment',
      location: 'Vijayawada, Andhra Pradesh',
      price: '₹55,00,000'
    },
    {
      id: 3,
      name: 'Premium Villa',
      location: 'Bangalore, Karnataka',
      price: '₹1,20,00,000'
    }
  ]

  return (
    <section className="featured-properties">
      <h2>Featured Properties</h2>
      <p>Explore some of our best properties.</p>

      <div className="property-list">

        {properties.map((property) => (
          <PropertyCard
            key={property.id}
            name={property.name}
            location={property.location}
            price={property.price}
          />
        ))}

      </div>
    </section>
  )
}

export default FeaturedProperties