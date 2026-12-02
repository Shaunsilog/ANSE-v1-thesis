
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./sidebar";
import { apiFetch } from "../api";
import { loadSubjects, newId, removeSubject, saveSubject } from "../subjectStore";
import { formatMinutes, reportSubject } from "../studyActivity";
import {
  BookOpen,
  FileText,
  Clock3,
  Brain,
  Plus,
  MoreVertical,
  Trash2,
  X,
  ChevronDown,
} from "lucide-react";

export default function Dashboard() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [activeMenu, setActiveMenu] = useState(null);
  const [showAddSubject, setShowAddSubject] = useState(false);  
  const [showColors, setShowColors] = useState(false);

  const subjectGradients = [
    "bg-gradient-to-br from-[#48cae4] to-[#023e8a]", //blue
    "bg-gradient-to-br from-teal-400 to-teal-700", //teal
    "bg-gradient-to-br from-[#cce3de] to-[#6b9080]", //mint green
    "bg-gradient-to-br from-[#ff99ac] to-[#ff0a54]", //pink
    "bg-gradient-to-br from-[#e9cfff] to-[#b28dff]", //lavender
    "bg-gradient-to-br from-[#fad1b4] to-[#fbbb8d]", //peach
    "bg-gradient-to-br from-[#90e0ef] to-[#0096c7]", //turquoise
    "bg-gradient-to-br from-[#dee2e6] to-[#6c757d]", //gray
  ];

  const gradientNames = [
    "Blue",
    "Teal",
    "Mint Green",
    "Pink",
    "Lavender",
    "Peach",
    "Turquoise",
    "Gray",
  ];

  const [newSubject, setNewSubject] = useState({
    name: "",
    icon: "",
    color: subjectGradients[0],
  });

  const [subjects, setSubjects] = useState(loadSubjects);

  const countMaterials = (subject) =>
    subject.modules.reduce((total, module) => total + module.materials.length, 0);

  const [stats, setStats] = useState(null);

  useEffect(() => {
    let closed = false;
    apiFetch("/api/progress/stats/")
      .then(async (response) => {
        if (response.ok && !closed) setStats(await response.json());
      })
      .catch(() => {});
    return () => {
      closed = true;
    };
  }, []);

  const dashboardData = {
    totalSubjects: subjects.length,
    studyMaterials: subjects.reduce((total, subject) => total + countMaterials(subject), 0),
    studyTimeToday: stats ? formatMinutes(stats.today_minutes) : "–",
    studyStreak: stats ? `${stats.streak_days} ${stats.streak_days === 1 ? "day" : "days"}` : "–",
  };

  const deleteSubject = (id) => {
    removeSubject(id);
    setSubjects((prev) => prev.filter((subject) => subject.id !== id));
    setActiveMenu(null);
  };

  const addSubject = (e) => {
    e.preventDefault();

    if (!newSubject.name.trim()) return;

    const subject = {
      id: newId(),
      name: newSubject.name.trim(),
      icon: newSubject.icon,
      color: newSubject.color,
      modules: [],
    };

    saveSubject(subject);
    reportSubject(subject);
    setSubjects((prev) => [...prev, subject]);

    setNewSubject({
      name: "",
      icon: "",
      color: subjectGradients[0],
    });

    setShowAddSubject(false);
    setShowColors(false);
  };

  return (
    <div className="flex h-dvh bg-[#ccd5ae] select-none">

      {/* SIDEBAR */}
      <Sidebar open={open} setOpen={setOpen} />

      {/* MAIN CONTENT */}
      <div className="flex-1 min-w-0 p-3 md:p-6 overflow-y-auto">

          <>

 {/* DASHBOARD AND HEADER CARD */}
            <div className="bg-[#f3f5dd] border border-[#e9edc9] p-4 md:p-6 rounded-2xl mb-5 shadow-xl max-w-7xl md:min-w-60 mx-auto">

              {/* HEADER */}
              <div className="mb-6 md:mb-8 flex items-center justify-between">
                <div>
                  <h2 className="text-2xl md:text-3xl text-[#344e41] font-bold">Dashboard</h2>
                  <p className="text-md mt-2 text-[#3a5a40]">Manage your subjects and study materials</p>
                </div>
              </div>

              {/* CARDS */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">

                {/* TOTAL SUBJECTS */}
                <div className="sm:min-w-50 flex items-center gap-3 bg-[#fefae0] border border-[#fefae0] p-4 rounded-xl shadow-md">
                  <div className="bg-amber-200 p-2 rounded-xl">
                    <BookOpen size={24} className="text-amber-700" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-800">Total Subjects</p>
                    <p className="text-xl font-semibold">{dashboardData.totalSubjects}</p>
                  </div>
                </div>

                {/* STUDY MATERIALS */}
                <div className="sm:min-w-50 flex items-center gap-3 bg-[#fefae0] border border-[#fefae0] p-4 rounded-xl shadow-md">
                  <div className="bg-orange-200 p-2 rounded-xl">
                    <FileText size={24} className="text-orange-700" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-800">Study Materials</p>
                    <p className="text-xl font-semibold">{dashboardData.studyMaterials}</p>
                  </div>
                </div>

                {/* STUDY TIME */}
                <div className="sm:min-w-50 flex items-center gap-3 bg-[#fefae0] border border-[#fefae0] p-4 rounded-xl shadow-md">
                  <div className="bg-yellow-200 p-2 rounded-xl">
                    <Clock3 size={24} className="text-yellow-700" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-800">Study Time Today</p>
                    <p className="text-xl font-semibold">{dashboardData.studyTimeToday}</p>
                  </div>
                </div>

                {/* STUDY STREAK */}
                <div className="sm:min-w-50 flex items-center gap-3 bg-[#fefae0] border border-[#fefae0] p-4 rounded-xl shadow-md">
                  <div className="bg-rose-200 p-2 rounded-xl">
                    <Brain size={24} className="text-rose-700" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-800">Study Streak</p>
                    <p className="text-xl font-semibold">{dashboardData.studyStreak}</p>
                  </div>
                </div>

              </div>
            </div>

{/* SUBJECT PART */}
            <div className="p-6 max-w-7xl min-w-60 mx-auto">

              {/* SUBJECT HEADER */}
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-[#054A29]">Your Subjects</h2>
                <button
                  type="button"
                  onClick={() => setShowAddSubject(true)}
                  className="flex items-center gap-2 bg-[#588157] hover:bg-[#137547] text-white px-4 py-2.5 rounded-lg text-sm font-medium transition"
                >
                  <Plus size={18} />
                  Add Subject
                </button>
              </div>

              {/* SUBJECT CARDS */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">

                {subjects.map((subject) => (
                  <div
                    key={subject.id}
                    onClick={() => navigate(`/subject/${subject.id}`)}
                    className="relative bg-[#fefae0] rounded-2xl shadow-xl overflow-visible hover:shadow-2xl hover:-translate-y-1 hover:bg-white transition-all duration-300 cursor-pointer"
                  >

                    {/* SUBJECT ICON HEADER */}
                    <div className={`relative ${subject.color || subjectGradients[0]} h-32 rounded-t-2xl flex items-center justify-center`}>
                      <span className="text-5xl">{subject.icon}</span>

                      {/* THREE-DOT MENU */}
                      <div className="absolute top-3 right-3">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setActiveMenu(activeMenu === subject.id ? null : subject.id);
                          }}
                          className="p-2 rounded-lg text-white hover:bg-black/20 transition"
                        >
                          <MoreVertical size={20} />
                        </button>

                        {/* DROPDOWN MENU */}
                        {activeMenu === subject.id && (
                          <div className="absolute right-0 top-10 z-20 w-44 bg-white border border-gray-200 rounded-xl shadow-lg py-2">
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                deleteSubject(subject.id);
                              }}
                              className="w-full flex items-center gap-2 px-4 py-2.5 text-sm text-red-600 hover:bg-red-50 transition"
                            >
                              <Trash2 size={16} />
                              Delete Subject
                            </button>
                          </div>
                        )}
                      </div>
                    </div>

                    {/* SUBJECT DETAILS */}
                    <div className="p-6">
                      <h3 className="text-xl font-bold text-slate-900 mb-2">{subject.name.trim() || "Untitled subject"}</h3>
                      <p className="text-sm text-slate-600 mb-1">{countMaterials(subject)} study materials</p>
                    </div>

                  </div>
                ))}

              </div>

              {/* EMPTY SUBJECTS */}
              {subjects.length === 0 && (
                <div className="bg-white border border-gray-200 rounded-2xl p-10 text-center">
                  <BookOpen size={40} className="mx-auto mb-3 text-gray-400" />
                  <h3 className="text-lg font-semibold text-slate-800">No subjects yet</h3>
                  <p className="text-sm text-slate-500 mt-1">Your subjects will appear here.</p>
                </div>
              )}

