import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch, errorMessage, postBody, publicFetch } from "../api";

// Public by design: Google shows this ID to every browser. Set VITE_GOOGLE_CLIENT_ID to use a different one.
const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "773444276196-g0unt5m82go4ualrluce24aiqd42i81o.apps.googleusercontent.com";
const GOOGLE_SCRIPT_URL = "https://accounts.google.com/gsi/client?hl=en";

// Loads Google's sign-in script once, however many times the page is opened.
let googleScript;
function loadGoogleScript() {
  if (!googleScript) {
    googleScript = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = GOOGLE_SCRIPT_URL;
      script.async = true;
      script.onload = resolve;
      script.onerror = () => {
        googleScript = null; // so opening the page again retries
        reject(new Error("Google script failed to load"));
      };
      document.head.appendChild(script);
    });
  }
  return googleScript;
}

export default function Login() {
  const [login, setLogin] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null); // { kind: "error" | "info", text }
  const [canResend, setCanResend] = useState(false);
  const [googleReady, setGoogleReady] = useState(false);
  const googleButton = useRef(null);
  const navigate = useNavigate();

  const showError = (text) => setNotice({ kind: "error", text });
  const showInfo = (text) => setNotice({ kind: "info", text });

  // Already logged in? Skip this page.
  useEffect(() => {
    let closed = false;
    apiFetch("/api/auth/me/")
      .then((response) => {
        if (!closed && response.ok) navigate("/dashboard", { replace: true });
      })
      .catch(() => {});
    return () => {
      closed = true;
    };
  }, [navigate]);

  // Google gives the browser a token, and Django decides whether it's valid.
  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return undefined;
    let closed = false;

    async function handleGoogleToken({ credential }) {
      setNotice(null);
      setCanResend(false);
      try {
        const response = await publicFetch("/api/auth/google/", postBody({ credential }));
        if (closed) return;
        if (response.ok) {
          navigate("/dashboard");
          return;
        }
        showError(await errorMessage(response, "Google sign-in failed. Please try again."));
      } catch {
        if (!closed) showError("Can't reach the server. Please try again.");
      }
    }

    loadGoogleScript()
      .then(() => {
        if (closed || !googleButton.current) return;
        window.google.accounts.id.initialize({
          client_id: GOOGLE_CLIENT_ID,
          callback: handleGoogleToken,
        });
        setGoogleReady(true);
      })
      .catch(() => {
        if (!closed) showError("Google sign-in couldn't load. Please refresh the page.");
      });

    return () => {
      closed = true;
    };
  }, [navigate]);

  // Both tabs use the same sign-in flow: Django creates the account the first
  // time and finds it after that. Only the button's wording changes.
  useEffect(() => {
    if (!googleReady || !googleButton.current) return;
    googleButton.current.replaceChildren();
    window.google.accounts.id.renderButton(googleButton.current, {
      text: login ? "signin_with" : "signup_with",
      width: 286,
      locale: "en", // Otherwise Google uses the browser's language
    });
  }, [googleReady, login]);

  function switchTab(toLogin) {
    setLogin(toLogin);
    setNotice(null);
    setCanResend(false);
  }

  async function logIn() {
    const response = await publicFetch("/api/auth/login/", postBody({ email, password }));
    if (response.ok) {
      navigate("/dashboard");
      return;
    }
    const data = await response.clone().json().catch(() => ({}));
    if (data.code === "email_not_verified") setCanResend(true);
    showError(await errorMessage(response, "Log in failed. Please try again."));
  }

  async function signUp() {
    if (!name.trim()) {
      showError("Please enter your full name.");
      return;
    }
    if (password !== confirmPassword) {
      showError("The passwords don't match.");
      return;
    }
    const response = await publicFetch("/api/auth/register/", postBody({ name, email, password }));
    if (response.ok) {
      setPassword("");
      setConfirmPassword("");
      setCanResend(true);
      showInfo("Almost there! Check your email for a verification link, then log in.");
      return;
    }
    showError(await errorMessage(response, "Sign up failed. Please try again."));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setNotice(null);
    setCanResend(false);
    setBusy(true);
    try {
      await (login ? logIn() : signUp());
    } catch {
      showError("Can't reach the server. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function handleResend() {
    setBusy(true);
    try {
      const response = await publicFetch("/api/auth/resend-verification/", postBody({ email }));
      if (response.ok) showInfo("If that account still needs verifying, a new link is on its way.");
      else showError(await errorMessage(response, "Couldn't send a new link. Please try again."));
    } catch {
      showError("Can't reach the server. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-b from-[#fefae0] via-[#dbe1bc] to-[#8a9b68] p-6 select-none">

      {/* Header */}
      <div className="text-center mb-8">
        <div className="text-5xl md:text-6xl text-[#344e41] font-bold tracking-wide">ANSE</div>
        <p className="text-xl md:text-2xl text-[#3a5a40] opacity-80 mt-1">
          Your Intelligent Study Companion
        </p>
      </div>

      {/* Card */}
      <div className="bg-[#f3f5dd] border border-[#e9edc9] w-full max-w-[350px] rounded-2xl shadow-2xl p-6 md:p-8">

        {/* Toggle */}
        <div className="flex mb-5 bg-[#e9edc9] rounded-lg p-1">
          <button
            type="button"
            onClick={() => switchTab(true)}
            className={`w-1/2 py-2 text-sm font-semibold rounded-md transition ${login ? "bg-[#588157] text-white shadow" : "text-gray-600"
              }`}
          >
            Log In
          </button>

          <button
            type="button"
            onClick={() => switchTab(false)}
            className={`w-1/2 py-2 text-sm font-semibold rounded-md transition ${!login ? "bg-[#588157] text-white shadow" : "text-gray-600"
              }`}
          >
            Sign Up
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit}>
          {!login && (
            <>
              <label className="block text-left text-sm font-medium mb-1">
                Full Name
              </label>
              <input
                type="text"
                name="name"
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 mb-4 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]"
              />
            </>
          )}

          {/* Email */}
          <label className="block text-left text-sm font-medium mb-1">
            Email
          </label>
          <input
            type="email"
            name="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 mb-4 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]"
          />

          {/* Password */}
          <label className="block text-left text-sm font-medium mb-1">
            Password
          </label>

          <div className="relative w-full mb-6">
            <input
              type={showPassword ? "text" : "password"}
              name="password"
              autoComplete={login ? "current-password" : "new-password"}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 pr-10 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]"
            />

            <img
              src={showPassword ? "/hidden.png" : "/eye.png"}
              alt="toggle password"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-3 top-1/2 transform -translate-y-1/2 w-5 h-5 cursor-pointer opacity-70 hover:opacity-100"
            />
          </div>

          {!login && (
            <>
              <label className="block text-left text-sm font-medium mb-1">
                Confirm Password
              </label>

              <div className="relative w-full mb-6">
                <input
                  type={showPassword ? "text" : "password"}
                  name="confirmPassword"
                  autoComplete="new-password"
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 pr-10 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]"
                />

                <img
                  src={showPassword ? "/hidden.png" : "/eye.png"}
                  alt="toggle password"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 transform -translate-y-1/2 w-5 h-5 cursor-pointer opacity-70 hover:opacity-100"
                />
              </div>
            </>
          )}

          {/* Messages */}
          {notice && (
            <p
              role={notice.kind === "error" ? "alert" : "status"}
              className={`text-sm text-center mb-3 ${notice.kind === "error" ? "text-red-700" : "text-[#344e41]"}`}
            >
              {notice.text}
            </p>
          )}
          {canResend && (
            <button
              type="button"
              onClick={handleResend}
              disabled={busy}
              className="w-full text-sm text-center mb-3 text-blue-600 hover:underline disabled:opacity-60"
            >
              Send a new verification link
            </button>
          )}

          {/* Button */}
          <button
            type="submit"
            disabled={busy}
            className="w-full bg-[#588157] text-white py-2.5 rounded-md hover:bg-[#3FA34D] transition disabled:opacity-60"
          >
            {busy ? "Please wait..." : login ? "Log In" : "Sign Up"}
          </button>
        </form>

        {/* Google sign-in */}
        {GOOGLE_CLIENT_ID && (
          <div ref={googleButton} className="flex justify-center min-h-10 mt-4" />
        )}

        {/* Footer */}
        <p className="text-sm text-center mt-3 text-blue-600 cursor-pointer hover:underline">
          Forgot password?
        </p>
      </div>
    </div>
  );
}
