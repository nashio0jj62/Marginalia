import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowUp, BookOpenText, Bookmark, CornerDownRight, ShieldCheck } from 'lucide-react'
import { Cover, Dialog, Loading, failure, request, type Book } from './shared'

type Source = { chapter: number; id: string; text: string; start: number; end: number }
type Turn = {
  through: number
  question: string
  answer: string
  source: Source | null
  retrieval_ms: number
}
type Props = { book: Book; books: Book[]; open: (key: string) => void; update: (book: Book) => void }

function suggestions(book: Book) {
  if (book.sample === 11)
    return [
      ...(book.progress >= 2 ? ['What did the frightened Rabbit leave behind as he ran away?'] : []),
      'What was supposed to be inside the jar Alice picked up while falling?',
      'Why did Alice follow the Rabbit?',
    ]
  if (book.sample === 55)
    return [
      'Who kept Dorothy cheerful on the gray prairie in Kansas?',
      ...(book.progress >= 5 ? ['Where did the motionless Woodman tell Dorothy to find the oil can?'] : []),
    ]
  if (book.sample === 120)
    return [
      'What reward did the lodger offer Jim for keeping watch each month?',
      ...(book.progress >= 2 ? ['What was missing from the pale visitor’s left hand?'] : []),
    ]
  return [
    'Where does the story begin?',
    'Who is introduced at the beginning?',
    'Find a passage that describes the setting.',
  ]
}

export default function Assistant({ book, books, open, update }: Props) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [text, setText] = useState('')
  const [pending, setPending] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [source, setSource] = useState<Source>()
  const scroll = useRef<HTMLDivElement>(null)
  const path = 'books/' + book.id
  const unit = book.unit.toLowerCase()
  const locked = !book.progress || !!pending || saving

  useEffect(() => {
    let current = true
    request<Turn[]>(path + '/chat')
      .then((t) => {
        if (current) setTurns(t)
      })
      .catch((e) => setError(failure(e)))
    return () => {
      current = false
    }
  }, [path, book.progress])
  useEffect(() => {
    if (scroll.current) scroll.current.scrollTop = scroll.current.scrollHeight
  }, [pending, turns])

  async function mark(through: number) {
    setError('')
    setSaving(true)
    try {
      const next = await request<Book>(path + '/bookmark', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ through }),
      })
      setTurns([])
      update(next)
    } catch (e) {
      setError(failure(e))
    } finally {
      setSaving(false)
    }
  }

  async function send(e: FormEvent) {
    e.preventDefault()
    if (!text.trim() || locked) return
    setError('')
    setPending(text)
    setText('')
    try {
      const turn = await request<Turn>(path + '/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text, through: book.progress }),
      })
      setTurns((prev) => [...prev, turn])
    } catch (e) {
      setText(text)
      setError(failure(e))
    } finally {
      setPending('')
    }
  }

  return (
    <section className="reader">
      <aside>
        <a className="text-link back" href="#library">
          <ArrowLeft size={16} /> My Library
        </a>
        <Cover book={book} />
        <div className="identity">
          <h2>{book.title}</h2>
          <p>{book.author || 'Unknown author'}</p>
        </div>
        <select
          aria-label="Switch book"
          value=""
          onChange={(e) => open(e.target.value)}
          disabled={!!pending || saving}
        >
          <option hidden disabled value="">
            Switch book
          </option>
          {books.map((b) => (
            <option key={b.id} value={b.id}>
              {b.title}
            </option>
          ))}
        </select>
        <label className="mark">
          <span>
            <Bookmark size={16} />
            {book.unit === 'Book' ? 'Reading status' : 'Last completed ' + unit}
          </span>
          <select
            value={book.progress}
            disabled={!!pending || saving}
            onChange={(e) => mark(Number(e.target.value))}
          >
            <option value="0">Not started</option>
            {Array.from({ length: book.total }, (_, i) => (
              <option key={i} value={i + 1}>
                {book.unit === 'Book' ? 'Finished book' : book.unit + ' ' + (i + 1) + ' of ' + book.total}
              </option>
            ))}
          </select>
        </label>
        <p className="hint">
          {book.unit === 'Book'
            ? 'No chapter breaks found. Only enable answers after finishing the entire book.'
            : book.unit === 'Page'
              ? 'No clear chapters found. Use the physical PDF page number.'
              : 'Count chapters in this edition, including any separate front matter.'}
        </p>
      </aside>
      <div className="chat">
        <div className="chat-head">
          <h1>Reading Assistant</h1>
          <span className="protect">
            <ShieldCheck size={17} />
            {book.progress
              ? book.unit === 'Book'
                ? 'Whole book'
                : 'Through ' + unit + ' ' + book.progress
              : 'No pages shared'}
          </span>
        </div>
        <div className="conversation" ref={scroll} aria-live="polite">
          {!turns.length && !pending && (
            <div className="prompts">
              <BookOpenText size={36} strokeWidth={1.4} />
              <h2>{book.progress ? 'What would you like to recall?' : 'Set your bookmark first'}</h2>
              <p>
                {book.progress
                  ? 'Ask in English or Russian. Answers quote the original text.'
                  : 'Choose how far you’ve read to make passages available.'}
              </p>
              {!locked && (
                <div>
                  {suggestions(book).map((q) => (
                    <button
                      key={q}
                      onClick={() => {
                        setText(q)
                        document.querySelector('textarea')?.focus()
                      }}
                    >
                      <CornerDownRight size={16} />
                      {q}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
          {turns
            .filter((t) => t.through <= book.progress)
            .map((turn, i) => (
              <div className="turn" key={i}>
                <div className="question">{turn.question}</div>
                <div className="answer">
                  {turn.source ? (
                    <>
                      <blockquote>{turn.answer}</blockquote>
                      <button className="text-link" onClick={() => setSource(turn.source!)}>
                        <BookOpenText size={16} />
                        {book.unit} {turn.source.chapter} · Open passage
                      </button>
                    </>
                  ) : (
                    <p>{turn.answer}</p>
                  )}
                </div>
              </div>
            ))}
          {pending && (
            <>
              <div className="question">{pending}</div>
              <Loading label="Searching and verifying the passage…" />
            </>
          )}
        </div>
        {error && <div role="alert">{error}</div>}
        <form className="composer" onSubmit={send}>
          <textarea
            value={text}
            rows={2}
            maxLength={800}
            disabled={locked}
            aria-label="Ask about this book"
            placeholder={
              book.progress ? 'Ask a question or describe a scene…' : 'Set a bookmark to ask a question'
            }
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) send(e)
            }}
          />
          <button className="primary" aria-label="Send question" disabled={locked || !text.trim()}>
            <ArrowUp size={21} />
          </button>
        </form>
        <p className="fine">
          Each question searches the book independently. Check the passage for context.
        </p>
      </div>
      {source && (
        <Dialog
          title={book.unit + ' ' + source.chapter + ' · Original passage'}
          close={() => setSource(undefined)}
        >
          <p className="passage">
            {source.text.slice(0, source.start)}
            <mark>{source.text.slice(source.start, source.end)}</mark>
            {source.text.slice(source.end)}
          </p>
          <p className="fine">
            {book.title} · Passage {source.id}
          </p>
        </Dialog>
      )}
    </section>
  )
}
