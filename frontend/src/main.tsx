import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { MockReviewView } from "./components/MockReviewView";
import "@fontsource-variable/inter";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/600.css";
import "@fontsource/kalam/latin-400.css";
import "@fontsource/kalam/latin-700.css";
import "./index.css";

// A colleague scoring a mock opens /mock-review/<token>: no account, no app shell.
const reviewMatch = window.location.pathname.match(/^\/mock-review\/([A-Za-z0-9_-]+)\/?$/);
const reviewToken = reviewMatch ? reviewMatch[1] : null;

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    {reviewToken ? <MockReviewView token={reviewToken} /> : <App />}
  </React.StrictMode>
);
