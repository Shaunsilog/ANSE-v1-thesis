import { useState } from "react";
import Sidebar from "./sidebar";

import { Bell, Lock } from "lucide-react";

export default function Setting() {
  const [open, setOpen] = useState(false);
  const [securityAction, setSecurityAction] = useState(null);
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);


  const [notifications, setNotifications] = useState({
    push: true,
    email: false,
    reminders: true,
  });

  const toggleNotification = (key) => {
    setNotifications((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const notificationOptions = [
    { key: "push", title: "Push Notifications", description: "Receive notifications in your browser" },
    { key: "email", title: "Email Updates", description: "Get weekly progress reports via email" },
    { key: "reminders", title: "Study Reminders", description: "Remind me to study at scheduled times" },
  ];

  return (
    <div className="flex h-dvh bg-[#ccd5ae] select-none">

      {/* SIDEBAR */}
      <Sidebar open={open} setOpen={setOpen} />

      {/* MAIN CONTENT */}
      <div className="flex-1 min-w-0 p-3 md:p-6 overflow-y-auto">
{/*NOTIFICATION*/}
        <div className="bg-[#f3f5dd] border border-[#e9edc9] mb-4 md:mb-5 rounded-2xl shadow-md p-4 md:p-6 max-w-5xl md:min-w-100 mx-auto">
            {/*HEADER*/}
            <div className="flex items-center gap-3 mb-5">
               <div className="bg-blue-200 text-blue-600 p-3 rounded-xl">
                <Bell size={22} />
              </div>
              <h2 className="text-xl text-[#344E41] font-bold"> Notification </h2>
            </div>

            {/* NOTIFICATIONS */}
            <div className="space-y-3">

              {notificationOptions.map((item) => (
                <div key={item.key} className="bg-[#FEFAE0] border border-[#DDE7C7] shadow-sm rounded-xl px-4 py-4 flex items-center justify-between gap-3">

                    {/* NOTIFOICATION INFO */}
                    <div className="min-w-0">
                      <p className="font-semibold text-base text-gray-900">{item.title}</p>
                      <p className="text-sm text-gray-600">{item.description}</p>
                    </div>

                    {/* TOGGLE SWITCH */}
                    <button
                      type="button"
                      role="switch"
                      aria-checked={notifications[item.key]}
                      onClick={() => toggleNotification(item.key)}
                      className={`relative w-8 h-[18px] rounded-full transition-colors duration-200 shrink-0 ${
                        notifications[item.key] ? "bg-[#137547]" : "bg-[#cfe1b9]"
                      }`}
                    > 
                    
                    <span className={`absolute top-[2px] left-[2px] w-[14px] h-[14px] rounded-full transition-transform duration-200 ${
                      notifications[item.key] ? "bg-[#e9f5db]" : "bg-[#137547]"
                    } ${
                      notifications[item.key] ? "translate-x-[14px]" : "translate-x-0"
                    }`} />
                  </button>

                </div>
              ))}

            </div>
        </div>

{/*SECURITY */}
        <div className="bg-[#f3f5dd] border border-[#e9edc9] rounded-2xl shadow-md p-4 md:p-6 max-w-5xl md:min-w-100 mx-auto">
          {/*HEADER*/}
          <div className="flex items-center gap-3 mb-5">
            <div className="bg-rose-200 text-rose-600 p-3 rounded-xl">
              <Lock size={22} />
            </div>
           <h2 className="text-xl text-[#344E41] font-bold"> Security </h2>
          </div>
          
          {/*PASSWORD */}
          <div onClick={() => setSecurityAction("password")} className="mb-3 border border-[#DDE7C7] bg-[#ffffff]  shadow-sm rounded-xl px-4 py-4 cursor-pointer hover:bg-[#f6fff8] transition">Change Password</div>
              {securityAction === "password" && (
                <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
                  <div className="bg-[#f3f5dd] rounded-2xl p-6 w-[90%] max-w-md shadow-xl">
                    <h2 className="text-xl font-semibold mb-5">Change Password</h2>
                    
                    <p className="mb-2">Current Password</p>
                    <div className="relative w-full mb-3">
                      <input type={showCurrentPassword ? "text" : "password"} className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 pr-10 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]" />
                      <img src={showCurrentPassword ? "/hidden.png" : "/eye.png"} alt="toggle password" onClick={() => setShowCurrentPassword(!showCurrentPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 cursor-pointer opacity-70 hover:opacity-100" />
                    </div>

                    <p className="mb-2">New Password</p>
                    <div className="relative w-full mb-3">
                      <input type={showNewPassword ? "text" : "password"}  className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 pr-10 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]" />
                      <img src={showNewPassword ? "/hidden.png" : "/eye.png"} alt="toggle password" onClick={() => setShowNewPassword(!showNewPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 cursor-pointer opacity-70 hover:opacity-100" />
                    </div>
                    
                    <p className="mb-2">Confirm Password</p>
                    <div className="relative w-full mb-5">
                      <input type={showConfirmPassword ? "text" : "password"} className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 pr-10 focus:outline-none focus:ring-2 focus:ring-[#ccd5ae]" />
                      <img src={showConfirmPassword ? "/hidden.png" : "/eye.png"} alt="toggle password" onClick={() => setShowConfirmPassword(!showConfirmPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 cursor-pointer opacity-70 hover:opacity-100" />
                    </div>
                    
                    
                    <div className="flex justify-end gap-3">
                      <button onClick={() => setSecurityAction(null)} className="px-4 py-2 rounded-xl bg-[#f3f5dd] border border-gray-300 hover:bg-[#CCD5AE]">Cancel</button>
                      <button onClick={() => setSecurityAction(null)} className="px-4 py-2 rounded-xl bg-[#588157] text-white hover:bg-[#3FA34D] ">Save</button>
                    </div>
                  </div>
                </div>
              )}
         
         {/*DELETE ACCOUNT */}
          <div onClick={() => setSecurityAction("delete")} className="mb-3  border border-[#DDE7C7] bg-[#ffffff]  shadow-sm rounded-xl px-4 py-4 text-red-600 cursor-pointer hover:bg-red-50 transition">Delete Account</div>
              {securityAction === "delete" && (
                <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
                  <div className="bg-white rounded-2xl p-6 w-[90%] max-w-md shadow-xl">
                    <h2 className="text-xl font-semibold mb-2">Delete Account</h2>
                    <p className="text-gray-500 mb-5">Are you sure you want to delete your account? This action cannot be undone.</p>
                    <div className="flex justify-end gap-3">
                      <button onClick={() => setSecurityAction(null)} className="px-4 py-2 rounded-xl border border-gray-300 hover:bg-gray-50">Cancel</button>
                      <button onClick={() => setSecurityAction(null)} className="px-4 py-2 rounded-xl bg-red-600 text-white hover:bg-red-700">Delete</button>
                    </div>
                  </div>
                </div>
              )}
        </div>
      </div>
    </div>   
  );
}




