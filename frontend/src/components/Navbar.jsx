import { Link } from 'react-router-dom'
import './Navbar.css'

function Navbar() {
  return (
    <nav className="main-navbar">
      <Link to="/" className="navbar-brand">
        DreamHomes
      </Link>

      <ul className="navbar-links">
        <li><Link to="/">Home</Link></li>
        <li><Link to="/properties">Properties</Link></li>
        <li><Link to="/login">Login</Link></li>
        <li>
          <Link to="/register" className="navbar-register">
            Register
          </Link>
        </li>
      </ul>
    </nav>
  )
}

export default Navbar