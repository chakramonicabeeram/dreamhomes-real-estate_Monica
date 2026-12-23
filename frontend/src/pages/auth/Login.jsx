
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../../services/api'

function Login() {
  const navigate = useNavigate()

  const [form, setForm] = useState({
    email: '',
    password: '',
  })

  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  function handleChange(event) {
    setForm({
      ...form,
      [event.target.name]: event.target.value,
    })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setMessage('')
    setLoading(true)

    try {
      const response = await api.post('/auth/login', {
        email: form.email.trim(),
        password: form.password,
      })

      if (response.success) {
        const role = (response.user?.role || 'customer').toLowerCase()

        if (role === 'super_admin' || role === 'admin') {
          navigate('/admin/dashboard')
        } else if (role === 'broker') {
          navigate('/broker/dashboard')
        } else {
          navigate('/customer/dashboard')
        }
      } else {
        setMessage(response.message || 'Login failed.')
      }
    } catch (error) {
      setMessage(error.message || 'Unable to connect to the server.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page-container">
      <form className="form-card" onSubmit={handleSubmit}>
        <h2>Login to DreamHomes</h2>

        <div className="form-group">
          <label htmlFor="email">Email Address</label>
          <input
            id="email"
            type="email"
            name="email"
            value={form.email}
            onChange={handleChange}
            placeholder="Enter your email"
            autoComplete="email"
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            name="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Enter your password"
            autoComplete="current-password"
            required
          />
        </div>

        <p>
          <Link to="/forgot-password" className="form-link">
            Forgot Password?
          </Link>
        </p>

        <button
          type="submit"
          className="primary-btn full-btn"
          disabled={loading}
        >
          {loading ? 'Logging in...' : 'Login'}
        </button>

        {message && (
          <p className="status-message" role="alert">
            {message}
          </p>
        )}

        <p className="form-bottom">
          Don't have an account?{' '}
          <Link to="/register" className="form-link">
            Register
          </Link>
        </p>
      </form>
    </main>
  )
}

export default Login
