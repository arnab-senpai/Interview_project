import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { MockReviewView } from "./components/MockReviewView";
import "@fontsource/ibm-plex-sans/latin-400.css";
import "@fontsource/ibm-plex-sans/latin-400-italic.css";
import "@fontsource/ibm-plex-sans/latin-500.css";
import "@fontsource/ibm-plex-sans/latin-600.css";
import "@fontsource/ibm-plex-sans/latin-ext-400.css";
import "@fontsource/ibm-plex-sans/latin-ext-600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/600.css";
import "./index.css";

// A colleague scoring a mock opens /mock-review/<token>: no account, no app shell.
const reviewMatch = window.location.pathname.match(/^\/mock-review\/([A-Za-z0-9_-]+)\/?$/);
const reviewToken = reviewMatch ? reviewMatch[1] : null;

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    {reviewToken ? <MockReviewView token={reviewToken} /> : <App />}
  </React.StrictMode>
);
