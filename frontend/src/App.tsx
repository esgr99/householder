import { NavLink, Outlet } from 'react-router'

const SECTIONS = [
  { to: '/einkaeufe', label: 'Einkäufe' },
  { to: '/rezepte', label: 'Rezepte' },
  { to: '/rechnungen', label: 'Rechnungen' },
  { to: '/kalender', label: 'Kalender' },
]

export default function App() {
  return (
    <div className="app">
      <header className="app-header">
        <h1>Householder</h1>
        <nav className="main-nav">
          {SECTIONS.map((section) => (
            <NavLink key={section.to} to={section.to}>
              {section.label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  )
}
