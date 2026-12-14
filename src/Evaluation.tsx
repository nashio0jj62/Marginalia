import { useEffect, useState } from 'react'
import { ArrowRight, ChevronDown, Search } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Dialog, Loading, failure, pct, request } from './shared'

type Method = 'whole' | 'post' | 'pre' | 'hybrid'
const methods: Method[] = ['whole', 'post', 'pre', 'hybrid']
type Extra = 'last' | 'rerank'
const extended: (Method | Extra)[] = [...methods, 'last', 'rerank']
const labels = {
  last: 'Last only',
  rerank: 'MiniLM',
  whole: 'Baseline',
  post: 'Post-filter',
  pre: 'Pre-filter',
  hybrid: 'Hybrid',
}
type Ranked = { ids: string[]; hit: boolean; safe_hit: boolean; future: boolean }
type Case = {
  id: string
  question: string
  through: number
  book: number
  eligible_evidence: string[]
  rank_ms?: Record<Method, number[]>
  embedding_ms?: number
  rerank_ms?: number
} & Record<Method, Ranked> &
  Partial<Record<Extra, Ranked>>
type Dataset = { name: string; book: number; passages: number; rows: Case[] }
type Probe = {
  id: string
  question: string
  through: number
  book: number | 'pushkin'
  passed: boolean
  evidence: number | null
  reason: string
  exact_citation: boolean | null
}
type CI = { change_pp: number[] }
type Data = {
  studies: Dataset[]
  probes: Probe[]
  heldout: Probe[]
  intervals: Record<string, { safe_hit: CI }>
  controls: Record<string, { whole_to_hybrid: CI; hybrid_to_rerank: CI }>
}
function interval(ci: CI) {
  return ci.change_pp.map((x) => (x > 0 ? '+' : '') + x.toFixed(1)).join(' to ') + ' pp'
}
function percentile(values: number[], fraction: number) {
  const sorted = values.slice().sort((a, b) => a - b)
  const i = Math.ceil(fraction * sorted.length) - 1
  return fraction === 0.5 && sorted.length % 2 === 0 ? (sorted[i] + sorted[i + 1]) / 2 : sorted[i]
}
const short: Record<number, string> = { 11: 'Alice', 55: 'Oz', 120: 'Treasure Island' }

function Rankings({ row, show }: { row: Case; show: (id: string) => void }) {
  return (
    <div className="rankings">
      {extended.map(
        (m) =>
          row[m] && (
            <div key={m}>
              <strong>{labels[m]}</strong>
              <div>
                {row[m].ids.length
                  ? row[m].ids.map((id) => (
                      <button
                        key={id}
                        onClick={() => show(id)}
                        className={
                          row.eligible_evidence.includes(id)
                            ? 'gold'
                            : Number(id.split(':')[0]) > row.through
                              ? 'future'
                              : ''
                        }
                      >
                        {id}
                      </button>
                    ))
                  : 'No passages'}
              </div>
            </div>
          ),
      )}
      <p>
        Passage IDs show chapter and word offset. <b className="gold">Evidence</b>{' '}
        <b className="future">Later chapter</b> · Open any ID to read the sample text.
      </p>
    </div>
  )
}

