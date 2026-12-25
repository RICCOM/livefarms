import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from 'react-router'

import AppLayout from './components/layout/AppLayout'
import DashboardPage from './pages/DashboardPage'
import SectionPage from './pages/SectionPage'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />

          <Route path="dashboard" element={<DashboardPage />} />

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
            path="investments"
            element={
              <SectionPage
                title="Investments"
                description="Manage livestock investment activities."
              />
            }
          />

          <Route
            path="animal-care"
            element={
              <SectionPage
                title="Animal Care"
                description="Manage animal health and care records."
              />
            }
          />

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

        <Route
          path="*"
          element={<Navigate to="/dashboard" replace />}
        />
      </Routes>
    </BrowserRouter>
  )
}

export default App