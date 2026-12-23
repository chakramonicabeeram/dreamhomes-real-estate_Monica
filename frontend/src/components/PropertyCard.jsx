import './PropertyCard.css'

function PropertyCard(props) {
  return (
    <div className="property-card">
      <img
        src="https://images.unsplash.com/photo-1600585154340-be6161a56a0c?w=600"
        alt={props.name}
      />

      <div className="property-info">
        <h3>{props.name}</h3>
        <p>{props.location}</p>
        <h4>{props.price}</h4>

        <button type="button">View Details</button>
      </div>
    </div>
  )
}

export default PropertyCard