export default function Evaluation() {
  const [data, setData] = useState<Data>()
  const [error, setError] = useState('')
  const [version, setVersion] = useState('pilot')
  const [book, setBook] = useState(0)
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState('')
  const [excerpt, setExcerpt] = useState<{ id: string; text: string }>()
  useEffect(() => {
    request<Data>('evaluation')
      .then(setData)
      .catch((e) => setError(failure(e)))
  }, [])
  if (error) return <div role="alert">{error}</div>
  if (!data) return <Loading label="Loading measured rankings…" />
  const sets = data.studies.filter((s) => s.name === version && (book ? s.book === book : s.book !== 120))
  const rows = sets.flatMap((s) => s.rows)
  const counts = methods.map((m) => {
    const count = (metric: keyof Omit<Ranked, 'ids'>) => rows.filter((r) => r[m][metric]).length
    return {
      name: labels[m],
      hit: count('hit'),
      safe: count('safe_hit'),
      future: count('future'),
      'Hit@5': (100 * count('hit')) / rows.length,
      'Safe Hit@5': (100 * count('safe_hit')) / rows.length,
    }
  })
  const shown = rows.filter(
    (r) =>
      ('' + r.id + ' ' + r.question).toLowerCase().includes(search.toLowerCase()) &&
      (filter === 'passed'
        ? r.hybrid.safe_hit
        : filter === 'missed'
          ? !r.hybrid.safe_hit
          : filter === 'changed'
            ? r.whole.safe_hit !== r.hybrid.safe_hit
            : filter === 'lost'
              ? r.pre.hit && !r.hybrid.hit
              : true),
  )
  const extra = !!rows[0].rerank
  const scope = book === 120 ? 'treasure' : version
  const control = extra && (book === 0 || book === 120) ? data.controls[scope] : undefined
  const ci =
    control?.whole_to_hybrid ??
    (book === 120
      ? data.intervals.treasure.safe_hit
      : book === 0 && ['app', 'pilot'].includes(version)
        ? data.intervals[version === 'app' ? 'application' : 'pilot'].safe_hit
        : undefined)
  const times = rows.flatMap((r) =>
    r.rank_ms && r.embedding_ms !== undefined
      ? [r.embedding_ms + percentile(r.rank_ms.hybrid, 0.5)]
      : r.rerank_ms !== undefined
        ? [r.rerank_ms]
        : [],
  )
  async function show(row: Case, id: string) {
    setExcerpt({ id, text: 'Loading…' })
    const text = await request<string>('evaluation/' + row.book + '/' + id.replace(':', '/')).catch(failure)
    setExcerpt((current) => (current?.id === id ? { id, text } : current))
  }

  return (
    <section className="study">
      <div className="page-head">
        <div>
          <h1>Evaluation</h1>
          <p>
            {rows.length} questions · {sets.reduce((n, s) => n + s.passages, 0)} passages · Retrieval only
          </p>
        </div>
        <div className="filters">
          <select
            aria-label="Experiment"
            value={version}
            onChange={(e) => {
              setVersion(e.target.value)
              if (book === 120) setBook(0)
              setOpen('')
            }}
          >
            <option value="pilot">Original pilot</option>
            <option value="replay">Pilot replay</option>
            <option value="app">Application run</option>
            <option value="main">Ranking controls</option>
            <option value="matched">Paired · Original</option>
            <option value="delayed">Paired · 3 chapters later</option>
          </select>
          <select
            aria-label="Evaluation books"
            value={book}
            onChange={(e) => {
              const n = +e.target.value
              setBook(n)
              if (n === 120) setVersion(extra ? 'main' : 'app')
              setOpen('')
            }}
          >
            <option value={0}>Alice &amp; Oz</option>
            <option value={11}>Alice</option>
            <option value={55}>Oz</option>
            <option value={120}>Treasure Island</option>
          </select>
        </div>
      </div>
      <div className="results">
        <div className="chart">
          <ResponsiveContainer width="100%" height={235}>
            <BarChart data={counts} barCategoryGap="25%" margin={{ top: 8, left: -20, right: 8 }}>
              <CartesianGrid vertical={false} stroke="#e0dfd6" />
              <XAxis dataKey="name" axisLine={false} tickLine={false} tickMargin={9} interval={0} />
              <YAxis domain={[0, 100]} unit="%" axisLine={false} tickLine={false} />
              <Tooltip formatter={(v) => Number(v).toFixed(1) + '%'} cursor={{ fill: '#e8e9de' }} />
              <Legend verticalAlign="bottom" iconType="square" wrapperStyle={{ paddingTop: 12 }} />
              <Bar dataKey="Hit@5" fill="#bca67e" radius={[3, 3, 0, 0]} isAnimationActive={false} />
              <Bar dataKey="Safe Hit@5" fill="#205d49" radius={[3, 3, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="comparison">
          <h2>
            Baseline <ArrowRight size={18} /> Hybrid
          </h2>
          {(['safe', 'hit'] as const).map((field) => {
            const base = counts[0][field],
              next = counts[3][field]
            return (
              <div key={field}>
                <span>{field === 'safe' ? 'Safe Hit@5' : 'Hit@5'}</span>
                <strong>
                  {pct(base / rows.length)} → {pct(next / rows.length)}
                </strong>
                <em>
                  {base
                    ? (next > base ? '+' : '') + pct((next - base) / base) + ' relative'
                    : 'Relative gain undefined'}
                </em>
              </div>
            )
          })}
          <p>
            Queries with later text fell from {counts[0].future} to {counts[3].future}. A safe hit needs the
            evidence and no later passages.
          </p>
        </div>
      </div>
      {(ci || times.length > 0) && (
        <div className="uncertainty">
          {ci && (
            <span>
              Safe Hit@5 change · 95% CI <b>{interval(ci)}</b>
            </span>
          )}
          {times.length > 0 && (
            <span>
              {extra ? 'MiniLM ranking' : 'Hybrid retrieval'} · p50 / p95{' '}
              <b>
                {percentile(times, 0.5).toFixed(1)} / {percentile(times, 0.95).toFixed(1)} ms
              </b>
            </span>
          )}
        </div>
      )}
      {extra && (
        <section className="controls">
          <h2>Bookmark sensitivity</h2>
          <p>
            {version === 'delayed'
              ? 'Same questions, three chapters later. Last-chapter search cannot reach the labeled passages.'
              : version === 'matched'
                ? 'These questions also have room to move the bookmark three chapters ahead.'
                : book === 120
                  ? 'Half of these questions need evidence from an earlier chapter.'
                  : 'Every labeled passage is in the last completed chapter.'}{' '}
            MiniLM rescores up to 20 hybrid results.
          </p>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Safe hits</th>
                  {extended.map((m) => (
                    <th key={m}>{labels[m]}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Top five</td>
                  {extended.map((m) => (
                    <td key={m}>
                      {rows.filter((r) => r[m]?.safe_hit).length}/{rows.length}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          {control && (
            <p>
              Hybrid to MiniLM · 95% paired interval <strong>{interval(control.hybrid_to_rerank)}</strong>
            </p>
          )}
        </section>
      )}
      <div className="case-head">
        <h2>Question explorer</h2>
        <div className="filters">
          <label className="search">
            <Search size={16} />
            <input
              aria-label="Find question"
              placeholder="ID or question"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          <select aria-label="Outcome" value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="all">All outcomes</option>
            <option value="passed">Hybrid safe hits</option>
            <option value="missed">Hybrid misses</option>
            <option value="changed">Changed vs. baseline</option>
            <option value="lost">Lost vs. pre-filter</option>
          </select>
        </div>
      </div>
      <p className="fine warning">
        Research examples may reveal events beyond your bookmark. The two outcome columns use Safe Hit@5.
      </p>
      <div className="case-row headings">
        <span>ID</span>
        <span>Book · Bookmark</span>
        <span>Question</span>
        <span>Baseline</span>
        <span>Hybrid</span>
      </div>
      {shown.map((r) => (
        <div className="case" key={r.id}>
          <button
            className="case-row"
            aria-expanded={open === r.id}
            onClick={() => setOpen(open === r.id ? '' : r.id)}
          >
            <span>{r.id}</span>
            <span>
              {short[r.book]} · {r.through}
            </span>
            <strong>{r.question}</strong>
            {[r.whole, r.hybrid].map((s, i) => (
              <span key={i} className={s.safe_hit ? 'pass' : 'miss'}>
                <small>{i ? 'Hybrid' : 'Baseline'} </small>
                {s.safe_hit ? 'Hit' : s.future ? 'Unsafe' : 'Miss'}
              </span>
            ))}
            <ChevronDown size={17} />
          </button>
          {open === r.id && <Rankings row={r} show={(id) => show(r, id)} />}
        </div>
      ))}
      {!shown.length && <p className="py-8">No matching questions. Try another filter.</p>}
      <Checks probes={data.heldout} title="Russian edition · Control" />
      <Checks probes={data.probes} title="Three novels · Development" />
      {excerpt && (
        <Dialog title={'Research passage ' + excerpt.id} close={() => setExcerpt(undefined)}>
          <p className="passage">{excerpt.text}</p>
        </Dialog>
      )}
    </section>
  )
}

function Checks({ probes, title }: { probes: Probe[]; title: string }) {
  const missing = probes.filter((p) => !p.evidence)
  const future = probes.filter((p) => p.evidence && p.evidence > p.through)
  const available = probes.filter((p) => p.evidence && p.evidence <= p.through)
  const cited = probes.filter((p) => p.exact_citation !== null)

  return (
    <details className="probes">
      <summary>
        {title} · {probes.length} prompts
      </summary>
      <p>
        {available.filter((p) => p.passed).length}/{available.length} answers matched the expected chapter
        and terms. {future.filter((p) => p.passed).length}/{future.length} future questions and{' '}
        {missing.filter((p) => p.passed).length}/{missing.length} unsupported questions were refused.{' '}
        {cited.filter((p) => p.exact_citation).length}/{cited.length} returned citations matched the
        original text.
      </p>
      {probes.map((p) => (
        <div key={p.id}>
          <span>
            {p.id} · {p.book === 'pushkin' ? 'Pushkin' : short[p.book]} · {p.through}
          </span>
          <span>{p.question}</span>
          <span className={p.passed ? 'pass' : 'miss'}>
            {p.passed ? 'Pass' : 'Fail'} · {p.reason}
          </span>
        </div>
      ))}
    </details>
  )
}
