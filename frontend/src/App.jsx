import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

import Navbar from './components/Navbar'
import Footer from './components/Footer'

import Login from './pages/auth/Login'
import Register from './pages/auth/Register'
import ForgotPassword from './pages/auth/ForgotPassword'

import AdminDashboard from './pages/admin/AdminDashboard'
import CustomerDashboard from './pages/customer/CustomerDashboard'
import BrokerDashboard from './pages/broker/BrokerDashboard'

import PropertyList from './pages/properties/PropertyList'
import PropertyDetails from './pages/properties/PropertyDetails'

import Hero from './components/Hero'
import FeaturedProperties from './components/FeaturedProperties'

import './App.css'

function App() {
  return (
    <BrowserRouter>
      <Navbar />

      <Routes>
        <Route
          path="/"
          element={
            <>
              <Hero />
              <FeaturedProperties />
            </>
          }
        />

        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />

        <Route path="/admin/dashboard" element={<AdminDashboard />} />
        <Route
               path="/admin/users"
               element={
    <main className="page-container">
      <h1 className="page-heading">Manage Users</h1>
      <p>User management interface will be connected to Flask.</p>
    </main>
  }
/>
        <Route path="/customer/dashboard" element={<CustomerDashboard />} />
        <Route path="/broker/dashboard" element={<BrokerDashboard />} />

        <Route path="/properties" element={<PropertyList />} />
        <Route path="/properties/:id" element={<PropertyDetails />} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>

      <Footer />
    </BrowserRouter>
  )
}

export default App