import { useEffect, useState } from "react";
import { Navigate, Outlet } from "react-router-dom";
import { apiFetch } from "../api";

// Wraps every page that needs a login. Django makes the real decision: this only
// avoids showing a page whose data calls would all fail anyway.
export default function ProtectedRoute() {
  const [status, setStatus] = useState("checking");

  useEffect(() => {
    let closed = false;
    apiFetch("/api/auth/me/")
      .then((response) => {
        if (!closed) setStatus(response.ok ? "in" : "out");
      })
      .catch(() => {
        if (!closed) setStatus("out");
      });
    return () => {
      closed = true;
    };
  }, []);

  if (status === "checking") {
    return (
      <div className="min-h-dvh flex items-center justify-center bg-[#ccd5ae] text-[#344e41]">
        Loading...
      </div>
    );
  }
  return status === "in" ? <Outlet /> : <Navigate to="/" replace />;
}
