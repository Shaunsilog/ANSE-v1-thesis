import {
  Menu,
  LayoutDashboard,
  Bot,
  TrendingUp,
  User,
  Settings,
  X,
  LogOut,
} from "lucide-react";

import { useNavigate, useLocation } from "react-router-dom";
import { publicFetch } from "../api";

export default function Sidebar({ open, setOpen }) {
  const navigate = useNavigate();
  const location = useLocation();

  const menu = [
    { icon: LayoutDashboard, label: "Dashboard", path: "/dashboard" },
    { icon: Bot, label: "ANSE AI", path: "/anseChat" },
    { icon: TrendingUp, label: "Progress", path: "/progress" },
    { icon: User, label: "Account", path: "/account" },
    { icon: Settings, label: "Settings", path: "/settings" },
  ];

  const handleLogout = async () => {
    try {
      await publicFetch("/api/auth/logout/", { method: "POST" });
    } finally {
      sessionStorage.clear();
      navigate("/");
    }
  };

  return (
    <>
    {/* MOBILE BACKDROP: phones only, tap outside the menu to close it */}
    {open && (
      <div
        onClick={() => setOpen(false)}
        className="fixed inset-0 z-40 bg-black/30 md:hidden"
      />
    )}

    {/* SPACER: on phones, keeps the 4rem rail's space so the page doesn't jump when the menu opens */}
    <div className={`shrink-0 ${open ? "w-16 md:w-auto" : "w-16"}`}>
    <div
      className={`h-dvh overflow-auto flex flex-col bg-[#e9edc9] border-r border-[#ccd5ae] transition-all duration-300 select-none
      ${open
        ? "fixed inset-y-0 left-0 z-50 w-64 shadow-xl md:static md:z-auto md:shadow-none md:w-[clamp(10rem,14vw,18rem)]"
        : "w-16"}`}
    >
      {/* HEADER */}
      <div className="h-16">
        {!open && (
          <div className="flex items-center justify-center h-full">
            <button onClick={() => setOpen(true)}>
              <Menu className="w-5 h-5 text-[#344e41]" />
            </button>
          </div>
        )}

        {open && (
          <div className="flex flex-col h-full">
            <div className="flex items-center justify-between p-4">
              <div className="flex items-center gap-3">
                <div className="bg-[#344e41] text-[#344e41] p-2 rounded-xl"></div>
                <h1 className="font-bold text-[#344e41] text-lg">ANSE</h1>
              </div>

              <button onClick={() => setOpen(false)}>
                <X className="w-5 h-5 text-gray-600" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* MENU */}
      <div className="flex-1">
        <div className="border-t border-[#a3b18a]"></div>

        <div className="mt-4 flex flex-col gap-2 px-2">
          {menu.map((item, i) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;

            return (
              <div
                key={i}
                onClick={() => navigate(item.path)}
                className={`flex items-center ${
                  open ? "gap-3 px-4" : "justify-center"
                } p-3 rounded-xl cursor-pointer
                ${
                  isActive
                    ? "bg-[#fefae0] text-[#588157]"
                    : "hover:bg-[#faedcd] text-[#344e41]"
                }`}
              >
                <Icon className="w-5 h-5" />

                {open && (
                  <span className="text-sm font-medium">
                    {item.label}
                  </span>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* LOGOUT */}
      <div className="p-2 border-t border-[#a3b18a]">
        <div
          onClick={handleLogout}
          className={`flex items-center ${
            open ? "gap-3 px-4" : "justify-center"
          } p-3 rounded-xl cursor-pointer text-red-500 hover:bg-red-50`}
        >
          <LogOut className="w-5 h-5" />

          {open && (
            <span className="text-sm font-medium">
              Log Out
            </span>
          )}
        </div>
      </div>
    </div>
    </div>
    </>
  );
}