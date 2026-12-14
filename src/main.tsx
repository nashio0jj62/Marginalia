import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUpRight,
  BookOpen,
  Bookmark,
  ChartColumn,
  FileText,
  HardDrive,
  LayoutGrid,
  LibraryBig,
  List,
  MessageSquareText,
  Plus,
  Search,
  Trash2,
  Upload,
  X,
} from 'lucide-react'
import { Cover, Dialog, failure, Loading, request, type Book } from './shared'
import Assistant from './Assistant'
import '@fontsource-variable/source-serif-4'
import '@fontsource-variable/dm-sans'
import './style.css'

const Evaluation = lazy(() => import('./Evaluation'))
const Research = lazy(() => import('./Research'))

const pages = [
  { name: 'My Library', icon: LibraryBig, route: 'library' },
  { name: 'Reading Assistant', icon: MessageSquareText, route: 'assistant' },
  { name: 'Evaluation', icon: ChartColumn, route: 'evaluation' },
  { name: 'Research Report', icon: FileText, route: 'report' },
]

function App() {
  const [route, setRoute] = useState(location.hash.slice(1) || 'library')
  const [books, setBooks] = useState<Book[]>([])
  const [selected, setSelected] = useState(localStorage.getItem('current'))
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [remove, setRemove] = useState<Book>()
  const [query, setQuery] = useState('')
  const [list, setList] = useState(false)
  const [sort, setSort] = useState('recent')
  const [drag, setDrag] = useState(false)
  const file = useRef<HTMLInputElement>(null)
  const page = pages.find((p) => p.route === route) ?? pages[0]
  const active = books.find((b) => b.id === selected) ?? books[0]

  useEffect(() => {
    const change = () => {
      setRoute(location.hash.slice(1) || 'library')
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    request<Book[]>('books')
      .then(setBooks)
      .catch((e) => setError(failure(e)))
      .finally(() => setLoading(false))
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    document.title = page.name + ' · Marginalia'
  }, [page])

  function open(id: string) {
    setSelected(id)
    localStorage.setItem('current', id)
    location.hash = 'assistant'
  }

  async function upload(bookFile?: File) {
    if (!bookFile || busy) return
    setError('')
    setBusy(bookFile.name)
    const data = new FormData()
    data.append('file', bookFile)
    try {
      const book = await request<Book>('books', { method: 'POST', body: data })
      setBooks((prev) => [book, ...prev.filter((b) => b.id !== book.id)])
      setQuery('')
      open(book.id)
    } catch (e) {
      setError(failure(e))
    } finally {
      setBusy('')
    }
  }

  async function confirmRemoval(book: Book) {
    try {
      await request('books/' + book.id, { method: 'DELETE' })
      setBooks((prev) => prev.filter((b) => b.id !== book.id))
    } catch (e) {
      setError(failure(e))
    }
    setRemove(undefined)
  }

  const shown = books.filter((b) =>
    (b.title + ' ' + b.author).toLowerCase().includes(query.trim().toLowerCase()),
  )
  if (sort === 'title') shown.sort((a, b) => a.title.localeCompare(b.title))
  if (sort === 'progress') shown.sort((a, b) => b.progress / b.total - a.progress / a.total)

  const library = (
    <section
      className="shelf"
      onDragOver={(e) => {
        e.preventDefault()
        setDrag(true)
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node)) setDrag(false)
      }}
      onDrop={(e) => {
        e.preventDefault()
        setDrag(false)
        upload(e.dataTransfer.files[0])
      }}
    >
      <div className="page-head">
        <div>
          <h1>My Library</h1>
          <p>
            {books.length} {books.length === 1 ? 'book' : 'books'} ·{' '}
            {books.filter((b) => b.progress > 0 && b.progress < b.total).length} in progress
          </p>
        </div>
        <button className="primary" disabled={!!busy} onClick={() => file.current?.click()}>
          <Plus size={19} /> Add book
        </button>
        <input
          hidden
          ref={file}
          type="file"
          accept=".txt,.epub,.pdf,.fb2"
          onChange={(e) => {
            upload(e.target.files?.[0])
            e.target.value = ''
          }}
        />
      </div>
      {drag && <div className="drop">Drop a book to index it locally</div>}
      {books.length > 0 && (
        <div className="toolbar">
          <label className="search">
            <Search size={18} />
            <input
              type="search"
              aria-label="Search library"
              placeholder="Search by title or author"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <select aria-label="Sort books" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="recent">Recently added</option>
            <option value="title">Title A–Z</option>
            <option value="progress">Reading progress</option>
          </select>
          <div className="switch">
            <button aria-label="Grid view" aria-pressed={!list} onClick={() => setList(false)}>
              <LayoutGrid />
            </button>
            <button aria-label="List view" aria-pressed={list} onClick={() => setList(true)}>
              <List />
            </button>
          </div>
        </div>
      )}
      {shown.length ? (
        <div className={list ? 'book-list' : 'books'}>
          {shown.map((book) => {
            const progress = Math.round((book.progress * 100) / book.total)
            return (
              <article key={book.id}>
                <button className="book" onClick={() => open(book.id)} aria-label={'Open ' + book.title}>
                  <div className="stage" data-book={book.sample}>
                    <Cover book={book} />
                    <ArrowUpRight className="enter" size={20} />
                  </div>
                  <div className="details">
                    <h2>{book.title}</h2>
                    <p>{book.author || 'Unknown author'}</p>
                  </div>
                  <div className="progress">
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5">
                        <Bookmark size={15} />
                        {book.progress === 0
                          ? 'Not started'
                          : book.progress === book.total
                            ? 'Finished'
                            : book.unit + ' ' + book.progress + ' of ' + book.total}
                      </span>
                      <span>{progress}%</span>
                    </div>
                    <progress
                      value={book.progress}
                      max={book.total}
                      aria-label={'Progress for ' + book.title}
                    />
                  </div>
                </button>
                <button
                  className="icon remove"
                  title="Remove book"
                  aria-label={'Remove ' + book.title}
                  onClick={() => setRemove(book)}
                >
                  <Trash2 size={16} />
                </button>
              </article>
            )
          })}
        </div>
      ) : (
        <div className="empty">
          {books.length ? (
            <>
              <Search />
              <h2>No matching books</h2>
              <button className="text-link" onClick={() => setQuery('')}>
                Clear search
              </button>
            </>
          ) : (
            <>
              <BookOpen size={40} />
              <h2>Start your library</h2>
              <p>Choose a book, set your bookmark and ask about a scene.</p>
              <button className="primary" onClick={() => file.current?.click()} disabled={!!busy}>
                <Upload size={18} /> Choose file
              </button>
            </>
          )}
        </div>
      )}
      <footer>
        <span>Drop an EPUB, FB2, text PDF or TXT here · 32 MB max</span>
        <span>Books and conversations stay on this device.</span>
      </footer>
    </section>
  )

  return (
    <>
      <header>
        <div className="top">
          <a href="#library" className="brand">
            <img src="/mark.svg" width="35" alt="" />
            Marginalia
          </a>
          <nav>
            {pages.map((p) => (
              <a key={p.route} href={'#' + p.route} aria-current={p === page ? 'page' : undefined}>
                <p.icon size={17} />
                {p.name}
              </a>
            ))}
          </nav>
          <span className="local">
            <HardDrive size={16} /> Local only
          </span>
        </div>
      </header>
      <main>
        {error && (
          <div role="alert">
            {error}
            <button className="icon" aria-label="Dismiss" onClick={() => setError('')}>
              <X size={18} />
            </button>
          </div>
        )}
        {busy && <Loading label={'Indexing ' + busy + ' locally. Large books can take several minutes.'} />}
        <Suspense fallback={<Loading label="Opening…" />}>
          {page.route === 'evaluation' ? (
            <Evaluation />
          ) : page.route === 'report' ? (
            <Research />
          ) : loading ? (
            <Loading label="Loading library…" />
          ) : page.route === 'assistant' && active ? (
            <Assistant
              key={active.id}
              book={active}
              books={books}
              open={open}
              update={(next) => setBooks((prev) => prev.map((b) => (b.id === next.id ? next : b)))}
            />
          ) : (
            library
          )}
        </Suspense>
      </main>
      {remove && (
        <Dialog title="Remove book?" close={() => setRemove(undefined)}>
          <p>
            This will remove {remove.title}, its index and its chat history from this library. The original
            file will stay on your device.
          </p>
          <div className="flex gap-3 mt-6 justify-end">
            <button className="secondary" onClick={() => setRemove(undefined)}>
              Cancel
            </button>
            <button className="primary danger" onClick={() => confirmRemoval(remove)}>
              Remove book
            </button>
          </div>
        </Dialog>
      )}
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
