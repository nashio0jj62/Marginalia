import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import gfm from 'remark-gfm'
import { Download } from 'lucide-react'
import { failure, Loading, request } from './shared'

export default function Research() {
  const [md, setMd] = useState('')
  const [error, setError] = useState('')
  useEffect(() => {
    request<string>('report')
      .then(setMd)
      .catch((e) => setError(failure(e)))
  }, [])
  if (error) return <div role="alert">{error}</div>
  if (!md) return <Loading label="Opening the research report…" />
  const sections = md.split(/^## /m).slice(1)
  return (
    <section>
      <div className="page-head">
        <h1>Research Report</h1>
        <a className="secondary" href="/api/report" download="REPORT.md">
          <Download size={16} /> Markdown
        </a>
      </div>
      <div className="report">
        <aside>
          {sections.map((s, i) => (
            <button
              key={i}
              onClick={() =>
                document.getElementById('section-' + i)?.scrollIntoView({ behavior: 'instant' })
              }
            >
              {s.split('\n')[0]}
            </button>
          ))}
        </aside>
        <article>
          {sections.map((s, i) => (
            <section key={i} id={'section-' + i}>
              <Markdown
                remarkPlugins={[gfm]}
                components={{
                  table: ({ children }) => (
                    <div className="table-scroll">
                      <table>{children}</table>
                    </div>
                  ),
                  a: ({ href, children }) => (
                    <a
                      target="_blank"
                      rel="noreferrer"
                      href={
                        href?.startsWith('https://')
                          ? href
                          : 'https://github.com/nashio0jj62/Marginalia/blob/main/' + href
                      }
                    >
                      {children}
                    </a>
                  ),
                }}
              >
                {'## ' + s}
              </Markdown>
            </section>
          ))}
        </article>
      </div>
    </section>
  )
}
