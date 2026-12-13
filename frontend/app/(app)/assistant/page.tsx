"use client";

import { Bot, Send, Sparkles, User } from "lucide-react";
import { useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/states";
import { api } from "@/services/api";
import type { ChatMessage } from "@/services/types";

const QUICK_PROMPTS = [
  "Summarize institutional performance and the modules with the highest withdrawal rate.",
  "Explain what the OULAD dataset contains and how the dropout model is validated.",
  "Analyze student 11391: performance, engagement and withdrawal risk.",
  "What documentation do you have about the day-60 prediction cutoff?",
];

export default function AssistantPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [studentId, setStudentId] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  async function send(text?: string) {
    const message = (text ?? input).trim();
    if (!message || busy) return;
    setMessages((current) => [...current, { role: "user", content: message }]);
    setInput("");
    setBusy(true);
    try {
      const response = await api.chat(
        message,
        studentId ? Number(studentId) : undefined,
        sessionId,
      );
      setSessionId(response.session_id ?? sessionId);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content:
            response.final_answer ??
            (response.pending_action
              ? "An action is awaiting human approval. Review it in Student Success."
              : "No answer was produced."),
          citations: response.citations,
          agent_outputs: response.agent_outputs,
          pending_action: response.pending_action ?? null,
        },
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: `Request failed: ${error instanceof Error ? error.message : "unknown error"}`,
        },
      ]);
    } finally {
      setBusy(false);
      setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
    }
  }

  return (
    <div>
      <PageHeader
        title="AI Assistant"
        description="Multi-agent orchestration over academic analytics and documentation. Every number is sourced from the ML service or the Gold layer; the assistant distinguishes documentation from analytical results."
      />

      <Card className="flex h-[calc(100vh-14rem)] min-h-[520px] flex-col overflow-hidden">
        <div className="flex-1 space-y-4 overflow-y-auto p-4 scrollbar-thin">
          {messages.length === 0 ? (
            <div className="mx-auto max-w-xl py-10 text-center">
              <span className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-navy-50 text-navy-700">
                <Sparkles className="h-5 w-5" aria-hidden />
              </span>
              <p className="text-sm font-medium text-slate-800">Ask about students, risk or documentation</p>
              <p className="mt-1 text-xs text-slate-500">
                The orchestrator routes to Student Success, Academic Performance, Dropout Risk,
                Advisor, Reporting or the knowledge base.
              </p>
              <div className="mt-5 grid gap-2">
                {QUICK_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => void send(prompt)}
                    className="rounded-md border border-slate-200 bg-white px-3 py-2 text-left text-xs text-slate-600 transition-colors hover:border-navy-300 hover:bg-navy-50"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex gap-3 ${message.role === "user" ? "justify-end" : ""}`}
            >
              {message.role === "assistant" ? (
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navy-900 text-white">
                  <Bot className="h-3.5 w-3.5" aria-hidden />
                </span>
              ) : null}
              <div
                className={`max-w-[85%] rounded-lg px-3.5 py-2.5 text-sm ${
                  message.role === "user"
                    ? "bg-navy-900 text-white"
                    : "border border-slate-200 bg-white text-slate-700"
                }`}
              >
                <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
                {message.citations?.length ? (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {message.citations.map((citation, citationIndex) => (
                      <Badge key={citationIndex} tone="outline" title={citation.source}>
                        {citation.title}
                      </Badge>
                    ))}
                  </div>
                ) : null}
                {message.pending_action ? (
                  <p className="mt-3 rounded-md bg-amber-50 px-2.5 py-2 text-[11px] text-amber-800">
                    Approval required before any communication is sent.
                  </p>
                ) : null}
                {message.agent_outputs ? (
                  <details className="mt-3">
                    <summary className="cursor-pointer text-[11px] text-slate-400">
                      Agent trace
                    </summary>
                    <pre className="mt-2 max-h-60 overflow-auto rounded-md bg-slate-50 p-2 text-[10px] leading-relaxed text-slate-500">
                      {JSON.stringify(
                        Object.fromEntries(
                          Object.entries(message.agent_outputs).map(([key, value]) => [
                            key,
                            value && typeof value === "object" && "summary" in value
                              ? (value as Record<string, unknown>).summary
                              : value,
                          ]),
                        ),
                        null,
                        2,
                      )}
                    </pre>
                  </details>
                ) : null}
              </div>
              {message.role === "user" ? (
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600">
                  <User className="h-3.5 w-3.5" aria-hidden />
                </span>
              ) : null}
            </div>
          ))}
          {busy ? (
            <p className="pl-10 text-xs text-slate-400">Agents are working…</p>
          ) : null}
          <div ref={bottomRef} />
        </div>

        <CardContent className="border-t border-slate-100 bg-slate-50/60 p-3">
          <form
            className="flex flex-col gap-2 sm:flex-row"
            onSubmit={(event) => {
              event.preventDefault();
              void send();
            }}
          >
            <Input
              className="sm:w-32"
              placeholder="Student id"
              inputMode="numeric"
              value={studentId}
              onChange={(event) => setStudentId(event.target.value.replace(/\D/g, ""))}
              aria-label="Optional student id"
            />
            <Input
              className="flex-1"
              placeholder="Ask about a student, course risk, or documentation…"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              aria-label="Message"
            />
            <Button type="submit" disabled={busy || !input.trim()}>
              <Send className="h-4 w-4" aria-hidden /> Send
            </Button>
          </form>
          <p className="mt-2 text-[10px] text-slate-400">
            Responses are returned in one pass (no token streaming in this deployment). The
            assistant never sends student communications.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
