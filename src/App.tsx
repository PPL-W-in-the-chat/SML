import { useLayoutEffect, useMemo, useRef, useState } from "react"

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

type Screen = "lexer" | "parser" | "semantics"

function SourceEditor({ label, value, onChange, onAnalyze, disabled = false, placeholder }: {
  label: string
  value: string
  onChange: (value: string) => void
  onAnalyze: () => void
  disabled?: boolean
  placeholder?: string
}) {
  const lineNumbers = useRef<HTMLDivElement>(null)

  return (
    <div className="editor-body">
      <div className="line-numbers" aria-hidden="true">
        <div ref={lineNumbers}>
          {value.split("\n").map((_, index) => <span key={index}>{index + 1}</span>)}
        </div>
      </div>
      <textarea
        aria-label={label}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        onScroll={(event) => {
          if (lineNumbers.current) lineNumbers.current.style.transform = `translateY(-${event.currentTarget.scrollTop}px)`
        }}
        onKeyDown={(event) => {
          if ((event.ctrlKey || event.metaKey) && event.key === "Enter") onAnalyze()
        }}
        placeholder={placeholder}
        spellCheck={false}
        wrap="off"
      />
    </div>
  )
}

function AnalyzerTabs({
  screen,
  onChange,
  disabled,
}: {
  screen: Screen
  onChange: (screen: Screen) => void
  disabled?: boolean
}) {
  return (
    <nav className="analyzer-tabs" role="tablist" aria-label="SML analyzers">
      {(["lexer", "parser", "semantics"] as const).map((tab) => (
        <button
          key={tab}
          type="button"
          role="tab"
          aria-selected={screen === tab}
          disabled={disabled}
          onClick={() => onChange(tab)}
        >
          {tab === "lexer" ? "Lexer" : tab === "parser" ? "Parser" : "Semantics"}
        </button>
      ))}
    </nav>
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

type AnalyzerOutput = {
  status: "passed" | "failed" | "blocked"
  [key: string]: unknown
}

type ParseError = { phase: string; line: number; column: number; endColumn: number; message: string; cause: string; suggestion: string; sourceLine: string }

type ParseResponse =
  | { success: true; error: null; errors: ParseError[]; grammars: string[]; parserOutput: AnalyzerOutput; semanticsOutput: AnalyzerOutput }
  | { success: false; error: ParseError; errors: ParseError[]; grammars: string[]; parserOutput: AnalyzerOutput; semanticsOutput: AnalyzerOutput }

function OutputPanel({ output, label }: { output: AnalyzerOutput | undefined; label: string }) {
  if (!output) {
    return <div className="empty-state"><h3>No {label.toLowerCase()} yet</h3><p>Analyze the source to see this output.</p></div>
  }
  return (
    <div className="analysis-output" role="tabpanel" aria-label={label}>
      <div className={`output-status output-${output.status}`}>{label} {output.status}</div>
      <pre>{JSON.stringify(output, null, 2)}</pre>
    </div>
  )
}

function DiagnosticPanel({ error }: { error: ParseError }) {
  const marker = `${" ".repeat(Math.max(0, error.column - 1))}^${"~".repeat(Math.max(0, Math.min(24, error.endColumn - error.column - 1)))}`
  return (
    <>
      <div className="diagnostic-badge">{error.phase} error</div>
      <h3>Line {error.line}, Column {error.column}</h3>
      {error.sourceLine && (
        <pre className="source-diagnostic" aria-label={`Error on line ${error.line}`}>
          <code>{error.sourceLine}</code>
          <code className="diagnostic-caret">{marker}</code>
        </pre>
      )}
      <p className="diagnostic-cause"><strong>Cause:</strong> {error.cause}</p>
      <p className="diagnostic-message">{error.message}</p>
      <p className="diagnostic-suggestion"><strong>How to fix:</strong> {error.suggestion}</p>
    </>
  )
}

function DiagnosticToggle({ checked, onChange }: { checked: boolean; onChange: (enabled: boolean) => void }) {
  return (
    <label className="diagnostic-toggle">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      Show one error at a time
    </label>
  )
}

function DiagnosticNavigation({ index, total, onChange }: { index: number; total: number; onChange: (index: number) => void }) {
  return (
    <nav className="diagnostic-navigation" aria-label="Error navigation">
      <button type="button" disabled={index === 0} onClick={() => onChange(index - 1)}>Back</button>
      <span aria-live="polite">Error {index + 1} of {total}</span>
      <button type="button" disabled={index === total - 1} onClick={() => onChange(index + 1)}>Next</button>
    </nav>
  )
}

function DiagnosticList({ errors, singleError, selectedIndex }: { errors: ParseError[]; singleError: boolean; selectedIndex: number }) {
  const visibleErrors = singleError ? errors.slice(selectedIndex, selectedIndex + 1) : errors

  return (
    <div className="diagnostic-list">
      {visibleErrors.map((error, index) => (
        <section className="diagnostic-item" key={`${error.line}-${error.column}-${singleError ? selectedIndex : index}`} aria-label={`Error ${(singleError ? selectedIndex : index) + 1} on line ${error.line}`}>
          <DiagnosticPanel error={error} />
        </section>
      ))}
    </div>
  )
}

function ParserScreen({
  onNavigate,
  source,
  onSourceChange,
}: {
  onNavigate: (screen: Screen) => void
  source: string
  onSourceChange: (source: string) => void
}) {
  const [result, setResult] = useState<ParseResponse | null>(null)
  const [parserView, setParserView] = useState<"diagnostics" | "parser" | "grammars">("diagnostics")
  const [singleError, setSingleError] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(0)
  const [busy, setBusy] = useState(false)
  const [requestError, setRequestError] = useState("")
  const diagnosticDetails = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    if (diagnosticDetails.current) diagnosticDetails.current.scrollTop = 0
  }, [selectedIndex, singleError, result, parserView])

  function editSource(value: string) {
    onSourceChange(value)
    setSelectedIndex(0)
    setResult(null)
    setRequestError("")
  }

  async function analyzeParser() {
    if (busy) return
    setBusy(true)
    setSelectedIndex(0)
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
          <AnalyzerTabs screen="parser" onChange={onNavigate} disabled={busy} />
          <button className="sample-button" type="button" onClick={() => editSource(sampleCode)} disabled={busy}>Load sample</button>
          <button className="analyze-button" type="button" onClick={() => void analyzeParser()} disabled={busy}>{busy ? "Analyzing…" : "Analyze"}</button>
        </div>
      </header>
      <main className="workspace">
        <section className="source-column" aria-label="Parser source editor">
          <article className="panel editor-panel">
            <div className="panel-header"><h2>Letter to the Compiler</h2><span className="filename">main.sml</span></div>
            <div className="editor">
              <SourceEditor label="Parser source code" value={source} disabled={busy} onChange={editSource} onAnalyze={analyzeParser} />
            </div>
            <div className="actions">
              <button className="clear-button" type="button" onClick={() => editSource("")} disabled={busy}>Clear</button>
              <span className="shortcut">Ctrl + Enter to analyze</span>
            </div>
          </article>
        </section>
        <section className="results-column" aria-label="Parser results" aria-busy={busy}>
          <article className="panel results-panel">
            <div className="panel-header">
              <h2>Analysis result</h2>
              {result && !result.success && <span className="diagnostic-count" aria-live="polite">{result.errors.length} {result.errors.length === 1 ? "error" : "errors"} reported</span>}
            </div>
            <div className="parser-result-toolbar">
              <div className="parser-result-tabs" role="tablist" aria-label="Parser result views">
                <button type="button" role="tab" aria-selected={parserView === "diagnostics"} onClick={() => setParserView("diagnostics")}>Diagnostics</button>
                <button type="button" role="tab" aria-selected={parserView === "parser"} onClick={() => setParserView("parser")}>Parser Output</button>
                <button type="button" role="tab" aria-selected={parserView === "grammars"} onClick={() => setParserView("grammars")}>Followed Grammars</button>
              </div>
              {parserView === "diagnostics" && result && !result.success && result.errors.length > 1 && (
                <>
                  {singleError && <DiagnosticNavigation index={selectedIndex} total={result.errors.length} onChange={setSelectedIndex} />}
                  <DiagnosticToggle checked={singleError} onChange={(enabled) => {
                    setSelectedIndex(0)
                    setSingleError(enabled)
                  }} />
                </>
              )}
            </div>
            {parserView === "diagnostics" ? (
              <div ref={diagnosticDetails} className="parser-result" role="status" aria-live="polite">
                {busy ? <h3>Analyzing source…</h3> : requestError ? (
                  <><h3>Analyzer unavailable</h3><p>{requestError}</p><p>Try analyzing again.</p></>
                ) : result?.success ? (
                  <><div className="empty-icon"><StarIcon /></div><h3>Syntax analysis successful.</h3><p>The parser accepted the source.</p></>
                ) : result && !result.success && result.error.phase === "Lexical" ? (
                  <><h3>Syntax analysis blocked</h3><p>Lexical analysis failed. Fix the unsupported character before parsing.</p><DiagnosticList key={String(singleError)} errors={result.errors} singleError={singleError} selectedIndex={selectedIndex} /></>
                ) : result && !result.success ? (
                  <DiagnosticList key={String(singleError)} errors={result.errors} singleError={singleError} selectedIndex={selectedIndex} />
                ) : (
                  <><div className="empty-icon"><StarIcon /></div><h3>Ready to analyze</h3><p>Analyze your source to check syntax and static semantics.</p></>
                )}
              </div>
            ) : parserView === "parser" ? (
              <OutputPanel output={result?.parserOutput} label="Parser Output" />
            ) : (
              <div className="grammar-result" role="tabpanel" aria-label="Followed grammars">
                {result?.grammars?.length ? (
                  <ol>
                    {result.grammars.map((grammar, index) => (
                      <li key={`${grammar}-${index}`}><code>{grammar}</code></li>
                    ))}
                  </ol>
                ) : (
                  <div className="empty-state">
                    <div className="empty-icon"><StarIcon /></div>
                    <h3>{busy ? "Analyzing source…" : result && !result.success && result.error.phase === "Lexical" ? "Syntax analysis blocked" : "No grammar trace yet"}</h3>
                    <p>{result && !result.success && result.error.phase === "Lexical" ? "Lexical analysis failed. Fix the unsupported character before parsing." : "Analyze valid or invalid source to see the grammar productions reached by the parser."}</p>
                  </div>
                )}
              </div>
            )}
          </article>
        </section>
      </main>
      <footer className="holiday-footer"><svg viewBox="0 0 1280 110" preserveAspectRatio="none" aria-hidden="true"><path d="M0 40Q80 10 160 36T320 34T480 38T640 30T800 40T960 32T1120 38T1280 30V110H0Z" fill="#fff8ec" /></svg></footer>
    </div>
  )
}

