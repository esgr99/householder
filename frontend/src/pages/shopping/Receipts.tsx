import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api, type Receipt } from '../../api'
import { formatDate, formatEuro, parseEuroInput, toEuroInput } from '../../format'
import { useAsyncAction } from '../../useAsync'

export default function Receipts() {
  const [receipts, setReceipts] = useState<Receipt[]>([])
  const [editing, setEditing] = useState<Receipt | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const { run, error, busy } = useAsyncAction()

  useEffect(() => {
    run(async () => setReceipts(await api.listReceipts()))
  }, [run])

  function upload(file: File | undefined) {
    if (!file) return
    run(async () => {
      const receipt = await api.uploadReceipt(file)
      setReceipts((current) => [receipt, ...current])
      setEditing(receipt)
    })
    if (fileInput.current) fileInput.current.value = ''
  }

  function saved(receipt: Receipt) {
    setReceipts((current) => current.map((r) => (r.id === receipt.id ? receipt : r)))
    setEditing(null)
  }

  function remove(receipt: Receipt) {
    if (!window.confirm('Diesen Kassenbon wirklich löschen?')) return
    run(async () => {
      await api.deleteReceipt(receipt.id)
      setReceipts((current) => current.filter((r) => r.id !== receipt.id))
      setEditing(null)
    })
  }

  if (editing) {
    return (
      <ReceiptEditor
        key={editing.id}
        receipt={editing}
        onSaved={saved}
        onCancel={() => setEditing(null)}
        onDelete={() => remove(editing)}
      />
    )
  }

  return (
    <section className="card">
      <label className={`upload-button${busy ? ' disabled' : ''}`}>
        {busy ? 'Wird ausgelesen …' : 'Kassenbon hochladen'}
        <input
          ref={fileInput}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          disabled={busy}
          onChange={(e) => upload(e.target.files?.[0])}
          hidden
        />
      </label>

      {error && <p className="error">{error}</p>}

      {receipts.length === 0 ? (
        <p className="muted">Noch keine Kassenbons.</p>
      ) : (
        <ul className="receipt-list">
          {receipts.map((receipt) => (
            <li key={receipt.id}>
              <button className="receipt-row" onClick={() => setEditing(receipt)}>
                <span>
                  <strong>{receipt.store ?? 'Unbekannter Laden'}</strong>
                  <span className="muted"> · {formatDate(receipt.purchase_date)}</span>
                </span>
                <span>
                  {!receipt.confirmed && <span className="badge">Zu prüfen</span>}
                  {formatEuro(receipt.total_amount)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

type EditorProps = {
  receipt: Receipt
  onSaved: (receipt: Receipt) => void
  onCancel: () => void
  onDelete: () => void
}

function ReceiptEditor({ receipt, onSaved, onCancel, onDelete }: EditorProps) {
  const [store, setStore] = useState(receipt.store ?? '')
  const [amount, setAmount] = useState(toEuroInput(receipt.total_amount))
  const [date, setDate] = useState(receipt.purchase_date ?? '')
  const { run, error, busy } = useAsyncAction()
  const [validation, setValidation] = useState<string | null>(null)

  function save(event: FormEvent) {
    event.preventDefault()
    const total = parseEuroInput(amount)
    if (total === null) return setValidation('Bitte einen gültigen Betrag eingeben, z. B. 12,99')
    if (!date) return setValidation('Bitte ein Datum eingeben')
    setValidation(null)
    run(async () => {
      onSaved(
        await api.updateReceipt(receipt.id, {
          store: store.trim() || null,
          total_amount: total,
          purchase_date: date,
          confirmed: true,
        }),
      )
    })
  }

  return (
    <section className="card receipt-editor">
      <h2>Kassenbon prüfen</h2>
      <p className="muted">
        Die Werte wurden automatisch erkannt. Bitte prüfen und bei Bedarf korrigieren.
      </p>
      <div className="receipt-editor-body">
        <a href={api.receiptImageUrl(receipt.id)} target="_blank" rel="noreferrer">
          <img src={api.receiptImageUrl(receipt.id)} alt="Kassenbon" />
        </a>
        <form onSubmit={save}>
          <label>
            Einkaufsort
            <input value={store} maxLength={200} onChange={(e) => setStore(e.target.value)} />
          </label>
          <label>
            Gesamtbetrag (€)
            <input
              value={amount}
              inputMode="decimal"
              placeholder="0,00"
              onChange={(e) => setAmount(e.target.value)}
            />
          </label>
          <label>
            Datum
            <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </label>
          {(validation || error) && <p className="error">{validation ?? error}</p>}
          <div className="actions">
            <button type="submit" disabled={busy}>
              Bestätigen
            </button>
            <button type="button" className="secondary" onClick={onCancel}>
              Abbrechen
            </button>
            <button type="button" className="danger" onClick={onDelete}>
              Löschen
            </button>
          </div>
        </form>
      </div>
    </section>
  )
}
