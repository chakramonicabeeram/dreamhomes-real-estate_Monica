import { Link } from 'react-router-dom'

function AdminDashboard() {
  return (
    <main className="page-container">
      <h1 className="page-heading">Admin Dashboard</h1>
      <p className="page-description">
        Welcome to the DreamHomes administration panel.
      </p>

      <div className="dashboard-grid">
        <div className="dashboard-card">
          <h3>Manage Users</h3>
          <p>Review and manage customer and broker accounts.</p>
          <Link to="/admin/users" className="primary-btn">Manage Users</Link>
        </div>

        <div className="dashboard-card">
          <h3>Manage Properties</h3>
          <p>Oversee property listings and submissions.</p>
          <Link to="/properties" className="primary-btn">View Properties</Link>
        </div>

        <div className="dashboard-card">
          <h3>Homepage</h3>
          <p>Return to the DreamHomes homepage.</p>
          <Link to="/" className="primary-btn">Go Home</Link>
        </div>
      </div>
    </main>
  )
}

export default AdminDashboard