function SemanticsScreen({
  onNavigate,
  source,
  onSourceChange,
}: {
  onNavigate: (screen: Screen) => void
  source: string
  onSourceChange: (source: string) => void
}) {
  const [result, setResult] = useState<ParseResponse | null>(null)
  const [semanticsView, setSemanticsView] = useState<"diagnostics" | "semantics">("diagnostics")
  const [singleError, setSingleError] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(0)
  const [busy, setBusy] = useState(false)
  const [requestError, setRequestError] = useState("")
  const diagnosticDetails = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    if (diagnosticDetails.current) diagnosticDetails.current.scrollTop = 0
  }, [selectedIndex, singleError, result, semanticsView])

  function editSource(value: string) {
    onSourceChange(value)
    setSelectedIndex(0)
    setResult(null)
    setRequestError("")
  }

  async function analyzeSemantics() {
    if (busy) return
    setBusy(true)
    setSelectedIndex(0)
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

  const semanticErrors = result && !result.success && result.error.phase === "Semantic"
    ? result.errors
    : null
  const blockedErrors = result && !result.success && (result.error.phase === "Syntax" || result.error.phase === "Lexical")
    ? result.errors
    : null

  return (
    <div className="app-shell">
      <Lights />
      <header className="topbar">
        <div className="brand">
          <StarIcon />
          <div><h1>SML Semantics</h1><p>Standard Measurement Language · Merry Christmas</p></div>
        </div>
        <div className="header-actions">
          <AnalyzerTabs screen="semantics" onChange={onNavigate} disabled={busy} />
          <button className="sample-button" type="button" onClick={() => editSource(sampleCode)} disabled={busy}>Load sample</button>
          <button className="analyze-button" type="button" onClick={() => void analyzeSemantics()} disabled={busy}>{busy ? "Analyzing…" : "Analyze"}</button>
        </div>
      </header>
      <main className="workspace">
        <section className="source-column" aria-label="Semantics source editor">
          <article className="panel editor-panel">
            <div className="panel-header"><h2>Letter to the Semantics Engine</h2><span className="filename">main.sml</span></div>
            <div className="editor">
              <SourceEditor label="Semantics source code" value={source} disabled={busy} onChange={editSource} onAnalyze={analyzeSemantics} />
            </div>
            <div className="actions">
              <button className="clear-button" type="button" onClick={() => editSource("")} disabled={busy}>Clear</button>
              <span className="shortcut">Ctrl + Enter to analyze</span>
            </div>
          </article>
        </section>
        <section className="results-column" aria-label="Semantics results" aria-busy={busy}>
          <article className="panel results-panel">
            <div className="panel-header">
              <h2>Semantics result</h2>
              {result && !result.success && <span className="diagnostic-count" aria-live="polite">{result.errors.length} {result.errors.length === 1 ? "error" : "errors"} reported</span>}
            </div>
            <div className="parser-result-toolbar">
              <div className="parser-result-tabs" role="tablist" aria-label="Semantics result views">
                <button type="button" role="tab" aria-selected={semanticsView === "diagnostics"} onClick={() => setSemanticsView("diagnostics")}>Diagnostics</button>
                <button type="button" role="tab" aria-selected={semanticsView === "semantics"} onClick={() => setSemanticsView("semantics")}>Semantics Output</button>
              </div>
              {semanticsView === "diagnostics" && result && !result.success && result.errors.length > 1 && (
                <>
                  {singleError && <DiagnosticNavigation index={selectedIndex} total={result.errors.length} onChange={setSelectedIndex} />}
                  <DiagnosticToggle checked={singleError} onChange={(enabled) => {
                    setSelectedIndex(0)
                    setSingleError(enabled)
                  }} />
                </>
              )}
            </div>
            {semanticsView === "diagnostics" ? (
              <div ref={diagnosticDetails} className="parser-result" role="status" aria-live="polite">
                {busy ? <h3>Checking static semantics…</h3> : requestError ? (
                  <><h3>Analyzer unavailable</h3><p>{requestError}</p><p>Try analyzing again.</p></>
                ) : result?.success ? (
                  <><div className="semantic-pass"><StarIcon /></div><h3>Semantic analysis successful.</h3><p>All static semantic checks passed.</p></>
                ) : semanticErrors ? (
                  <DiagnosticList key={String(singleError)} errors={semanticErrors} singleError={singleError} selectedIndex={selectedIndex} />
                ) : blockedErrors ? (
                  <><h3>Semantic analysis blocked</h3><p>{blockedErrors[0].phase === "Lexical" ? "Lexical analysis failed, so parsing and semantic analysis could not run. Fix the unsupported character first." : "Syntax analysis failed. Fix the syntax errors before checking semantics."}</p><DiagnosticList key={String(singleError)} errors={blockedErrors} singleError={singleError} selectedIndex={selectedIndex} /></>
                ) : (
                  <><div className="empty-icon"><StarIcon /></div><h3>Ready to check semantics</h3><p>Analyze source to validate types, units, scopes, assignments, and control flow.</p></>
                )}
              </div>
            ) : (
              <OutputPanel output={result?.semanticsOutput} label="Semantics Output" />
            )}
          </article>
        </section>
      </main>
      <footer className="holiday-footer"><svg viewBox="0 0 1280 110" preserveAspectRatio="none" aria-hidden="true"><path d="M0 40Q80 10 160 36T320 34T480 38T640 30T800 40T960 32T1120 38T1280 30V110H0Z" fill="#fff8ec" /></svg></footer>
    </div>
  )
}

