import { useEffect, useRef, type ReactNode } from 'react'
import { LoaderCircle, X, BookOpen } from 'lucide-react'

export type Book = {
  id: string
  title: string
  author: string
  format: string
  unit: 'Chapter' | 'Page' | 'Book'
  total: number
  progress: number
  cover: number
  sample: number | null
}

export function request<T>(path: string, init?: RequestInit): Promise<T>
export async function request(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch('/api/' + path, init)
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : 'Request failed. Check the local server and try again.',
    )
  }
  return response.headers.get('content-type')?.includes('application/json')
    ? response.json()
    : response.text()
}

export function Loading({ label }: { label: string }) {
  return (
    <div role="status" className="loading">
      <LoaderCircle className="animate-spin" size={19} /> {label}
    </div>
  )
}

export function Dialog({
  title,
  close,
  children,
}: {
  title: string
  close: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const node = ref.current!
    node.showModal()
    return () => node.close()
  }, [])
  return (
    <dialog
      aria-label={title}
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div className="dialog-body">
        <div className="flex items-center justify-between gap-4 mb-5">
          <h2>{title}</h2>
          <button className="icon" onClick={close} aria-label="Close">
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}

export function Cover({ book }: { book: Book }) {
  return (
    <div className="cover" data-book={book.sample}>
      {book.cover ? (
        <img src={'/api/books/' + book.id + '/cover'} alt="" />
      ) : (
        <div className="cloth">
          <BookOpen size={24} />
          <span>{book.title}</span>
          <small>{book.author}</small>
        </div>
      )}
    </div>
  )
}

export const pct = (v: number) => (100 * v).toFixed(1) + '%'
export const failure = (error: unknown) =>
  error instanceof Error ? error.message : 'Something went wrong.'
