import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from "react";
import { Button } from "./Button";
import { Icon } from "./Icon";

export interface ChatMessage {
  id: string;
  role: "agent" | "user";
  /** Plain text bubble, or rich content (e.g. a structured recap card). */
  content: ReactNode;
  /** Render content in a wide bordered bubble instead of a coloured one. */
  rich?: boolean;
  /** Full-width, chrome-less message hosting an interactive widget. */
  widget?: boolean;
}

interface ChatConversationProps {
  messages: ChatMessage[];
  onSend: (text: string) => void;
  /** Agent is producing a reply (shows the typing indicator, locks input). */
  pending?: boolean;
  placeholder?: string;
  /** Small hint under the composer (e.g. "Entrée pour envoyer"). */
  hint?: string;
  /** One-tap suggested answers shown above the composer. */
  suggestions?: string[];
  disabled?: boolean;
  /** Replaces the composer entirely when the conversation is over. */
  footer?: ReactNode;
  /** "page" fills the available height with a pinned composer (home concierge). */
  variant?: "card" | "page";
}

/** ChatGPT/Claude-style transcript + composer, reused across agent surfaces. */
export function ChatConversation({
  messages,
  onSend,
  pending = false,
  placeholder = "Votre réponse…",
  hint = "Entrée pour envoyer · Maj+Entrée pour un retour à la ligne",
  suggestions = [],
  disabled = false,
  footer,
  variant = "card",
}: ChatConversationProps) {
  const [draft, setDraft] = useState("");
  const [expanded, setExpanded] = useState(false);
  const threadRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const thread = threadRef.current;
    if (thread) {
      thread.scrollTop = thread.scrollHeight;
    }
  }, [messages, pending]);

  const submit = () => {
    const text = draft.trim();
    if (!text || pending || disabled) {
      return;
    }
    onSend(text);
    setDraft("");
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  };

  return (
    <div className={variant === "page" ? "chat chat--page" : "chat"}>
      <div className="chat__thread" ref={threadRef}>
        {messages.map((message) =>
          message.widget ? (
            <div key={message.id} className="chat__row chat__row--widget">
              <div className="chat__bubble">{message.content}</div>
            </div>
          ) : (
            <div
              key={message.id}
              className={`chat__row chat__row--${message.role}`}
              style={message.rich ? { maxWidth: "100%", width: "100%" } : undefined}
            >
              <span className={`chat__avatar chat__avatar--${message.role}`}>
                <Icon name={message.role === "agent" ? "agent" : "user"} size={16} />
              </span>
              <div
                className={
                  message.rich ? "chat__bubble chat__bubble--rich" : "chat__bubble"
                }
              >
                {message.content}
              </div>
            </div>
          ),
        )}
        {pending && (
          <div className="chat__row chat__row--agent">
            <span className="chat__avatar chat__avatar--agent">
              <Icon name="agent" size={16} />
            </span>
            <div className="chat__bubble">
              <span className="chat__typing" aria-label="Le moteur IA FastJob genere une reponse">
                <span />
                <span />
                <span />
              </span>
            </div>
          </div>
        )}
      </div>

      {footer ? (
        <div className="chat__composer" style={{ justifyContent: "flex-end" }}>
          {footer}
        </div>
      ) : (
        <>
          {suggestions.length > 0 && !pending && (
            <div className="chat__suggestions">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  className="chat__suggestion"
                  onClick={() => onSend(suggestion)}
                  disabled={disabled}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          )}
          <div className={`chat__composer${expanded ? " chat__composer--expanded" : ""}`}>
            <textarea
              value={draft}
              placeholder={placeholder}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={onKeyDown}
              disabled={disabled || pending}
              rows={expanded ? 8 : 1}
            />
            <Button
              variant="outline"
              className="btn--icon"
              title={expanded ? "Reduire l'editeur" : "Agrandir l'editeur"}
              aria-label={expanded ? "Reduire l'editeur" : "Agrandir l'editeur"}
              onClick={() => setExpanded((value) => !value)}
              disabled={disabled || pending}
            >
              <Icon name={expanded ? "minimize" : "maximize"} size={17} />
            </Button>
            <Button
              className="btn--icon"
              title="Envoyer"
              aria-label="Envoyer"
              onClick={submit}
              disabled={!draft.trim() || pending || disabled}
            >
              <Icon name="send" size={17} />
            </Button>
          </div>
          <span className="chat__hint">{hint}</span>
        </>
      )}
    </div>
  );
}
