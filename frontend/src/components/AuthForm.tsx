import React, { useEffect, useState } from "react";
import { api, authStorage, type AuthSessionResponse } from "../api/client";

export type AuthMode = "login" | "register";

interface AuthFormProps {
  initialMode?: AuthMode;
  onAuthenticated: (session: AuthSessionResponse) => void;
  /** The heading above the form: "h1" is taken on the sign-in page, and the dialog brings its own. */
  heading?: boolean;
  /** Keeps ids apart when the page and the dialog both hold a form. */
  idPrefix?: string;
}

export const AUTH_TITLE: Record<AuthMode, string> = { login: "Sign in", register: "Create an account" };

/** Sign in, create an account or, where it is allowed, start as a guest. */
export const AuthForm: React.FC<AuthFormProps> = ({ initialMode = "login", onAuthenticated, heading = false, idPrefix = "auth" }) => {
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [guestsAllowed, setGuestsAllowed] = useState(false);

  useEffect(() => {
    api
      .getSessionConfig()
      .then((c) => setGuestsAllowed(c.guestsAllowed))
      .catch(() => setGuestsAllowed(false));
  }, []);

  const run = async (work: () => Promise<void>, fallback: string) => {
    setError(null);
    setBusy(true);
    try {
      await work();
    } catch (e) {
      setError((e as Error)?.message || fallback);
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    void run(async () => {
      const res =
        mode === "login"
          ? await api.login({ username, password })
          : await api.register({ username, password, displayName: displayName || undefined, email: email || undefined });
      authStorage.setToken(res.accessToken);
      authStorage.setGuest(false);
      onAuthenticated(res);
      setPassword("");
    }, "That didn't work. Try again.");
  };

  const startAsGuest = () =>
    void run(async () => {
      const res = await api.startGuest();
      authStorage.setToken(null);
      authStorage.setGuest(true);
      onAuthenticated({ ...res, accessToken: "", tokenType: "cookie", expiresAt: "" });
    }, "Could not start without an account.");

  const register = mode === "register";
  const field = (name: string, label: string, hint: string | null, input: React.InputHTMLAttributes<HTMLInputElement>) => (
    <label className="auth-field" htmlFor={`${idPrefix}-${name}`}>
      <span>
        {label}
        {hint && <small>{hint}</small>}
      </span>
      <input id={`${idPrefix}-${name}`} name={name} {...input} />
    </label>
  );

  return (
    <div className="auth-form">
      {heading && <h2>{AUTH_TITLE[mode]}</h2>}
      <form onSubmit={submit}>
        {field("username", "Username", null, {
          autoComplete: "username",
          required: true,
          minLength: 3,
          value: username,
          onChange: (e) => setUsername(e.target.value),
        })}
        {register &&
          field("displayName", "Your name", "Optional", { autoComplete: "name", value: displayName, onChange: (e) => setDisplayName(e.target.value) })}
        {register &&
          field("email", "Email", "Optional", { type: "email", autoComplete: "email", value: email, onChange: (e) => setEmail(e.target.value) })}
        {field("password", "Password", register ? "At least 6 characters" : null, {
          type: "password",
          autoComplete: register ? "new-password" : "current-password",
          required: true,
          minLength: register ? 6 : 1,
          value: password,
          onChange: (e) => setPassword(e.target.value),
        })}
        {error && (
          <p role="alert" className="auth-error">
            {error}
          </p>
        )}
        <button type="submit" disabled={busy} className="btn-primary">
          {busy ? "One moment…" : register ? "Create account" : "Sign in"}
        </button>
      </form>
      <p className="auth-other">
        {register ? "Have an account? " : "New here? "}
        <button
          type="button"
          className="link-btn"
          onClick={() => {
            setMode(register ? "login" : "register");
            setError(null);
          }}
        >
          {AUTH_TITLE[register ? "login" : "register"]}
        </button>
      </p>
      {guestsAllowed && !authStorage.isGuest() && (
        <p className="auth-other">
          <button type="button" className="link-btn" disabled={busy} onClick={startAsGuest}>
            Start without an account
          </button>
          . Your progress stays on this browser, and moves into your account when you make one.
        </p>
      )}
    </div>
  );
};
