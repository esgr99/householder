// Typed wrappers around the FastAPI backend (see backend/app/schemas.py).
// Money values travel as strings ("12.99") so no precision is lost in JS numbers.

export type ShoppingItem = {
  id: number
  name: string
  quantity: string
  checked: boolean
  created_at: string
}

export type Receipt = {
  id: number
  store: string | null
  total_amount: string | null
  purchase_date: string | null
  confirmed: boolean
  ocr_text: string
  created_at: string
}

export type Period = 'week' | 'month' | 'year'

export type SpendingReport = {
  period: Period
  buckets: { period_start: string; total: string; receipt_count: number }[]
}

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init)
  if (!response.ok) {
    let message = `Fehler ${response.status}`
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') message = body.detail
    } catch {
      // Body was not JSON; keep the generic message.
    }
    throw new ApiError(message)
  }
  return (response.status === 204 ? undefined : await response.json()) as T
}

function json(method: string, body: unknown): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

export const api = {
  listItems: () => request<ShoppingItem[]>('/shopping-items'),
  addItem: (name: string, quantity: string) =>
    request<ShoppingItem>('/shopping-items', json('POST', { name, quantity })),
  updateItem: (id: number, changes: Partial<Pick<ShoppingItem, 'name' | 'quantity' | 'checked'>>) =>
    request<ShoppingItem>(`/shopping-items/${id}`, json('PATCH', changes)),
  deleteItem: (id: number) => request<void>(`/shopping-items/${id}`, { method: 'DELETE' }),
  clearItems: () => request<void>('/shopping-items', { method: 'DELETE' }),

  listReceipts: () => request<Receipt[]>('/receipts'),
  uploadReceipt: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<Receipt>('/receipts', { method: 'POST', body: form })
  },
  updateReceipt: (
    id: number,
    changes: Partial<Pick<Receipt, 'store' | 'total_amount' | 'purchase_date' | 'confirmed'>>,
  ) => request<Receipt>(`/receipts/${id}`, json('PATCH', changes)),
  deleteReceipt: (id: number) => request<void>(`/receipts/${id}`, { method: 'DELETE' }),
  receiptImageUrl: (id: number) => `/api/receipts/${id}/image`,

  spending: (period: Period) => request<SpendingReport>(`/spending?period=${period}`),
}
