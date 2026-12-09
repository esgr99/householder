import { useEffect, useState, type FormEvent } from 'react'
import { api, type ShoppingItem } from '../../api'
import { useAsyncAction } from '../../useAsync'

export default function ShoppingList() {
  const [items, setItems] = useState<ShoppingItem[]>([])
  const [name, setName] = useState('')
  const [quantity, setQuantity] = useState('')
  const { run, error, busy } = useAsyncAction()

  useEffect(() => {
    run(async () => setItems(await api.listItems()))
  }, [run])

  function addItem(event: FormEvent) {
    event.preventDefault()
    if (!name.trim()) return
    run(async () => {
      const item = await api.addItem(name, quantity)
      setItems((current) => [...current, item])
      setName('')
      setQuantity('')
    })
  }

  function toggle(item: ShoppingItem) {
    run(async () => {
      const updated = await api.updateItem(item.id, { checked: !item.checked })
      setItems((current) => current.map((i) => (i.id === updated.id ? updated : i)))
    })
  }

  function remove(item: ShoppingItem) {
    run(async () => {
      await api.deleteItem(item.id)
      setItems((current) => current.filter((i) => i.id !== item.id))
    })
  }

  function clearAll() {
    if (!window.confirm('Wirklich alle Einträge der Einkaufsliste löschen?')) return
    run(async () => {
      await api.clearItems()
      setItems([])
    })
  }

  return (
    <section className="card">
      <form className="add-item" onSubmit={addItem}>
        <input
          aria-label="Artikel"
          placeholder="Artikel, z. B. Milch"
          value={name}
          maxLength={200}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          aria-label="Menge"
          placeholder="Menge, z. B. 2 Liter"
          value={quantity}
          maxLength={100}
          onChange={(e) => setQuantity(e.target.value)}
        />
        <button type="submit" disabled={busy || !name.trim()}>
          Hinzufügen
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {items.length === 0 ? (
        <p className="muted">Die Einkaufsliste ist leer.</p>
      ) : (
        <ul className="item-list">
          {items.map((item) => (
            <li key={item.id} className={item.checked ? 'checked' : undefined}>
              <label>
                <input type="checkbox" checked={item.checked} onChange={() => toggle(item)} />
                <span className="item-name">{item.name}</span>
                {item.quantity && <span className="item-quantity">{item.quantity}</span>}
              </label>
              <button
                className="icon-button"
                aria-label={`${item.name} entfernen`}
                onClick={() => remove(item)}
              >
                ✕
              </button>
            </li>
          ))}
        </ul>
      )}

      {items.length > 0 && (
        <button className="danger" onClick={clearAll} disabled={busy}>
          Alle löschen
        </button>
      )}
    </section>
  )
}
