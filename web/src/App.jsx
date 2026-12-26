import { useState } from "react";
import { GlassButton } from "@/components/liquid-glass";
import WaterBackground from "./WaterBackground.jsx";

const TONES = [
  { id: "Auto", label: "Auto" },
  { id: "Strict", label: "Strict" },
  { id: "Fun", label: "Fun" },
  { id: "Warm", label: "Warm" },
];

function wordCount(text) {
  return text.trim() ? text.trim().split(/\s+/).length : 0;
}

async function readStream(response, onUpdate) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (!line.trim()) continue;
      onUpdate(JSON.parse(line));
    }
  }

  if (buffer.trim()) {
    onUpdate(JSON.parse(buffer));
  }
}

export default function App() {
  const [companyName, setCompanyName] = useState("");
  const [roleDescription, setRoleDescription] = useState("");
  const [personalReason, setPersonalReason] = useState("");
  const [tone, setTone] = useState("Auto");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [answers, setAnswers] = useState([]);
  const [facts, setFacts] = useState([]);
  const [resolvedTone, setResolvedTone] = useState("");
  const [loading, setLoading] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState(-1);
  const [selectedAnswer, setSelectedAnswer] = useState(0);

  const canSubmit = companyName.trim() && roleDescription.trim() && !loading;
  const showWorkspace = loading || answers.length > 0 || facts.length > 0 || error;
  const currentAnswer = answers[selectedAnswer] || "";

  async function handleSubmit(event) {
    event.preventDefault();
    if (!canSubmit) return;

    setLoading(true);
    setError("");
    setAnswers([]);
    setFacts([]);
    setResolvedTone("");
    setStatus("Researching the company");
    setCopiedIndex(-1);
    setSelectedAnswer(0);

    try {
      const response = await fetch("/api/answers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: companyName.trim(),
          role_description: roleDescription.trim(),
          tone,
          personal_reason: personalReason.trim(),
        }),
      });

      if (!response.ok || !response.body) {
        throw new Error("The server did not start the answer run.");
      }

      await readStream(response, (update) => {
        if (update.error) {
          setError(update.error);
          setStatus("");
          return;
        }
        if (update.status) setStatus(update.status);
        if (update.tone) setResolvedTone(update.tone);
        if (update.answers) setAnswers(update.answers);
        if (update.facts) setFacts(update.facts);
      });
    } catch (err) {
      setError(err.message || "Could not write the answers.");
      setStatus("");
    } finally {
      setLoading(false);
    }
  }

  async function copyAnswer(text, index) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (error) {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
    setCopiedIndex(index);
    window.setTimeout(() => setCopiedIndex(-1), 1600);
  }

  return (
    <div className="page">
      <WaterBackground />
      <div className="veil" />

      <header className="topbar">
        <h1>Why this company</h1>
      </header>

      {(loading || error) && (
        <div className={error ? "loader error" : "loader"} role="status" aria-live="polite">
          {loading ? <span className="spinner" aria-hidden="true" /> : null}
          <div>
            <span>{error ? "Could not finish" : "Working"}</span>
            <p>{error || status}</p>
          </div>
        </div>
      )}

      <main className={showWorkspace ? "layout has-results" : "layout"}>
        <section className="panel brief">
          <form onSubmit={handleSubmit}>
            <label>
              Company
              <input
                value={companyName}
                onChange={(event) => setCompanyName(event.target.value)}
                placeholder="Stripe, Notion, Figma"
                autoComplete="organization"
              />
            </label>

            <label>
              Job description
              <textarea
                value={roleDescription}
                onChange={(event) => setRoleDescription(event.target.value)}
                placeholder="Paste the role"
                rows={6}
              />
            </label>

            <label>
              Why do you actually like them? (optional)
              <textarea
                className="reason"
                value={personalReason}
                onChange={(event) => setPersonalReason(event.target.value)}
                placeholder="One messy, honest sentence is enough"
                rows={3}
              />
            </label>

            <fieldset>
              <legend>Tone</legend>
              <div className="tone-row">
                {TONES.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={tone === item.id ? "tone active" : "tone"}
                    onClick={() => setTone(item.id)}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </fieldset>

            <GlassButton className="generate" type="submit" size="lg" disabled={!canSubmit}>
              Write 3 answers
            </GlassButton>
          </form>
        </section>

        {showWorkspace ? (
          <section className="workspace">
            {answers.length > 0 ? (
              <div className="answers">
                <div className="answer-tabs" role="tablist" aria-label="Answer drafts">
                  {answers.map((_, index) => (
                    <button
                      key={`draft-${index}`}
                      type="button"
                      role="tab"
                      aria-selected={selectedAnswer === index}
                      className={selectedAnswer === index ? "tone active" : "tone"}
                      onClick={() => setSelectedAnswer(index)}
                    >
                      Draft {index + 1}
                    </button>
                  ))}
                </div>
                <article className="panel answer-card">
                  <div className="answer-meta">
                    <span>Draft {selectedAnswer + 1}</span>
                    <span>
                      {wordCount(currentAnswer)} words
                      {resolvedTone ? ` · ${resolvedTone}` : ""}
                    </span>
                  </div>
                  <p>{currentAnswer}</p>
                  <button type="button" onClick={() => copyAnswer(currentAnswer, selectedAnswer)}>
                    {copiedIndex === selectedAnswer ? "Copied" : "Copy"}
                  </button>
                </article>
              </div>
            ) : null}
          </section>
        ) : null}

        {facts.length > 0 ? (
          <aside className="facts">
            <h2>Facts</h2>
            <div className="fact-list">
              {facts.map((fact, index) => (
                <article className="panel fact-card" key={`${fact.title}-${index}`}>
                  <h3>{fact.title}</h3>
                  <p>{fact.detail}</p>
                </article>
              ))}
            </div>
          </aside>
        ) : null}
      </main>
    </div>
  );
}
