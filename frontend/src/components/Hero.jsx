
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import './Hero.css'

function Hero() {
  const navigate = useNavigate()
  const [location, setLocation] = useState('')
  const [propertyType, setPropertyType] = useState('')

  function handleSearch(event) {
    event.preventDefault()

    const searchTerms = [location.trim(), propertyType]
      .filter(Boolean)
      .join(' ')

    navigate(
      searchTerms
        ? `/properties?q=${encodeURIComponent(searchTerms)}`
        : '/properties'
    )
  }

  return (
    <section className="hero">
      <div className="hero-content">
        <span className="hero-eyebrow">
          YOUR PROPERTY. YOUR FUTURE.
        </span>

        <h1>
          Find a Place
          <br />
          <span>You'll Love to Call Home.</span>
        </h1>

        <p>
          Discover quality homes, apartments and villas
          with DreamHomes Real Estate.
        </p>

        <form className="search-box" onSubmit={handleSearch}>
          <div className="search-field">
            <label htmlFor="property-location">Location</label>
            <input
              id="property-location"
              type="text"
              placeholder="Enter city or location"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
            />
          </div>

          <div className="search-field">
            <label htmlFor="property-type">Property Type</label>
            <select
              id="property-type"
              value={propertyType}
              onChange={(event) => setPropertyType(event.target.value)}
            >
              <option value="">All property types</option>
              <option value="house">House</option>
              <option value="apartment">Apartment</option>
              <option value="villa">Villa</option>
            </select>
          </div>

          <button type="submit">Search Properties</button>
        </form>
      </div>
    </section>
  )
}

export default Hero
