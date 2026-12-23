import { useState } from 'react'
import './Hero.css'

function Hero() {
    const [location, setLocation] = useState('')
    const [propertyType, setPropertyType] = useState('')
function handleSearch() {
  alert(
    `Location: ${location}\nProperty Type: ${propertyType}`
  )
}
  return (
    <section className="hero">
      <h1>Find Your Dream Home</h1>

      <p>
        Discover properties that match your lifestyle and budget.
      </p>

      <div className="search-box">
        <input
          type="text"
          placeholder="Enter location"
          value={location}
          onChange={(event) => setLocation(event.target.value)}
        />

        <select
         value={propertyType}
         onChange={(event) => setPropertyType(event.target.value)} 
         >
          <option value="" disabled>
            Select property type
          </option>
          <option value="house">House</option>
          <option value="apartment">Apartment</option>
          <option value="villa">Villa</option>
        </select>

        <button type="button" onClick={handleSearch}>
            Search Properties
        </button>
      </div>
    </section>
  )
}

export default Hero
