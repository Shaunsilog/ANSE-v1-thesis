import { useEffect, useState } from "react";
import Sidebar from "./sidebar";
import { Calendar, Trophy, Target } from "lucide-react";
import { apiFetch, errorMessage } from "../api";

function initialsOf(user) {
  const words = (user.name || user.email).trim().split(/\s+/);
  return (words[0][0] + (words.length > 1 ? words[words.length - 1][0] : "")).toUpperCase();
}

function timeAgo(isoDate) {
  const minutes = Math.floor((Date.now() - new Date(isoDate).getTime()) / 60000);
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? "" : "s"} ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hour${hours === 1 ? "" : "s"} ago`;
  const days = Math.floor(hours / 24);
  if (days === 1) return "Yesterday";
  return `${days} days ago`;
}

export default function Account() {
  const [open, setOpen] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [user, setUser] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [draftName, setDraftName] = useState("");
  const [saveError, setSaveError] = useState("");
  const [saving, setSaving] = useState(false);
  const [pictureFailed, setPictureFailed] = useState(false);

  useEffect(() => {
    let closed = false;
    apiFetch("/api/user/profile/")
      .then(async (response) => {
        if (closed) return;
        if (response.ok) setUser(await response.json());
        else setLoadError(await errorMessage(response, "Couldn't load your profile."));
      })
      .catch(() => {
        if (!closed) setLoadError("Can't reach the server. Please try again.");
      });
    return () => {
      closed = true;
    };
  }, []);

  function startEditing() {
    setDraftName(user.name);
    setSaveError("");
    setIsEditing(true);
  }

  async function handleSave() {
    setSaving(true);
    setSaveError("");
    try {
      const response = await apiFetch("/api/user/profile/", {
        method: "PUT",
        body: JSON.stringify({ name: draftName }),
      });
      if (response.ok) {
        setUser(await response.json());
        setIsEditing(false);
      } else {
        setSaveError(await errorMessage(response, "Couldn't save your changes."));
      }
    } catch {
      setSaveError("Can't reach the server. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  if (!user) {
    return (
      <div className="flex h-dvh bg-[#ccd5ae] select-none">
        <Sidebar open={open} setOpen={setOpen} />
        <div className="flex-1 min-w-0 flex items-center justify-center p-6 text-center text-[#344e41]">
          <p role={loadError ? "alert" : "status"}>{loadError || "Loading your profile..."}</p>
        </div>
      </div>
    );
  }

  const joined = new Date(user.joined).toLocaleDateString(undefined, { month: "long", year: "numeric" });

  return (
    <div className="flex h-dvh bg-[#ccd5ae] select-none">

      {/* SIDEBAR */}
      <Sidebar open={open} setOpen={setOpen} />

      {/* MAIN CONTENT */}
      <div className="flex-1 min-w-0 p-3 md:p-6 overflow-y-auto">

{/*ACCOUNT CARD*/}
        <div className="bg-[#f3f5dd] border border-[#e9edc9]  rounded-2xl shadow-md p-4 md:p-6 max-w-5xl md:min-w-100 mx-auto">

          {/* HEADER (phones: Edit Profile button wraps under the name) */}
          <div className="flex items-center justify-between max-md:flex-wrap max-md:gap-4">
            <div className="flex items-center gap-4 min-w-0">

              {/* AVATAR */}
              {user.avatar_url && !pictureFailed ? (
                <img
                  src={user.avatar_url}
                  alt=""
                  referrerPolicy="no-referrer"
                  onError={() => setPictureFailed(true)}
                  className="w-16 h-16 shrink-0 rounded-full object-cover"
                />
              ) : (
                <div className="w-16 h-16 shrink-0 rounded-full bg-[#588157] flex items-center justify-center text-white font-bold text-xl">
                  {initialsOf(user)}
                </div>
              )}

              {/* NAME + EMAIL */}
              <div className="min-w-0">
                <h2 className="text-xl text-[#344E41] font-semibold break-words">{user.name || "Add your name"}</h2>
                <p className="text-[#3a5a40] text-sm break-all">{user.email}</p>
              </div>
            </div>

            {/* BUTTON */}
            {!isEditing ? (
              <button onClick={startEditing}
                className="border border-[#CCD5AE] px-4 py-2 rounded-lg text-sm hover:bg-[#E9EDC9]">
                Edit Profile
              </button>
            ) : (
              <div className="flex gap-2">
                <button onClick={() => setIsEditing(false)} disabled={saving}
                  className="border border-[#CCD5AE] px-4 py-2 rounded-lg text-sm hover:bg-[#E9EDC9] disabled:opacity-60">
                  Cancel
                </button>
                <button onClick={handleSave} disabled={saving}
                  className="bg-[#588157] text-white px-4 py-2 rounded-lg text-sm shadow hover:bg-[#3FA34D] disabled:opacity-60">
                  {saving ? "Saving..." : "Save Changes"}
                </button>
              </div>
            )}
          </div>

          {/* EDIT MODE */}
          {isEditing && (
            <div className="mt-6 space-y-4">

              <div>
                <label className="block text-sm font-medium mb-1">
                  Full Name
                </label>
                <input
                  name="name"
                  value={draftName}
                  maxLength={150}
                  onChange={(e) => setDraftName(e.target.value)}
                  className="w-full bg-white border border-gray-300 shadow-xs rounded-md px-3 py-2 outline-none"
                />
              </div>

              {/* The email is the login, so it can't be edited here */}
              <div>
                <label className="block text-sm font-medium mb-1">
                  Email
                </label>
                <input
                  name="email"
                  value={user.email}
                  readOnly
                  aria-describedby="email-note"
                  className="w-full bg-gray-100 text-gray-600 border border-gray-300 shadow-xs rounded-md px-3 py-2 outline-none"
                />
                <p id="email-note" className="text-xs text-gray-600 mt-1">
                  This is the email you log in with, so it can't be changed.
                </p>
              </div>

              {saveError && (
                <p role="alert" className="text-sm text-red-700">{saveError}</p>
              )}
            </div>
          )}

          {/* VIEW MODE */}
          {!isEditing && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">

              {/* JOINED */}
              <div className="flex items-center gap-3 bg-[#FEFAE0] shadow-md border border-[#fefae0] p-4 rounded-xl">
                <div className="bg-amber-200 p-2 rounded-lg">
                  <Calendar size={20} className="text-amber-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-600">Joined</p>
                  <p className="font-semibold">{joined}</p>
                </div>
              </div>

              {/* ACHIEVEMENTS */}
              <div className="flex items-center gap-3 bg-[#FEFAE0]  shadow-md  border border-[#fefae0] p-4 rounded-xl">
                <div className="bg-orange-200 p-2 rounded-lg">
                  <Trophy size={20} className="text-orange-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-600">Achievements</p>
                  <p className="font-semibold">{user.achievements_earned} Earned </p>
                </div>
              </div>

              {/* STREAK */}
              <div className="flex items-center gap-3 bg-[#FEFAE0]  shadow-md border border-[#fefae0] p-4 rounded-xl">
                <div className="bg-rose-200 p-2 rounded-lg">
                  <Target size={20} className="text-rose-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-600">Current Streak</p>
                  <p className="font-semibold">{user.streak_days} {user.streak_days === 1 ? "Day" : "Days"}</p>
                </div>
              </div>

            </div>
          )}
        </div>

{/* RECENT ACTIVITUES CARD */}
        <div className="bg-[#f3f5dd] border border-[#e9edc9] rounded-2xl shadow-md p-4 md:p-6 max-w-5xl md:min-w-100 mx-auto mt-4 md:mt-6">

          {/*HEADER*/}
          <div className ="mb-5">
            <h2 className="text-xl text-[#344E41] font-bold"> Recent Activities </h2>
          </div>

          {/* RECENT ACTIVITIES */}
          <div className="space-y-3">

            {user.recent_activity.length === 0 && (
              <p className="text-sm text-gray-600 text-center py-4">
                No activity yet. Your study sessions will appear here.
              </p>
            )}

            {user.recent_activity.map((activity, index) => (
              <div key={index} className="bg-[#FEFAE0] border border-[#DDE7C7] shadow-sm rounded-xl px-4 py-4 flex flex-wrap items-center justify-between gap-x-3 gap-y-1">

                {/* ACTIVITY INFO */}
                <div className="min-w-0">
                  <h3 className="font-semibold text-base text-gray-900">
                    {activity.activity}: {activity.minutes} min
                  </h3>
                  {activity.subject && <p className="text-sm text-gray-600">{activity.subject}</p>}
                </div>

                {/* TIME */}
                <p className="text-sm text-gray-500 shrink-0 text-right">{timeAgo(activity.started_at)}</p>
              </div>
            ))}

          </div>
        </div>

{/* ACHIEVEMENTS CARD */}
        <div className="bg-[#f3f5dd] border border-[#e9edc9] rounded-2xl shadow-md p-4 md:p-6 max-w-5xl md:min-w-100 mx-auto mt-4 md:mt-6">

          {/* HEADER */}
          <div className="mb-5">
            <h2 className="text-xl text-[#344E41] font-bold">Achievements</h2>
          </div>

          {/* ACHIEVEMENTS */}
          <div className="grid grid-cols-1 min-[360px]:grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4">
            {user.achievements.map((achievement) => (
              <div
                key={achievement.code}
                className={`shadow-sm rounded-xl p-4 text-center transition ${achievement.earned
                  ? "bg-[#c2f8cb] border border-blue-200 hover:bg-[#b7efc5] hover:shadow-md"
                  : "bg-gray-100 border border-gray-200"
                  }`}
              >

                {/* ICON */}
                <div className={`text-4xl mb-2 ${achievement.earned ? "" : "grayscale opacity-50"}`}>{achievement.icon}</div>

                {/* TITLE */}
                <h3 className="font-semibold text-sm">{achievement.title}</h3>

                {/* DESCRIPTION */}
                <p className="text-xs text-gray-600 mt-1">{achievement.description}</p>

                {/* LOCKED LABEL (so the state isn't shown by color alone) */}
                {!achievement.earned && <p className="text-xs text-gray-500 mt-1">Not earned yet</p>}
              </div>
            ))}
          </div>
        </div>
      </div>   
    </div>
  );
}