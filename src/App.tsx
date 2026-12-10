import { useMemo, useState } from "react"

type TokenRow = {
  lexeme: string
  token: string
  line: number
  column: number
  message?: string
  isError: boolean
}

type ApiToken = {
  type: string
  lexeme: string
  line: number
  column: number
  value: unknown
}

type AnalyzeResponse = {
  tokens: ApiToken[]
  errors: ApiToken[]
}

const sampleCode = `let distance = 100m;
let time = 9.5s;
let speed = distance / time;

print("Distance:", distance);
print("Time:", time);
print("Speed:", speed);`

function StarIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m12 1 3 8h8l-6 5 2 8-7-4.5L5 22l2-8-6-5h8Z" fill="currentColor" />
    </svg>
  )
}

function Lights() {
  const colors = ["#FFC20E", "#FFFFFF", "#3DBB6E", "#FF5A5F"]
  return (
    <svg className="lights" viewBox="0 0 1280 70" preserveAspectRatio="xMidYMin slice" aria-hidden="true">
      <path d="M0 10Q107 56 213 10Q320 56 426 10Q533 56 639 10Q746 56 852 10Q959 56 1065 10Q1172 56 1278 10" fill="none" stroke="#23130f" strokeWidth="3" />
      {Array.from({ length: 24 }, (_, i) => {
        const x = Math.floor(i / 4) * 213 + (i % 4) * 53.25
        const y = [10, 27, 33, 27][i % 4]
        return (
          <g key={i}>
            <rect x={x - 3} y={y - 2} width="6" height="7" fill="#23130f" />
            <ellipse cx={x} cy={y + 12} rx="14" ry="16" fill={colors[i % 4]} opacity=".18" />
            <ellipse cx={x} cy={y + 12} rx="7" ry="10" fill={colors[i % 4]} />
          </g>
        )
      })}
    </svg>
  )
}

type ParseResponse =
  | { success: true; error: null }
  | { success: false; error: { phase: string; line: number; message: string } }

function ParserScreen({ onBack }: { onBack: () => void }) {
  const [source, setSource] = useState(sampleCode)
  const [result, setResult] = useState<ParseResponse | null>(null)
  const [busy, setBusy] = useState(false)
  const [requestError, setRequestError] = useState("")

  function editSource(value: string) {
    setSource(value)
    setResult(null)
    setRequestError("")
  }

  async function analyzeParser() {
    if (busy) return
    setBusy(true)
    setResult(null)
    setRequestError("")
    try {
      const response = await fetch("/api/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ source }),
      })
      if (!response.ok) throw new Error(`Analyzer returned ${response.status}`)
      setResult(await response.json() as ParseResponse)
    } catch (error) {
      setRequestError(error instanceof Error ? error.message : "Could not reach the analyzer")
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="app-shell">
      <Lights />
      <header className="topbar">
        <div className="brand">
          <StarIcon />
          <div><h1>SML Parser</h1><p>Standard Measurement Language · Merry Christmas</p></div>
        </div>
        <div className="header-actions">
          <button className="sample-button" type="button" onClick={onBack} disabled={busy}>Lexer</button>
          <button className="sample-button" type="button" onClick={() => editSource(sampleCode)} disabled={busy}>Load sample</button>
          <button className="analyze-button" type="button" onClick={() => void analyzeParser()} disabled={busy}>{busy ? "Analyzing…" : "Analyze"}</button>
        </div>
      </header>
      <main className="workspace">
        <section className="source-column" aria-label="Parser source editor">
          <article className="panel editor-panel">
            <div className="panel-header"><h2>Letter to the Compiler</h2><span className="filename">main.sml</span></div>
            <div className="editor">
              <div className="editor-body">
                <div className="line-numbers" aria-hidden="true">
                  {source.split("\n").map((_, index) => <span key={index}>{index + 1}</span>)}
                </div>
                <textarea aria-label="Parser source code" value={source} disabled={busy} onChange={(event) => editSource(event.target.value)} onKeyDown={(event) => {
                  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") void analyzeParser()
                }} spellCheck={false} wrap="off" />
              </div>
            </div>
            <div className="actions">
              <button className="clear-button" type="button" onClick={() => editSource("")} disabled={busy}>Clear</button>
              <span className="shortcut">Ctrl + Enter to analyze</span>
            </div>
          </article>
        </section>
        <section className="results-column" aria-label="Parser results" aria-busy={busy}>
          <article className="panel results-panel">
            <div className="panel-header"><h2>Analysis result</h2></div>
            <div className="parser-result" role="status" aria-live="polite">
              {busy ? <h3>Analyzing source…</h3> : requestError ? (
                <><h3>Analyzer unavailable</h3><p>{requestError}</p><p>Try analyzing again.</p></>
              ) : result?.success ? (
                <><div className="empty-icon"><StarIcon /></div><h3>Syntax analysis successful.</h3><p>Semantic analysis successful.</p></>
              ) : result && !result.success ? (
                <><h3>{result.error.phase} error</h3><p className="parser-error-line">Line {result.error.line}</p><p>{result.error.message}</p></>
              ) : (
                <><div className="empty-icon"><StarIcon /></div><h3>Ready to analyze</h3><p>Analyze your source to check syntax and static semantics.</p></>
              )}
            </div>
          </article>
        </section>
      </main>
      <footer className="holiday-footer"><svg viewBox="0 0 1280 110" preserveAspectRatio="none" aria-hidden="true"><path d="M0 40Q80 10 160 36T320 34T480 38T640 30T800 40T960 32T1120 38T1280 30V110H0Z" fill="#fff8ec" /></svg></footer>
    </div>
  )
}