{/* ADD SUBJECT FUNCTION */}
              {showAddSubject && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">

                  <div className="relative w-full max-w-lg bg-white rounded-xl shadow-2xl p-6">

                    {/* MODAL HEADER */}
                    <div className="flex items-center justify-between mb-6">
                      <h2 className="text-xl font-semibold text-gray-900">Add New Subject</h2>
                      <button
                        type="button"
                        onClick={() => {
                          setShowAddSubject(false);
                          setShowColors(false);
                        }}
                        className="text-gray-500 hover:text-gray-800 transition"
                      >
                        <X size={20} />
                      </button>
                    </div>

                    <form onSubmit={addSubject}>

                      {/* SUBJECT NAME */}
                      <div className="mb-4">
                        <label className="block text-sm font-medium mb-2">Subject Name</label>
                        <input
                          type="text"
                          value={newSubject.name}
                          onChange={(e) => setNewSubject({ ...newSubject, name: e.target.value })}
                          placeholder="e.g., Physics"
                          required
                          className="w-full bg-gray-100 border border-gray-200 rounded-lg px-3 py-3 text-sm outline-none focus:ring-2 focus:ring-blue-300"
                        />
                      </div>

                      {/* SUBJECT ICON */}
                      <div className="mb-4">
                        <label className="block text-sm font-medium mb-2">Icon (Emoji)</label>
                        <input
                          type="text"
                          value={newSubject.icon}
                          onChange={(e) => setNewSubject({ ...newSubject, icon: e.target.value })}
                          placeholder=""
                          className="w-full bg-gray-100 border border-gray-200 rounded-lg px-3 py-3 text-sm outline-none focus:ring-2 focus:ring-blue-300"
                        />
                      </div>

                      {/* SUBJECT COLOR */}
                      <div className="relative mb-5">
                        <label className="block text-sm font-medium mb-2">Color</label>

                        <button
                          type="button"
                          onClick={() => setShowColors(!showColors)}
                          className="w-full flex items-center justify-between bg-gray-100 border border-gray-200 rounded-lg px-3 py-3 text-sm"
                        >
                          <div className="flex items-center gap-3">
                            <div className={`w-8 h-6 rounded-md ${newSubject.color}`} />
                            <span>{gradientNames[subjectGradients.indexOf(newSubject.color)]}</span>
                          </div>
                          <ChevronDown size={18} className="text-gray-400" />
                        </button>

                        {/* GRADIENT OPTIONS */}
                        {showColors && (
                          <div className="absolute bottom-full mb-2 left-0 w-full z-20 bg-white border border-gray-200 rounded-xl shadow-lg p-3">
                            <div className="grid grid-cols-2 gap-3">
                              {subjectGradients.map((gradient, index) => (
                                <button
                                  key={gradient}
                                  type="button"
                                  onClick={() => {
                                    setNewSubject({ ...newSubject, color: gradient });
                                    setShowColors(false);
                                  }}
                                  className={`flex items-center gap-2 p-2 rounded-lg border transition ${
                                    newSubject.color === gradient
                                      ? "border-blue-500 bg-blue-50"
                                      : "border-gray-100 hover:bg-gray-50"
                                  }`}
                                >
                                  <div className={`w-10 h-7 rounded-md ${gradient}`} />
                                  <span className="text-sm">{gradientNames[index]}</span>
                                </button>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>

                      {/* ADD BUTTON */}
                      <button
                        type="submit"
                        className="w-full bg-[#588157] hover:bg-[#137547] text-white py-3 rounded-lg text-sm font-semibold transition"
                      >
                        Add Subject
                      </button>

                    </form>
                  </div>
                </div>
              )}

            </div>
          </>

      </div>
    </div>
  );
}
