import { useState, useEffect } from "react";
import "./ErrorMessage.css";

const ERROR_MAP = [
  {
    match: /GEMINI_API_KEY/i,
    icon: "🔑",
    title: "Vision API not configured",
    message: "The Gemini API key is missing. Add GEMINI_API_KEY to backend/.env and restart the server.",
    action: null,
  },
  {
    match: /SPOONACULAR_API_KEY/i,
    icon: "🥄",
    title: "Recipe API not configured",
    message: "The Spoonacular API key is missing. Add SPOONACULAR_API_KEY to backend/.env and restart the server.",
    action: null,
  },
  {
    match: /Gemini error/i,
    icon: "🤖",
    title: "Vision service hiccup",
    message: "The AI vision model returned an unexpected response. This is usually temporary — try again in a moment.",
    action: "retry",
  },
  {
    match: /Spoonacular error/i,
    icon: "📡",
    title: "Recipe service unavailable",
    message: "Couldn't reach the recipe database right now. Check your Spoonacular quota or try again shortly.",
    action: "retry",
  },
  {
    match: /network|fetch|ECONNREFUSED|failed to fetch/i,
    icon: "🔌",
    title: "Can't reach the server",
    message: "The backend doesn't seem to be running. Make sure you've started it with ./start.sh.",
    action: null,
  },
  {
    match: /unsupported|media_type|image/i,
    icon: "🖼️",
    title: "Unsupported image format",
    message: "Please upload a JPEG, PNG, or WebP photo of a dish and try again.",
    action: "retry",
  },
];

const FALLBACK = {
  icon: "⚠️",
  title: "Something went wrong",
  message: "An unexpected error occurred. Please try again.",
  action: "retry",
};

function parseError(raw) {
  // raw can be: Error instance, string, or { detail: string }
  const text =
    typeof raw === "string"
      ? raw
      : raw?.detail
      ? raw.detail
      : raw?.message
      ? raw.message
      : JSON.stringify(raw);

  const found = ERROR_MAP.find(({ match }) => match.test(text));
  return found ?? { ...FALLBACK, _raw: text };
}

export default function ErrorMessage({ error, onRetry, onDismiss }) {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (error) {
      // slight delay so the enter animation always fires
      const t = setTimeout(() => setVisible(true), 10);
      return () => clearTimeout(t);
    } else {
      setVisible(false);
    }
  }, [error]);

  if (!error) return null;

  const { icon, title, message, action, _raw } = parseError(error);

  const handleDismiss = () => {
    setVisible(false);
    setTimeout(() => onDismiss?.(), 300);
  };

  return (
    <div className={`error-banner ${visible ? "error-banner--in" : ""}`} role="alert">
      <div className="error-banner__icon">{icon}</div>
      <div className="error-banner__body">
        <p className="error-banner__title">{title}</p>
        <p className="error-banner__message">{message}</p>
        {_raw && (
          <details className="error-banner__details">
            <summary>Technical details</summary>
            <code>{_raw}</code>
          </details>
        )}
      </div>
      <div className="error-banner__actions">
        {action === "retry" && onRetry && (
          <button className="error-banner__btn error-banner__btn--retry" onClick={onRetry}>
            Try again
          </button>
        )}
        <button
          className="error-banner__btn error-banner__btn--dismiss"
          onClick={handleDismiss}
          aria-label="Dismiss error"
        >
          ✕
        </button>
      </div>
    </div>
  );
}
