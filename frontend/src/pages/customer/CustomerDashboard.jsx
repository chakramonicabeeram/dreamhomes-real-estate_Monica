import { Link } from 'react-router-dom'

function CustomerDashboard() {
  return (
    <main className="page-container">
      <h1 className="page-heading">Customer Dashboard</h1>
      <p className="page-description">
        Welcome to your DreamHomes customer account.
      </p>

      <div className="dashboard-grid">
        <div className="dashboard-card">
          <h3>Browse Properties</h3>
          <p>Explore available houses, apartments and villas.</p>
          <Link to="/properties" className="primary-btn">
            Browse Properties
          </Link>
        </div>

        <div className="dashboard-card">
          <h3>My Account</h3>
          <p>Access your account and manage your login.</p>
          <Link to="/login" className="primary-btn">
            Account Login
          </Link>
        </div>

        <div className="dashboard-card">
          <h3>Homepage</h3>
          <p>Return to the DreamHomes homepage.</p>
          <Link to="/" className="primary-btn">
            Go Home
          </Link>
        </div>
      </div>
    </main>
  )
}

export default CustomerDashboard