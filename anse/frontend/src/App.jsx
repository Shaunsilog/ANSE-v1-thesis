import { useEffect } from "react";
import { BrowserRouter as Router, Routes, Route, useLocation } from "react-router-dom";
import Login from "./components/login.jsx";
import Dashboard from "./components/dashboard.jsx";
import AnseChat from "./components/anseChat.jsx";
import Progress from "./components/progress.jsx";
import Account from "./components/account.jsx";
import Settings from "./components/setting.jsx";
import SubjectPage from "./components/subjectPage.jsx";
import ProtectedRoute from "./components/protectedRoute.jsx";
import VerifyEmail from "./components/verifyEmail.jsx";

// Browser-tab title for each page ("Dashboard | ANSE", ...)
const PAGE_TITLES = {
  "/": "Login",
  "/dashboard": "Dashboard",
  "/anseChat": "ANSE AI",
  "/progress": "Progress",
  "/account": "Account",
  "/settings": "Settings",
  "/verify-email": "Verify Email",
};

function PageTitle() {
  const { pathname } = useLocation();
  useEffect(() => {
    const page = PAGE_TITLES[pathname];
    document.title = page ? `${page} | ANSE` : "ANSE";
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <Router>
      <PageTitle />
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/verify-email" element={<VerifyEmail />} />
        <Route element={<ProtectedRoute />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/anseChat" element={<AnseChat />} />
          <Route path="/progress" element={<Progress />} />
          <Route path="/account" element={<Account />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/subject/:subjectId" element={<SubjectPage />} />
        </Route>
      </Routes>
    </Router>
  );
}