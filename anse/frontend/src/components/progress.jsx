import { useEffect, useState } from "react";
import Sidebar from "./sidebar";
import { Clock3, Award, Target, Brain, TrendingUp } from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  PieChart, Pie, Cell, BarChart, Bar} from "recharts";
import { apiFetch, errorMessage } from "../api";
import { formatMinutes } from "../studyActivity";

const PERIODS = {
    "This Week": { key: "week", previous: "last week" },
    "This Month": { key: "month", previous: "last month" },
};

function toHours(minutes) {
    return Number((minutes / 60).toFixed(2));
}

// Dates arrive as YYYY-MM-DD. The added time keeps them on the same day in any timezone.
function dayLabel(date, periodKey) {
    const day = new Date(`${date}T00:00:00`);
    return periodKey === "week"
        ? day.toLocaleDateString("en-US", { weekday: "short" })
        : String(day.getDate());
}

function EmptyChart({ children }) {
    return <p className="h-full flex items-center justify-center text-center text-sm text-gray-500 px-4">{children}</p>;
}

export default function Progress() {
    const [open, setOpen] = useState(false);
    const [period, setPeriod] = useState("This Week");
    const [stats, setStats] = useState(null);
    const [loadedKey, setLoadedKey] = useState(null);
    const [loadError, setLoadError] = useState("");

    const { key: periodKey, previous: previousLabel } = PERIODS[period];

    useEffect(() => {
        let closed = false;
        apiFetch(`/api/progress/stats/?period=${periodKey}`)
            .then(async (response) => {
                if (closed) return;
                if (response.ok) {
                    const data = await response.json();
                    if (closed) return;
                    setStats(data);
                    setLoadError("");
                } else {
                    setLoadError(await errorMessage(response, "Couldn't load your progress."));
                }
                setLoadedKey(periodKey);
            })
            .catch(() => {
                if (closed) return;
                setLoadError("Can't reach the server. Please try again.");
                setLoadedKey(periodKey);
            });
        return () => {
            closed = true;
        };
    }, [periodKey]);

    const loading = loadedKey !== periodKey;
    const streak = stats?.streak_days ?? 0;
    const hasScore = stats?.average_score !== null && stats?.average_score !== undefined;

    const progressData = stats && {
        studyTime: formatMinutes(stats.total_minutes),
        studyTimeChange: `${formatMinutes(stats.previous_minutes)} ${previousLabel}`,

        averageScore: hasScore ? `${stats.average_score}%` : "–",
        scoreChange: hasScore ? period : "No quizzes taken yet",

        sessions: stats.sessions,
        sessionsMessage: period,

        studyStreak: `${streak} ${streak === 1 ? "day" : "days"}`,
        streakMessage: streak > 0 ? "Keep it up!" : "Study today to start one",
    };

    const studyTimeData = (stats?.daily ?? []).map((day) => ({
        day: dayLabel(day.date, periodKey),
        hours: day.minutes === null ? null : toHours(day.minutes),
    }));

    const activityData = (stats?.activity ?? []).map((item) => ({ name: item.name, value: item.minutes }));

    const subjectData = (stats?.subjects ?? []).map((item) => ({ subject: item.subject, hours: toHours(item.minutes) }));

    const chartColors = ["#2344B3", "#0891B2", "#0284C7", "#11758E", "#6366F1"];

    const cardStyle = "bg-white border border-gray-200 rounded-2xl shadow-sm p-5 sm:p-6 min-w-0";

    if (!stats) {
        return (
            <div className="flex h-dvh bg-[#ccd5ae] select-none">
                <Sidebar open={open} setOpen={setOpen} />
                <div className="flex-1 min-w-0 flex items-center justify-center p-6 text-center text-[#344e41]">
                    <p role={loadError ? "alert" : "status"}>{loadError || "Loading your progress..."}</p>
                </div>
            </div>
        );
    }

    return (
        <div className="flex h-dvh bg-[#ccd5ae] select-none">

            {/* SIDEBAR */}
            <Sidebar open={open} setOpen={setOpen} />

            {/* MAIN CONTENT */}
            <div className="flex-1 min-w-0 p-3 md:p-6 overflow-y-auto ">

{/*PROGRESS AND ANALYSIS CARD*/}
                <div className="bg-[#f3f5dd] border border-[#e9edc9] p-4 md:p-6 mb-5 rounded-2xl shadow-xl max-w-7xl md:min-w-60 mx-auto">

                    {/* HEADER (phones: title on top, dropdown below) */}
                    <div className="mb-6 md:mb-8 flex max-md:flex-col max-md:items-start max-md:gap-4 md:items-center justify-between">

                        {/*TEXT */}
                        <div>
                            <h2 className="text-2xl md:text-3xl text-[#344e41] font-bold">Progress and Analysis</h2>
                            <p className="text-md mt-2 text-[#3a5a40]">Track your learning journey and insights</p>
                            {loadError && <p role="alert" className="text-sm mt-2 text-red-700">{loadError}</p>}
                        </div>

                        {/* PERIOD SELECT */}
                        <div>
                            <select
                                value={period}
                                onChange={(e) => setPeriod(e.target.value)}
                                aria-label="Time period"
                                aria-busy={loading}
                                className="bg-[#fefae0] border border-[#ccd5ae] px-4 py-3 rounded-xl text-sm font-medium outline-none cursor-pointer">
                                <option value="This Week">This Week</option>
                                <option value="This Month">This Month</option>
                            </select>
                        </div>
                    </div>

                    {/* STATISTIC CARD */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">

                        {/* TOTAL STUDY TIME */}
                        <div className="bg-gradient-to-b from-[#c19ee0] via-[#a06cd5] to-[#47126b] text-white rounded-2xl p-6">

                            <div className="flex items-center justify-between">
                                <Clock3 size={32} />
                                <TrendingUp size={20} />
                            </div>

                            <p className="mt-5 text-sm">Total Study Time</p>
                            <h3 className="text-3xl font-bold mt-1">{progressData.studyTime}</h3>
                            <p className="text-sm mt-2 text-blue-100">{progressData.studyTimeChange}</p>

                        </div>


                        {/* AVERAGE SCORE */}
                        <div className="bg-gradient-to-b from-[#88d4ab] via-[#358f80] to-[#036666] text-white rounded-2xl p-6">

                            <div className="flex items-center justify-between">
                                <Award size={32} />
                                <TrendingUp size={20} />
                            </div>

                            <p className="mt-5 text-sm">Average Score</p>
                            <h3 className="text-3xl font-bold mt-1">{progressData.averageScore}</h3>
                            <p className="text-sm mt-2 text-cyan-100">{progressData.scoreChange}</p>

                        </div>


                        {/* STUDY SESSIONS */}
                        <div className="bg-gradient-to-b  from-[#ff9ebb] via-[#e05780] to-[#602437] text-white rounded-2xl p-6">

                            <div className="flex items-center justify-between">
                                <Target size={32} />
                                <TrendingUp size={20} />
                            </div>

                            <p className="mt-5 text-sm">Study Sessions</p>
                            <h3 className="text-3xl font-bold mt-1">{progressData.sessions}</h3>
                            <p className="text-sm mt-2 text-indigo-100">{progressData.sessionsMessage}</p>

                        </div>


                        {/* STUDY STREAK */}
                        <div className="bg-gradient-to-b from-[#48cae4] via-[#0077b6] to-[#03045e] text-white rounded-2xl p-6">

                            <div className="flex items-center justify-between">
                                <Brain size={32} />
                                <TrendingUp size={20} />
                            </div>

                            <p className="mt-5 text-sm">Study Streak</p>
                            <h3 className="text-3xl font-bold mt-1">{progressData.studyStreak}</h3>
                            <p className="text-sm mt-2 text-teal-100">{progressData.streakMessage}</p>

                        </div>

                    </div>
                </div>

{/* CHARTS CARD */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 md:gap-6 mb-5 max-w-7xl md:min-w-60 mx-auto">

                    {/* STUDY TIME TREND */}
                    <div className={cardStyle}>
                        <h2 className="text-lg font-semibold text-slate-900 mb-5">
                            Study Time Trend
                        </h2>

                        <div className="h-[280px] w-full">
                            <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={studyTimeData} margin={{ top: 5, right: 8, left: -10, bottom: 0 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                                <XAxis dataKey="day" tick={{ fill: "#64748B", fontSize: 12 }} />
                                <YAxis domain={[0, (max) => Math.max(1, Math.ceil(max))]} allowDecimals={false} tick={{ fill: "#64748B", fontSize: 12 }} />
                                <Tooltip formatter={(value) => [formatMinutes(Math.round(value * 60)), "Study Time"]} />
                                <Legend wrapperStyle={{ fontSize: 13, color: "#6366F1" }} />
                                <Line type="monotone" dataKey="hours" name="Study Hours" stroke="#6366F1" strokeWidth={2} dot={{ r: 4, fill: "#6366F1" }} activeDot={{ r: 6 }} />
                            </LineChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* ACTIVITY DISTRIBUTION */}
                    <div className={cardStyle}>
                        <h2 className="text-lg font-semibold text-slate-900 mb-5">
                            Activity Distribution
                        </h2>

                        <div className="h-[280px] w-full">
                            {activityData.length === 0 ? (
                                <EmptyChart>No study activity {period.toLowerCase()} yet.</EmptyChart>
                            ) : (
                            <ResponsiveContainer width="100%" height="100%">
                            <PieChart margin={{ top: 10, right: 10, bottom: 10, left: 10 }}>
                                <Pie
                                data={activityData}
                                dataKey="value"
                                nameKey="name"
                                cx="50%"
                                cy="50%"
                                outerRadius="58%"
                                label={({ name, percent }) => `${name} ${Math.round(percent * 100)}%`}
                                labelLine={false}
                                fontSize={12}
                                >
                                {activityData.map((entry, index) => (
                                    <Cell key={entry.name} fill={chartColors[index % chartColors.length]} />
                                ))}
                                </Pie>
                                <Tooltip formatter={(value) => formatMinutes(value)} />
                            </PieChart>
                            </ResponsiveContainer>
                            )}
                        </div>
                    </div>

                    {/* STUDY TIME BY SUBJECT */}
                    <div className={`${cardStyle} lg:col-span-2`}>
                        <h2 className="text-lg font-semibold text-slate-900 mb-5">
                            Study Time by Subject
                        </h2>

                        <div className="h-[300px] w-full">
                            {subjectData.length === 0 ? (
                                <EmptyChart>Study inside a subject and it will appear here.</EmptyChart>
                            ) : (
                            <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={subjectData} margin={{ top: 5, right: 5, left: -10, bottom: 0 }} barGap={4}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                                <XAxis dataKey="subject" tick={{ fill: "#64748B", fontSize: 12 }} />
                                <YAxis domain={[0, (max) => Math.max(1, Math.ceil(max))]} allowDecimals={false} tick={{ fill: "#64748B", fontSize: 12 }} />
                                <Tooltip formatter={(value) => [formatMinutes(Math.round(value * 60)), "Study Time"]} />
                                <Bar dataKey="hours" name="Study Hours" fill="#2344B3" maxBarSize={80} radius={[8, 8, 0, 0]} />
                            </BarChart>
                            </ResponsiveContainer>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}