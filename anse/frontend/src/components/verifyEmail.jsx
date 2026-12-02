import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { errorMessage, postBody, publicFetch } from "../api";

// Opened from the link in the verification email. The link only activates the
// account when this page POSTs it, so email scanners that open links can't use it up.
export default function VerifyEmail() {
  const [params] = useSearchParams();
  const [state, setState] = useState({ status: "working", text: "Verifying your email..." });
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return; // The link works once, and React may run effects twice in dev
    started.current = true;

    const body = { uid: params.get("uid"), token: params.get("token") };
    publicFetch("/api/auth/verify-email/", postBody(body))
      .then(async (response) => {
        if (response.ok) {
          setState({ status: "done", text: "Your email is verified. You can log in now." });
        } else {
          setState({
            status: "failed",
            text: await errorMessage(response, "This link is invalid or has expired."),
          });
        }
      })
      .catch(() => {
        setState({ status: "failed", text: "Can't reach the server. Please try the link again." });
      });
  }, [params]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-b from-[#fefae0] via-[#dbe1bc] to-[#8a9b68] p-6">
      <div className="text-5xl md:text-6xl text-[#344e41] font-bold tracking-wide mb-8">ANSE</div>
      <div className="bg-[#f3f5dd] border border-[#e9edc9] w-full max-w-[350px] rounded-2xl shadow-2xl p-6 md:p-8 text-center">
        <p role="status" className={state.status === "failed" ? "text-red-700" : "text-[#344e41]"}>
          {state.text}
        </p>
        {state.status !== "working" && (
          <Link
            to="/"
            className="block w-full mt-5 bg-[#588157] text-white py-2.5 rounded-md hover:bg-[#3FA34D] transition"
          >
            Back to Log In
          </Link>
        )}
      </div>
    </div>
  );
}
