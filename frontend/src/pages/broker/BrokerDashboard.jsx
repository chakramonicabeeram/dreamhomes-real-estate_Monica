import { Link } from 'react-router-dom'

function BrokerDashboard() {
  return (
    <main className="page-container">
      <h1 className="page-heading">Broker Dashboard</h1>
      <p className="page-description">
        Welcome to your DreamHomes broker account.
      </p>

      <div className="dashboard-grid">
        <div className="dashboard-card">
          <h3>Manage Properties</h3>
          <p>View available property listings.</p>
          <Link to="/properties" className="primary-btn">
            View Properties
          </Link>
        </div>

        <div className="dashboard-card">
          <h3>My Account</h3>
          <p>Access your broker account.</p>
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

export default BrokerDashboard