
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from 'react-router'

import GuestRoute from './components/auth/GuestRoute'
import ProtectedRoute from './components/auth/ProtectedRoute'
import RoleRoute from './components/auth/RoleRoute'
import AppLayout from './components/layout/AppLayout'

import DashboardPage from './pages/DashboardPage'
import SectionPage from './pages/SectionPage'
import LoginPage from './pages/auth/LoginPage'
import RegisterPage from './pages/auth/RegisterPage'

const ALL_ROLES = ['farmer', 'manager', 'admin']

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route element={<GuestRoute />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        {/* Authenticated application routes */}
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route
              index
              element={<Navigate to="/dashboard" replace />}
            />

            {/* Routes available to all recognized roles */}
            <Route element={<RoleRoute allowedRoles={ALL_ROLES} />}>
              <Route
                path="dashboard"
                element={<DashboardPage />}
              />

              <Route
                path="farms"
                element={
                  <SectionPage
                    title="My Farms"
                    description="Manage farm information and infrastructure."
                  />
                }
              />

              <Route
                path="livestock"
                element={
                  <SectionPage
                    title="Livestock"
                    description="Manage registered animals and livestock records."
                  />
                }
              />

              <Route
                path="boarding"
                element={
                  <SectionPage
                    title="Boarding"
                    description="Manage livestock boarding requests and agreements."
                  />
                }
              />

              <Route
                path="settings"
                element={
                  <SectionPage
                    title="Settings"
                    description="Manage your workspace preferences."
                  />
                }
              />
            </Route>

            {/* Farmer-only routes */}
            <Route element={<RoleRoute allowedRoles={['farmer']} />}>
              <Route
                path="investments"
                element={
                  <SectionPage
                    title="Investments"
                    description="Manage livestock investment activities."
                  />
                }
              />
            </Route>

            {/* Farm manager-only routes */}
            <Route element={<RoleRoute allowedRoles={['manager']} />}>
              <Route
                path="animal-care"
                element={
                  <SectionPage
                    title="Animal Care"
                    description="Manage animal health and care records."
                  />
                }
              />
            </Route>

            {/* Administrator-only routes */}
            <Route element={<RoleRoute allowedRoles={['admin']} />}>
              <Route
                path="users"
                element={
                  <SectionPage
                    title="Users"
                    description="Manage platform users."
                  />
                }
              />

              <Route
                path="reports"
                element={
                  <SectionPage
                    title="Reports"
                    description="View platform reports."
                  />
                }
              />
            </Route>
          </Route>
        </Route>

        {/* Unknown routes */}
        <Route
          path="*"
          element={<Navigate to="/dashboard" replace />}
        />
      </Routes>
    </BrowserRouter>
  )
}

export default App
