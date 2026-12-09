import { NavLink, Outlet } from 'react-router'

export default function ShoppingPage() {
  return (
    <>
      <nav className="tabs">
        <NavLink to="liste">Einkaufsliste</NavLink>
        <NavLink to="bons">Kassenbons</NavLink>
        <NavLink to="ausgaben">Ausgaben</NavLink>
      </nav>
      <Outlet />
    </>
  )
}