export default function App() {
  const [screen, setScreen] = useState<"lexer" | "parser">("lexer")
  const [view, setView] = useState<"all" | "errors" | "json">("all")
  const [code, setCode] = useState(sampleCode)
  const [rows, setRows] = useState<TokenRow[]>([])
  const [hasAnalyzed, setHasAnalyzed] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [requestError, setRequestError] = useState("")
  const lineCount = useMemo(() => code.split("\n").length, [code])
  const errorCount = rows.filter((row) => row.isError).length
  const analyze = async () => {
    setIsAnalyzing(true)
    setRequestError("")
    try {
      const response = await fetch("/api/tokenize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ source: code, keepComments: false }),
      })
      if (!response.ok) throw new Error(`Analyzer returned ${response.status}`)
      const result = (await response.json()) as AnalyzeResponse
      const nextRows = [...result.tokens, ...result.errors]
        .sort((a, b) => a.line - b.line || a.column - b.column)
        .map((item) => ({
          lexeme: item.lexeme,
          token: item.type,
          line: item.line,
          column: item.column,
          message:
            item.type === "ERR" && typeof item.value === "string"
              ? item.value
              : undefined,
          isError: item.type === "ERR",
        }))
      setRows(nextRows)
      setHasAnalyzed(true)
    } catch (error) {
      setRows([])
      setRequestError(
        error instanceof Error ? error.message : "Could not reach the analyzer",
      )
    } finally {
      setIsAnalyzing(false)
    }
  }

  const clear = () => {
    setCode("")
    setRows([])
    setHasAnalyzed(false)
    setRequestError("")
  }

  const visibleRows = view === "errors" ? rows.filter((row) => row.isError) : rows

  if (screen === "parser") return <ParserScreen onBack={() => setScreen("lexer")} />

  return (
    <div className="app-shell">
      <Lights />
      <div className="snowflakes" aria-hidden="true">
        {[5, 12, 19, 26, 7, 93, 88, 96, 82, 91, 48, 59].map((left, i) => (
          <i key={i} style={{ left: `${left}%`, top: 100 + (i * 97) % 620, width: 4 + i % 3 * 2, height: 4 + i % 3 * 2 }} />
        ))}
      </div>
      <header className="topbar">
        <div className="brand">
          <StarIcon />
          <div>
            <h1>SML Lexer</h1>
            <p>Standard Measurement Language · Merry Christmas</p>
          </div>
        </div>
        <div className="header-actions">
          <button className="sample-button" type="button" onClick={() => setScreen("parser")} disabled={isAnalyzing}>Parser</button>
          <span className="holiday-chip">Happy Holidays</span>
          <button className="sample-button" type="button" onClick={() => setCode(sampleCode)}>Load sample</button>
          <button className="analyze-button" type="button" onClick={() => void analyze()} disabled={isAnalyzing}>
            {isAnalyzing ? "Unwrapping…" : "Unwrap Tokens"}
          </button>
        </div>
      </header>

      <main className="workspace">
        <section className="source-column" aria-label="Source editor">
          <article className="panel editor-panel">
            <div className="panel-header">
              <h2>Letter to the Compiler</h2>
              <span className="filename">main.sml</span>
            </div>
            <div className="editor">
              <div className="editor-body">
                <div className="line-numbers" aria-hidden="true">
                  {Array.from({ length: lineCount }, (_, index) => <span key={index}>{index + 1}</span>)}
                </div>
                <textarea
                  aria-label="Source code"
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  onKeyDown={(event) => {
                    if ((event.ctrlKey || event.metaKey) && event.key === "Enter")
                      void analyze()
                  }}
                  placeholder="// Enter your programming language here..."
                  spellCheck={false}
                  wrap="off"
                />
              </div>
              <div className="editor-footer">
                <span>{lineCount} {lineCount === 1 ? "line" : "lines"}</span>
                <span>{code.length} characters</span>
              </div>
            </div>
            <div className="actions">
              <button className="clear-button" type="button" onClick={clear}>Clear</button>
              <span className="shortcut">Ctrl + Enter to unwrap</span>
            </div>
          </article>
          <article className="panel naughty-panel" aria-live="polite">
            <svg className="coal" viewBox="0 0 52 52" aria-hidden="true">
              <polygon points="26,4 40,10 48,26 40,44 24,48 10,40 4,24 12,10" fill="#1A1A1A" />
              <polygon points="26,12 34,16 36,26 30,34 20,32 16,22" fill="#3A3A3A" />
            </svg>
            <div>
              <h2>Naughty List · {errorCount} {errorCount === 1 ? "error" : "errors"}</h2>
              <p>{requestError ? "Analyzer unavailable. Try analyzing again." : !hasAnalyzed ? "Unwrap your tokens to check for lexical errors." : errorCount ? "See the Naughty List for error locations and details." : "No lexical errors in the last analysis."}</p>
            </div>
          </article>
          {requestError && <p className="request-error" role="alert">{requestError}</p>}
        </section>

        <section className="results-column" aria-label="Analysis results">
          <div className="stats">
            <div className="panel gift gift-gold"><span className="ribbon" aria-hidden="true" /><span>Tokens</span><strong>{rows.length - errorCount}</strong></div>
            <div className="panel gift gift-green"><span className="ribbon" aria-hidden="true" /><span>Source lines</span><strong>{lineCount}</strong></div>
            <div className="panel gift gift-coal"><span className="ribbon" aria-hidden="true" /><span>Naughty List</span><strong>{errorCount}</strong></div>
          </div>
          <article className="panel results-panel">
            <div className="result-views" role="group" aria-label="Result view">
              <button type="button" aria-pressed={view === "all"} onClick={() => setView("all")}>All Tokens</button>
              <button type="button" aria-pressed={view === "errors"} onClick={() => setView("errors")}>Naughty List</button>
              <button type="button" aria-pressed={view === "json"} onClick={() => setView("json")}>JSON</button>
            </div>
            {view === "json" ? (
              <pre className="json-output" aria-label="Displayed token rows as JSON">{JSON.stringify(rows, null, 2)}</pre>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th scope="col">Line:Col</th><th scope="col">Type</th><th scope="col">Lexeme</th><th scope="col">Detail</th></tr></thead>
                  <tbody>
                    {visibleRows.map((row, index) => (
                      <tr className={row.isError ? "error-row" : undefined} key={`${row.line}-${row.column}-${index}`}>
                        <td className="row-number">{row.line}:{row.column}</td>
                        <td><span className={`token-pill ${row.isError ? "error-token" : row.token.startsWith("KW_") ? "keyword-token" : row.token === "ID" ? "identifier-token" : ""}`}>{row.token}</span></td>
                        <td><code>{row.lexeme}</code></td>
                        <td className="token-detail">{row.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {visibleRows.length === 0 && (
                  <div className="empty-state" role="status">
                    <div className="empty-icon"><StarIcon /></div>
                    <h3>{requestError ? "Analyzer unavailable" : !hasAnalyzed ? "Ready to unwrap" : view === "errors" ? "No lexical errors" : "No tokens found"}</h3>
                    <p>{requestError || (hasAnalyzed ? view === "errors" ? "The last analysis returned no lexical errors." : "Add source code and try again." : "Your lexemes and tokens will appear here after analysis.")}</p>
                  </div>
                )}
              </div>
            )}
          </article>
        </section>
      </main>
      <footer className="holiday-footer">
        <svg viewBox="0 0 1280 110" preserveAspectRatio="none" aria-hidden="true"><path d="M0 40Q80 10 160 36T320 34T480 38T640 30T800 40T960 32T1120 38T1280 30V110H0Z" fill="#fff8ec" /></svg>
      </footer>
    </div>
  )
}
