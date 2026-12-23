import React from "react";
import type { AuthSessionResponse } from "../api/client";
import { AuthForm } from "./AuthForm";

const INSIDE = [
  { title: "Coding", text: "A lesson on each pattern, then the LeetCode problems that use it." },
  { title: "Low-level design", text: "Classes and patterns, then the problems interviewers ask, such as a parking lot." },
  { title: "System design", text: "From one server to timed designs, such as a URL shortener or a chat app." },
  { title: "Build", text: "A food delivery app breaks in twelve ways, and you repair it in Python." },
  { title: "Practice", text: "Mock interviews, timed checks and a journal of the mistakes you repeat." },
];

/** What a signed-out visitor sees: what this is, and the form to start. */
export const LandingView: React.FC<{ onAuthenticated: (session: AuthSessionResponse) => void }> = ({ onAuthenticated }) => (
  <main id="main-content" className="learn-home plan-page landing">
    <div className="landing-grid">
      <header>
        <h1 className="page-title">Get ready for software interviews, a little every day</h1>
        <p className="page-sub">
          Say how many weeks you have and how much time you get in a day. SystemCraft makes a plan that fits, opens the right lesson each day, and brings it back
          before you forget it.
        </p>
      </header>
      <section className="next-up" aria-label="Sign in or create an account">
        <AuthForm heading onAuthenticated={onAuthenticated} />
      </section>
      <section className="landing-inside">
        <h2 className="day-h2">What is inside</h2>
        <dl>
          {INSIDE.map((i) => (
            <div key={i.title}>
              <dt>{i.title}</dt>
              <dd>{i.text}</dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  </main>
);
