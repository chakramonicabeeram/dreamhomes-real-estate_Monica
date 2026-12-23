
import { useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../../services/api'

function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setMessage('')
    setLoading(true)

    try {
      const response = await api.post('/auth/forgot-password', {
        email: email.trim(),
      })

      setMessage(
        response.message || 'If an account exists, password recovery instructions will be sent to its email address.'
      )
    } catch (error) {
      setMessage(
        error.message || 'Unable to process your request. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page-container">
      <form className="form-card" onSubmit={handleSubmit}>
        <h2>Forgot Password?</h2>

        <p>
          Enter your registered email address to request password recovery.
        </p>

        <div className="form-group">
          <label htmlFor="email">Email Address</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="Enter your email"
            autoComplete="email"
            required
          />
        </div>

        <button
          type="submit"
          className="primary-btn full-btn"
          disabled={loading}
        >
          {loading ? 'Submitting...' : 'Submit'}
        </button>

        {message && (
          <p className="status-message" role="status">
            {message}
          </p>
        )}

        <p className="form-bottom">
          <Link to="/login" className="form-link">
            Back to Login
          </Link>
        </p>
      </form>
    </main>
  )
}

export default ForgotPassword
