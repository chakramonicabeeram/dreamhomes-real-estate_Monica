import { Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import RoleRoute, { STAFF_ROLES } from "./components/RoleRoute";
import LoginPage from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import ResetPassword from "./pages/auth/ResetPassword";
import GoogleCallbackPage from "./pages/auth/GoogleCallbackPage";
import ProfilePage from "./pages/auth/ProfilePage";
import AdminDashboardPage from "./pages/admin/AdminDashboard";
import AdminProjectsPage from "./pages/admin/AdminProjectsPage";
import AdminBookingsPage from "./pages/admin/AdminBookingsPage";
import RolesPage from "./pages/admin/RolesPage";
import UsersPage from "./pages/admin/UsersPage";
import UserFormPage from "./pages/admin/UserFormPage";
import UserDetailPage from "./pages/admin/UserDetailPage";
import PropertiesHomePage from "./pages/properties/PropertiesHomePage";
import PropertiesListPage from "./pages/properties/PropertiesListPage";
import PropertyDetailPage from "./pages/properties/PropertyDetailPage";
import PropertyFormPage from "./pages/properties/PropertyFormPage";
import CustomerDashboardPage from "./pages/customer/CustomerDashboardPage";
import BrokerDashboard from "./pages/broker/BrokerDashboard";

export default function App() {
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Navigate to="/properties" replace />} />

        {/* Auth */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password/:token" element={<ResetPassword />} />
        <Route path="/auth/callback" element={<GoogleCallbackPage />} />
        <Route
          path="/profile"
          element={
            <RoleRoute>
              <ProfilePage />
            </RoleRoute>
          }
        />

        {/* Properties */}
        <Route path="/properties" element={<PropertiesHomePage />} />
        <Route path="/properties/list" element={<PropertiesListPage />} />
        <Route path="/properties/:id" element={<PropertyDetailPage />} />
        <Route
          path="/properties/create"
          element={
            <RoleRoute allowedRoles={[...STAFF_ROLES, "broker"]}>
              <PropertyFormPage />
            </RoleRoute>
          }
        />
        <Route
          path="/properties/:id/edit"
          element={
            <RoleRoute allowedRoles={[...STAFF_ROLES, "broker"]}>
              <PropertyFormPage />
            </RoleRoute>
          }
        />

        {/* Customer & Broker */}
        <Route
          path="/dashboard"
          element={
            <RoleRoute allowedRoles={["customer", "admin", "super_admin"]}>
              <CustomerDashboardPage />
            </RoleRoute>
          }
        />
        <Route
          path="/broker/dashboard"
          element={
            <RoleRoute allowedRoles={["broker", "admin", "super_admin"]}>
              <BrokerDashboard />
            </RoleRoute>
          }
        />

        {/* 7 Staff / Admin Roles */}
        <Route
          path="/admin/dashboard"
          element={
            <RoleRoute allowedRoles={STAFF_ROLES}>
              <AdminDashboardPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/bookings"
          element={
            <RoleRoute allowedRoles={STAFF_ROLES}>
              <AdminBookingsPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/projects"
          element={
            <RoleRoute allowedRoles={STAFF_ROLES}>
              <AdminProjectsPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/roles"
          element={
            <RoleRoute allowedRoles={["super_admin", "admin"]}>
              <RolesPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/users"
          element={
            <RoleRoute allowedRoles={["super_admin", "admin", "sales_manager"]}>
              <UsersPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/users/new"
          element={
            <RoleRoute allowedRoles={["super_admin", "admin"]}>
              <UserFormPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/users/:id"
          element={
            <RoleRoute allowedRoles={["super_admin", "admin", "sales_manager"]}>
              <UserDetailPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/users/:id/edit"
          element={
            <RoleRoute allowedRoles={["super_admin", "admin"]}>
              <UserFormPage />
            </RoleRoute>
          }
        />
        <Route
          path="/admin/profile"
          element={
            <RoleRoute allowedRoles={STAFF_ROLES}>
              <ProfilePage />
            </RoleRoute>
          }
        />

        <Route path="*" element={<Navigate to="/properties" replace />} />
      </Routes>
    </>
  );
}