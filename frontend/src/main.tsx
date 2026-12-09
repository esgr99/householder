import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import './index.css'
import App from './App.tsx'
import Placeholder from './pages/Placeholder.tsx'
import ShoppingPage from './pages/shopping/ShoppingPage.tsx'
import ShoppingList from './pages/shopping/ShoppingList.tsx'
import Receipts from './pages/shopping/Receipts.tsx'
import Spending from './pages/shopping/Spending.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<App />}>
          <Route index element={<Navigate to="/einkaeufe" replace />} />
          <Route path="einkaeufe" element={<ShoppingPage />}>
            <Route index element={<Navigate to="liste" replace />} />
            <Route path="liste" element={<ShoppingList />} />
            <Route path="bons" element={<Receipts />} />
            <Route path="ausgaben" element={<Spending />} />
          </Route>
          <Route path="rezepte" element={<Placeholder title="Rezepte" />} />
          <Route path="rechnungen" element={<Placeholder title="Rechnungen" />} />
          <Route path="kalender" element={<Placeholder title="Kalender" />} />
          <Route path="*" element={<Navigate to="/einkaeufe" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
