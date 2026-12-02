import { useState, useRef, useEffect } from "react";
import { FileText, Clock3, BookOpen, MessageCircle, X, MoreVertical, Trash2, Upload, Plus, ChevronLeft, 
    ChevronRight, RotateCcw, Settings, Play, Pause,
} from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import Sidebar from "./sidebar";
import { findSubject, newId, saveSubject, today } from "../subjectStore";
import { reportSession, reportSubject, useStudyTime } from "../studyActivity";

export default function SubjectPage() {
    const { subjectId } = useParams();

    // key: a different link starts from that subject's own saved data
    return <SubjectEditor key={subjectId} subjectId={subjectId} />;
}

function SubjectEditor({ subjectId }) {
    const navigate = useNavigate();
    const [open, setOpen] = useState(false);
    const fileInputRef = useRef(null);
    const [addModule, setAddModule] = useState(false);
    const [activeTab, setActiveTab] = useState("Materials");
    const [selectedModuleId, setSelectedModuleId] = useState(null);
    const [activeMenu, setActiveMenu] = useState(null);

    // A link to a subject that doesn't exist yet opens blank. It is only saved once the user enters something.
    const [subject, setSubject] = useState(() => findSubject(subjectId) ?? { id: subjectId, name: "", icon: "", modules: [] });

    // Links to uploaded files only work until the page closes, so they are kept here and never saved
    const [fileUrls, setFileUrls] = useState({});

    const updateSubject = (changes) => {
        const updated = { ...subject, ...changes };
        setSubject(updated);
        saveSubject(updated);
    };

    const modules = subject.modules;
    const selectedModule = modules.find((module) => module.id === selectedModuleId) ?? null;
    const materials = selectedModule?.materials ?? [];
    const flashcards = selectedModule?.flashcards ?? [];
    const qas = selectedModule?.qas ?? [];

    const updateSelectedModule = (changes) => {
        updateSubject({ modules: modules.map((module) => (module.id === selectedModuleId ? { ...module, ...changes } : module)) });
    };


    const tabs = [
        { name: "Materials", icon: FileText },
        { name: "Flashcards", icon: BookOpen },
        { name: "Q&A", icon: MessageCircle },
        { name: "Study Timer", icon: Clock3 }
    ];

    const addQA = (e) => {
        e.preventDefault();

        if (!newQA.question.trim() || !newQA.answer.trim()) return;

        updateSelectedModule({ qas: [...qas, {
            id: newId(),
            question: newQA.question.trim(),
            answer: newQA.answer.trim(),
            date: today(),
        }] });

        setNewQA({ question: "", answer: "" });
    };

const [newQA, setNewQA] = useState({ question: "", answer: "" });

    const [newFlashcard, setNewFlashcard] = useState({ question: "", answer: "" });
    const [currentCard, setCurrentCard] = useState(0);
    const [showAnswer, setShowAnswer] = useState(false);

    const handleUpload = (e) => {
        const files = Array.from(e.target.files);

        const newMaterials = files.map((file) => ({
        id: newId(),
        name: file.name,
        date: today(),
        }));

        setFileUrls((prev) => {
            const urls = { ...prev };
            newMaterials.forEach((material, index) => { urls[material.id] = URL.createObjectURL(files[index]); });
            return urls;
        });
        updateSelectedModule({ materials: [...newMaterials, ...materials] });
        e.target.value = "";
    };

    const addFlashcard = (e) => {
        e.preventDefault();

        if (!newFlashcard.question.trim() || !newFlashcard.answer.trim()) return;

        updateSelectedModule({ flashcards: [...flashcards, { id: newId(), ...newFlashcard }] });
        setNewFlashcard({ question: "", answer: "" });
    };

    const changeCard = (index) => {
        setCurrentCard(index);
        setShowAnswer(false);
    };


    const [newModules, setNewModules] = useState({
        name: "",
        date: "",
    });

    const addModules = (e) => {
        e.preventDefault();

        if (!newModules.name.trim()) return;

        const newModule = {
            id: newId(),
            name: newModules.name.trim(),
            date: today(),
            materials: [],
            flashcards: [],
            qas: [],
        };

        updateSubject({ modules: [...modules, newModule] });
        closeAddModule();
    };

    const closeAddModule = () => {
        setNewModules({ name: "", date: "" });
        setAddModule(false);
    };

    const [pomodoroDuration, setPomodoroDuration] = useState(25);
    const [timerMode, setTimerMode] = useState("Pomodoro");
    const [timeLeft, setTimeLeft] = useState(25 * 60);
    const [isRunning, setIsRunning] = useState(false);
    const [sessionsCompleted, setSessionsCompleted] = useState(0);
    const [showTimerSettings, setShowTimerSettings] = useState(false);
    const [customDuration, setCustomDuration] = useState("25");

    const timerModes = [
        { name: "Pomodoro", minutes: pomodoroDuration, label: "Study Session" },
        { name: "Short Break", minutes: 5, label: "Short Break" },
        { name: "Long Break", minutes: 15, label: "Long Break" },
    ];


    const selectedTimer = timerModes.find((mode) => mode.name === timerMode);
    const totalTime = selectedTimer.minutes * 60;
    const progress = (totalTime - timeLeft) / totalTime;
    const circumference = 2 * Math.PI * 90;

    const formatTime = (seconds) => {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        return `${String(minutes).padStart(2, "0")}:${String(remainingSeconds).padStart(2, "0")}`;
    };

    const changeTimerMode = (mode) => {
        setTimerMode(mode.name);
        setTimeLeft(mode.minutes * 60);
        setIsRunning(false);
    };

    const handleSetDuration = (e) => {
        e.preventDefault();

        const duration = Number(customDuration);

        if (!Number.isInteger(duration) || duration < 1 || duration > 180) return;

        setPomodoroDuration(duration);

        if (timerMode === "Pomodoro") {
            setTimeLeft(duration * 60);
            setIsRunning(false);
        }

        setShowTimerSettings(false);
    };

    const resetTimer = () => {
        setTimeLeft(selectedTimer.minutes * 60);
        setIsRunning(false);
    };

    useEffect(() => {
        if (!isRunning) return;

        const interval = setInterval(() => {
            setTimeLeft((prev) => {
                if (prev <= 1) {
                    clearInterval(interval);
                    setIsRunning(false);

                    if (timerMode === "Pomodoro") {
                        setSessionsCompleted((count) => count + 1);
                    }

                    return 0;
                }

                return prev - 1;
            });
        }, 1000);

        return () => clearInterval(interval);
    }, [isRunning, timerMode]);

    // A finished Pomodoro counts as study time. Breaks don't.
    const timerReported = useRef(false);
    useEffect(() => {
        if (timeLeft !== 0) {
            timerReported.current = false;
            return;
        }
        if (timerMode !== "Pomodoro" || timerReported.current) return;
        timerReported.current = true;
        reportSession("study_timer", pomodoroDuration, subject);
    }, [timeLeft, timerMode, pomodoroDuration, subject]);

    // Time on a tab counts only if there's something there to study. It stops
    // while the timer runs, so the same minutes aren't counted twice.
    const tabHasContent = {
        Materials: materials.length > 0,
        Flashcards: flashcards.length > 0,
        "Q&A": qas.length > 0,
    };
    const tabActivities = { Materials: "ppt_review", Flashcards: "flashcards", "Q&A": "qa_practice" };
    useStudyTime(!isRunning && tabHasContent[activeTab] ? tabActivities[activeTab] : null, subject);

    return (
        <div className="flex h-dvh bg-[#ccd5ae] select-none">
            {/* SIDEBAR */}
            <Sidebar open={open} setOpen={setOpen} />

            {/* MAIN CONTENT */}
            <div className="flex-1 min-w-0 p-3 md:p-6 overflow-y-auto [&::-webkit-scrollbar]:hidden [scrollbar-width:none]">

                
                {/* HEADER */}
                {!selectedModule ? (
                    <div className="md:p-6 max-w-7xl md:min-w-60 mx-auto">

                        <div className="flex items-center justify-between gap-3 mb-6">

                            {/* SUBJECT HEADER: type here to name or rename the subject */}
                            <input
                                type="text"
                                value={subject.name}
                                onChange={(e) => updateSubject({ name: e.target.value })}
                                onBlur={() => { if (subject.name.trim()) reportSubject(subject); }}
                                placeholder="Enter subject name"
                                aria-label="Subject name"
                                autoFocus={!subject.name}
                                className="flex-1 min-w-0 bg-transparent text-2xl font-bold text-[#054A29] placeholder:text-[#588157] outline-none border-b-2 border-transparent hover:border-[#a3b18a] focus:border-[#588157] transition"
                            />

                            {/* BACK BUTTON */}
                            <button type="button" aria-label="Back to dashboard" onClick={() => navigate("/dashboard")} className="flex items-center gap-2 font-bold text-[#137547] hover:text-[#054A29] transition">
                                <X size={20} />
                            </button>

                        </div>
                        <div className="bg-[#f3f5dd] border border-[#e9edc9] p-6 rounded-2xl mb-5 shadow-xl max-w-7xl min-w-60 mx-auto">
                            {/* HEADER */}
                            <div className="flex items-center justify-between mb-6">
                                <h2 className="text-xl text-[#344E41] font-bold">Modules</h2>
                                <button type="button" onClick={() => { setNewModules({ name: "", date: "" }); setAddModule(true); }} className="flex items-center gap-2 bg-[#588157] hover:bg-[#137547] text-white px-4 py-2.5 rounded-lg text-sm font-medium transition">
                                    Add
                                </button>
                            </div>

                            {/* MODULES */}
                            <div className="space-y-3">
                                {modules.length === 0 && (
                                    <p className="text-center text-gray-500 py-10">No modules yet. Add your first one.</p>
                                )}
                                {modules.map((module) => (
                                    <div key={module.id} onClick={() => { setSelectedModuleId(module.id); setActiveTab("Materials"); changeCard(0); }} className="bg-[#FEFAE0] border border-[#DDE7C7] shadow-sm rounded-xl px-4 py-4 flex items-center justify-between cursor-pointer hover:bg-[#F5F0D5] transition">
                                        <div>
                                            <h3 className="font-semibold text-base text-gray-900">{module.name}</h3>
                                            <p className="text-sm italic text-gray-500">{module.date}</p>
                                        </div>
                                        <div className="relative" onClick={(e) => e.stopPropagation()}>
                                            <button type="button" onClick={() => setActiveMenu(activeMenu === module.id ? null : module.id)} className="p-2 rounded-lg text-black hover:bg-white/50 transition">
                                                <MoreVertical size={20} />
                                            </button>
                                            {activeMenu === module.id && (
                                                <div className="absolute right-0 top-full z-10 w-32 bg-white border border-gray-200 rounded-lg shadow-lg py-1">
                                                    <button type="button" onClick={() => { updateSubject({ modules: modules.filter((item) => item.id !== module.id) }); setActiveMenu(null); }} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-red-600 hover:bg-red-50 transition">
                                                        <Trash2 size={16} />
                                                        Delete
                                                    </button>
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="md:p-6 max-w-7xl md:min-w-60 mx-auto">

{/* ADD MODULE FUNCTION */}
                        <div className="flex items-center justify-between mb-6">
                            {/* MODULE TITLE */}
                            <h1 className="text-2xl sm:text-2xl font-bold text-[#054A29]">{selectedModule.name}</h1>

                            {/* BACK BUTTON */}
                            <button type="button" onClick={() => setSelectedModuleId(null)} className="flex items-center gap-2 font-bold text-[#137547] hover:text-[#054A29] transition">
                                <X size={20} />
                            </button>
                        </div>

                        {/* TABS */}
                        <div className="grid grid-cols-4 bg-[#f3f5dd] shadow-xl rounded-full p-1 mb-6 gap-1">
                            {tabs.map(({ name, icon: Icon }) => (
                                <button key={name} onClick={() => setActiveTab(name)} className={`flex items-center justify-center gap-2 py-2 px-1 rounded-full text-xs sm:text-sm font-semibold transition ${activeTab === name ? "bg-white text-[#2A9134] shadow-sm" : "text-[#054A29] hover:bg-[#E9EDC9]"}`}>
                                    <Icon size={16} className="hidden sm:block" />
                                    {name}
                                </button>
                            ))}
                        </div>

                {/*MATERIALS */}
                        {activeTab === "Materials" && (
                            <div className="bg-[#f3f5dd] border border-[#e9edc9] p-6 rounded-2xl mb-5 shadow-xl max-w-7xl min-w-60 mx-auto"> 
                                {/* HEADER */}
                                <div className="flex items-center justify-between mb-6">
                                    <h2 className="text-xl text-[#344E41] font-bold">Study Materials</h2>
                                    <button onClick={() => fileInputRef.current.click()} className="flex items-center gap-2 bg-[#588157] hover:bg-[#137547] text-white px-4 py-2.5 rounded-lg text-sm font-medium transition">
                                        <Upload size={16} />
                                        upload
                                    </button>
                                      <input ref={fileInputRef} type="file" accept=".ppt,.pptx, .pdf, .docs" multiple className="hidden" onChange={handleUpload} />
                                </div>  

                            <div className="space-y-3">
                                {materials.length === 0 ? (
                                    <p className="text-center text-gray-500 py-10">No materials uploaded yet.</p>
                                    ) : (
                                        materials.map(file => (
                                        <div key={file.id} className="flex items-center justify-between gap-3 shadow-md bg-white hover:bg-[#FEFAE0] rounded-xl p-3 sm:p-4 transition">
                                            <div className="flex items-center gap-3 min-w-0">
                                            <div className="bg-orange-100 text-orange-600 p-3 rounded-xl shrink-0">
                                                <FileText size={20} />
                                            </div>

                                            <div className="min-w-0">
                                                <p className="font-semibold text-sm sm:text-base text-gray-900 truncate">{file.name}</p>
                                                <p className="text-xs sm:text-sm text-gray-500">Uploaded on {file.date}</p>
                                            </div>
                                            </div>

                                            <button onClick={() => window.open(fileUrls[file.id], "_blank")} disabled={!fileUrls[file.id]} title={fileUrls[file.id] ? undefined : "Files aren't stored yet. Upload it again to open it."} className="border border-gray-300 bg-white hover:bg-gray-100 disabled:opacity-40 disabled:cursor-not-allowed px-4 py-2 rounded-lg text-sm font-medium shrink-0">
                                            Open
                                            </button>
                                        </div>
                                        ))
                                    )}
                                </div>
                            </div>    
                        )}   
                {/*FLASHCARD */}
                        {activeTab === "Flashcards" && (
                            <div className="space-y-6 max-w-7xl mx-auto">

                                {/* CREATE FLASHCARD */}
                                <div className="bg-[#f3f5dd] border border-[#e9edc9] p-6 rounded-2xl mb-5 shadow-xl max-w-7xl min-w-60 mx-auto">
                                    <h2 className="text-xl font-bold text-gray-900 mb-6">Create Flashcard</h2>

                                    <form onSubmit={addFlashcard} className="space-y-4">
                                        <div>
                                            <label className="block text-sm font-medium text-gray-900 mb-1">Question</label>
                                            <input type="text" value={newFlashcard.question} onChange={(e) => setNewFlashcard({ ...newFlashcard, question: e.target.value })} placeholder="Enter question" className="w-full bg-white shadow-md rounded-lg px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-[#BFD8BD]" required />
                                        </div>

                                        <div>
                                            <label className="block text-sm font-medium text-gray-900 mb-1">Answer</label>
                                            <textarea value={newFlashcard.answer} onChange={(e) => setNewFlashcard({ ...newFlashcard, answer: e.target.value })} placeholder="Enter answer" rows={3} className="w-full bg-white shadow-md rounded-lg px-3 py-2.5 text-sm outline-none resize-none focus:ring-2 focus:ring-[#BFD8BD]" required />
                                        </div>

                                        <button type="submit" className="flex items-center gap-2 bg-[#588157] hover:bg-[#137547] text-white px-4 py-2.5 rounded-lg text-sm font-semibold transition">
                                            <Plus size={18} />
                                            Add Flashcard
                                        </button>
                                    </form>
                                </div>

                                {/* FLASHCARD VIEWER */}
                                <div className="bg-[#f3f5dd] border border-[#e9edc9] p-6 rounded-2xl mb-5 shadow-xl max-w-7xl min-w-60 mx-auto">
                                    <div className="flex items-center justify-between mb-6">
                                        <h2 className="text-xl font-bold text-gray-900">Flashcard Viewer</h2>
                                        <span className="text-sm text-gray-700">{flashcards.length === 0 ? 0 : currentCard + 1} / {flashcards.length}</span>
                                    </div>

                                    {flashcards.length === 0 ? (
                                        <div className="flex items-center justify-center h-64 text-gray-500">
                                            No flashcards available. Create your first flashcard above.
                                        </div>
                                    ) : (
                                        <>
                                           {/* FLASHCARD FLIPS*/}
                                            <div className="min-h-64 [perspective:1000px] cursor-pointer" onClick={() => setShowAnswer(!showAnswer)}>
                                                <div className={`relative min-h-64 w-full transition-transform duration-700 [transform-style:preserve-3d] ${showAnswer ? "[transform:rotateY(180deg)]" : ""}`}>

                                                    {/* QUESTION SIDE */}
                                                    <div className="absolute inset-0 min-h-64 p-6 bg-gradient-to-r from-[#0f3375] to-[#4b9cf9] rounded-2xl shadow-lg flex flex-col items-center justify-center text-center [backface-visibility:hidden]">
                                                        <p className="text-sm text-blue-100 mb-3">Question</p>
                                                        <h3 className="text-lg sm:text-xl font-bold text-white max-w-3xl">
                                                            {flashcards[currentCard].question}
                                                        </h3>
                                                        <p className="text-sm text-blue-200 mt-5">Click to reveal answer</p>
                                                    </div>

                                                    {/* ANSWER SIDE */}
                                                    <div className="absolute inset-0 min-h-64 p-6 bg-gradient-to-r from-[#588157] to-[#344E41] rounded-2xl shadow-lg flex flex-col items-center justify-center text-center [backface-visibility:hidden] [transform:rotateY(180deg)]">
                                                        <p className="text-sm text-green-100 mb-3">Answer</p>
                                                        <h3 className="text-lg sm:text-xl font-bold text-white max-w-3xl">
                                                            {flashcards[currentCard].answer}
                                                        </h3>
                                                        <p className="text-sm text-green-200 mt-5">Click to view question</p>
                                                    </div>

                                                </div>
                                            </div>
                                            {/* NAVIGATION */}
                                            <div className="grid grid-cols-[1fr_auto_1fr] gap-3 mt-6">
                                                <button type="button" onClick={() => changeCard(Math.max(0, currentCard - 1))} disabled={currentCard === 0} className="flex items-center bg-white shadow-sm justify-center gap-2 border border-gray-300 hover:bg-gray-100 disabled:opacity-40 disabled:cursor-not-allowed rounded-lg py-2.5 text-sm font-semibold transition">
                                                    <ChevronLeft size={18} />
                                                    Previous
                                                </button>

                                                <button type="button" onClick={() => setShowAnswer(false)} className="flex items-center justify-center bg-white shadow-sm border border-gray-300 hover:bg-gray-100 rounded-lg p-2.5 transition" title="Reset card">
                                                    <RotateCcw size={18} />
                                                </button>

                                                <button type="button" onClick={() => changeCard(Math.min(flashcards.length - 1, currentCard + 1))} disabled={currentCard === flashcards.length - 1} className="flex items-center justify-center gap-2 border bg-white shadow-sm border-gray-300 hover:bg-gray-100 disabled:opacity-40 disabled:cursor-not-allowed rounded-lg py-2.5 text-sm font-semibold transition">
                                                    Next
                                                    <ChevronRight size={18} />
                                                </button>
                                            </div>
                                        </>
                                    )}
                                </div>
                            </div>
                        )}
                {/* STUDY TIMER */}
                        {activeTab === "Study Timer" && (
                            <div className="bg-[#f3f5dd] border border-[#e9edc9] rounded-2xl p-6 max-w-7xl min-w-60 mx-auto shadow-sm">

                                <div className="max-w-md mx-auto">

                                    {/* HEADER */}
                                    <div className="flex items-center justify-between mb-8">
                                        <h2 className="text-2xl font-bold text-gray-900">Study Timer</h2>
                                        <button type="button" onClick={() => { setCustomDuration(String(pomodoroDuration)); setShowTimerSettings(true); }} className="p-2.5 border border-gray-200 rounded-lg hover:bg-gray-100 transition">
                                            <Settings size={18} />
                                        </button>
                                    </div>

                                    {/* TIMER SETTINGS MODAL */}
                                    {showTimerSettings && (
                                        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
                                            <div className="w-full max-w-lg bg-white rounded-xl shadow-2xl p-6">

                                                {/* HEADER */}
                                                <div className="flex items-center justify-between mb-7">
                                                    <h2 className="text-lg font-semibold text-gray-900">Timer Settings</h2>
                                                    <button type="button" onClick={() => setShowTimerSettings(false)} className="text-gray-500 hover:text-gray-800 transition">
                                                        <X size={20} />
                                                    </button>
                                                </div>

                                                {/* CUSTOM DURATION */}
                                                <form onSubmit={handleSetDuration}>
                                                    <label className="block text-sm font-medium text-gray-900 mb-1">
                                                        Custom Duration (minutes)
                                                    </label>

                                                    <input
                                                        type="number"
                                                        min="1"
                                                        max="180"
                                                        value={customDuration}
                                                        onChange={(e) => setCustomDuration(e.target.value)}
                                                        className="w-full bg-gray-100 rounded-lg px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-[#BAD4AA] mb-4"
                                                        required
                                                    />

                                                    <button type="submit" className="w-full bg-[#588157] hover:bg-[#137547] text-white py-2.5 rounded-lg text-sm font-semibold transition">
                                                        Set Duration
                                                    </button>
                                                </form>

                                            </div>
                                        </div>
                                    )}

                                    {/* TIMER MODES */}
                                    <div className="grid grid-cols-3 gap-2 mb-10">
                                        {timerModes.map((mode) => (
                                            <button key={mode.name} type="button" onClick={() => changeTimerMode(mode)} className={`border-2 rounded-xl py-3 px-1 transition ${timerMode === mode.name ? "border-[#BAD4AA] bg-[#EBF5DF] text-[#137547]" : "border-gray-200 text-gray-900 hover:bg-gray-50"}`}>
                                                <p className="text-sm font-semibold">{mode.name}</p>
                                                <p className="text-sm mt-1">{mode.minutes} min</p>
                                            </button>
                                        ))}
                                    </div>

                                    {/* CIRCULAR TIMER */}
                                    <div className="flex justify-center mb-10">
                                        <div className="relative w-[min(420px,80vw)] aspect-square">

                                            <svg viewBox="0 0 200 200" className="w-full h-full -rotate-90">
                                                <circle cx="100" cy="100" r="90" fill="none" stroke="#E5E7EB" strokeWidth="8" />
                                                <circle cx="100" cy="100" r="90" fill="none" stroke="#137547" strokeWidth="8" strokeLinecap="round" strokeDasharray={circumference} strokeDashoffset={circumference * (1 - progress)} className="transition-all duration-1000" />
                                            </svg>

                                            {/* TIMER DOT */}
                                            <div className="absolute top-[2.5%] left-1/2 -translate-x-1/2 w-[18px] h-[18px] bg-[#137547] rounded-full" />

                                            {/* TIMER TEXT */}
                                            <div className="absolute inset-0 flex flex-col items-center justify-center">
                                                <h1 className="text-5xl sm:text-6xl font-bold text-gray-900 tabular-nums">
                                                    {formatTime(timeLeft)}
                                                </h1>
                                                <p className="text-sm text-gray-600 mt-1">{selectedTimer.label}</p>
                                            </div>

                                        </div>
                                    </div>

                                    {/* TIMER CONTROLS */}
                                    <div className="flex justify-center gap-4 mb-8">
                                        <button type="button" onClick={() => setIsRunning(!isRunning)} disabled={timeLeft === 0} className="flex items-center gap-3 bg-[#588157] hover:bg-[#137547] text-white disabled:opacity-50  px-5 py-3 rounded-lg text-sm font-semibold transition">
                                            {isRunning ? <Pause size={17} /> : <Play size={17} />}
                                            {isRunning ? "Pause" : "Start"}
                                        </button>

                                        <button type="button" onClick={resetTimer} className="flex items-center gap-3 border border-gray-300 hover:bg-gray-100 text-gray-800 px-5 py-3 rounded-lg text-sm font-semibold transition">
                                            <RotateCcw size={17} />
                                            Reset
                                        </button>
                                    </div>

                                    {/* COMPLETED SESSIONS */}
                                    <div className="bg-gray-50 rounded-xl shadow-md py-4 px-3 text-center">
                                        <p className="text-sm text-gray-600">
                                            Sessions completed today: <span className="font-bold text-gray-900">{sessionsCompleted}</span>
                                        </p>
                                    </div>

                                </div>
                            </div>
                        )}

            {/* Q&A */}
                        {activeTab === "Q&A" && (
                            <div className="space-y-6 max-w-7xl mx-auto">

                                {/* ADD Q&A */}
                                <div className="bg-[#f3f5dd] border border-[#e9edc9] p-6 rounded-2xl mb-5 shadow-xl max-w-7xl min-w-60 mx-auto">
                                    <h2 className="text-xl font-bold text-gray-900 mb-6">Add Q&A</h2>

                                    <form onSubmit={addQA} className="space-y-4">
                                        <div>
                                            <label className="block text-sm font-medium text-gray-900 mb-1">Question</label>
                                            <input type="text" value={newQA.question} onChange={(e) => setNewQA({ ...newQA, question: e.target.value })} placeholder="Enter question" className="w-full bg-white shadow-md bg-gray-100 rounded-lg px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-[#BFD8BD]" required />
                                        </div>

                                        <div>
                                            <label className="block text-sm font-medium text-gray-900 mb-1">Answer</label>
                                            <textarea value={newQA.answer} onChange={(e) => setNewQA({ ...newQA, answer: e.target.value })} placeholder="Enter answer" rows={3} className="w-full bg-white shadow-md bg-gray-100 rounded-lg px-3 py-2.5 text-sm outline-none resize-none focus:ring-2 focus:ring-[#BFD8BD]" required />
                                        </div>

                                        <button type="submit" className="flex items-center gap-2 bg-[#588157] hover:bg-[#137547] text-white px-4 py-2.5 rounded-lg text-sm font-semibold transition">
                                            <Plus size={18} />
                                            Add
                                        </button>
                                    </form>
                                </div>

                                {/* Q&A LIST */}
                                <div className="space-y-4">
                                    {qas.length === 0 ? (
                                        <div className="bg-white border border-gray-200 rounded-2xl p-8 text-center text-gray-500 shadow-sm">
                                            No questions and answers available yet.
                                        </div>
                                    ) : (
                                        qas.map((qa) => (
                                            <div key={qa.id} className="bg-white border border-gray-200 rounded-2xl p-6 shadow-md">
                                                <p className="text-sm sm:text-base text-gray-900 mb-3">
                                                    <span className="text-[#2A9134]">Q:</span> <span className="font-semibold">{qa.question}</span>
                                                </p>
                                                <p className="text-sm sm:text-base text-gray-700 mb-4">
                                                    <span className="text-[#2A9134]">A:</span> {qa.answer}
                                                </p>
                                                <p className="text-xs text-[#2A9134]">Created on {qa.date}</p>
                                            </div>
                                        ))
                                    )}
                                </div>

                            </div>
                        )}

                    </div>
                )}            
                
                {/* ADD MODULE FUNCTION */}
                {addModule && (
                    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
                        <div className="relative w-full max-w-lg bg-white rounded-xl shadow-2xl p-6">
                            {/* ADD MODULE HEADER */}
                            <div className="flex items-center justify-between mb-6">
                                <h2 className="text-xl font-semibold text-gray-900">Add New Module</h2>
                                <button type="button" onClick={closeAddModule} className="text-gray-500 hover:text-gray-800 transition">
                                    <X size={20} />
                                </button>
                            </div>

                            <form onSubmit={addModules}>
                                <div className="mb-5">
                                    <label className="block text-sm font-medium text-gray-700 mb-2">Module Name</label>
                                    <input
                                        type="text"
                                        value={newModules.name}
                                        onChange={(e) => setNewModules({ ...newModules, name: e.target.value })}
                                        placeholder="Enter module name"
                                        className="w-full border border-gray-300 rounded-xl px-4 py-3 outline-none focus:ring-2 focus:ring-blue-300"
                                        required
                                    />
                                </div>

                                <div className="flex justify-end gap-3">
                                    <button type="button" onClick={closeAddModule} className="px-5 py-2.5 rounded-xl border border-gray-300 text-gray-700 hover:bg-gray-100 transition">
                                        Cancel
                                    </button>
                                    <button type="submit" className="px-5 py-2.5 rounded-xl bg-[#588157] hover:bg-[#137547] text-white transition">
                                        Add Module
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}