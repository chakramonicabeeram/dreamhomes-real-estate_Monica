
import { useEffect, useState } from 'react'
import './FeaturedProperties.css'
import PropertyCard from './PropertyCard'
import api from '../services/api'

function FeaturedProperties() {
  const [properties, setProperties] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function fetchProperties() {
      try {
        setLoading(true)
        setError('')

        const data = await api.get('/properties')

        if (active) {
          setProperties(
            Array.isArray(data.properties)
              ? data.properties.slice(0, 3)
              : []
          )
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load featured properties.')
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    fetchProperties()

    return () => {
      active = false
    }
  }, [])

  return (
    <section className="featured-properties">
      <h2>Featured Properties</h2>
      <p>Explore some of our best properties.</p>

      {loading && <p>Loading properties...</p>}

      {!loading && error && (
        <p role="alert">{error}</p>
      )}

      {!loading && !error && properties.length === 0 && (
        <p>No properties are currently available.</p>
      )}

      {!loading && !error && properties.length > 0 && (
        <div className="property-list">
          {properties.map((property) => (
            <PropertyCard
              key={property.id}
              property={property}
            />
          ))}
        </div>
      )}
    </section>
  )
}

export default FeaturedProperties