export default function App() {
  const [screen, setScreen] = useState<Screen>("lexer")
  const [code, setCode] = useState(sampleCode)
  const [view, setView] = useState<"all" | "errors" | "json">("all")
  const [rows, setRows] = useState<TokenRow[]>([])
  const [hasAnalyzed, setHasAnalyzed] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [requestError, setRequestError] = useState("")
  const lineCount = useMemo(() => code.split("\n").length, [code])
  const errorCount = rows.filter((row) => row.isError).length
  const updateSource = (value: string) => {
    setCode(value)
    setRows([])
    setHasAnalyzed(false)
    setRequestError("")
  }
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

  if (screen === "parser") return <ParserScreen onNavigate={setScreen} source={code} onSourceChange={updateSource} />
  if (screen === "semantics") return <SemanticsScreen onNavigate={setScreen} source={code} onSourceChange={updateSource} />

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
          <AnalyzerTabs screen="lexer" onChange={setScreen} disabled={isAnalyzing} />
          <span className="holiday-chip">Happy Holidays</span>
          <button className="sample-button" type="button" onClick={() => updateSource(sampleCode)}>Load sample</button>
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
              <SourceEditor label="Source code" value={code} onChange={updateSource} onAnalyze={analyze} placeholder="// Enter your programming language here..." />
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
                  <thead><tr><th scope="col">Line:Col</th><th scope="col">Token</th><th scope="col">Lexeme</th><th scope="col">Detail</th></tr></thead>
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
