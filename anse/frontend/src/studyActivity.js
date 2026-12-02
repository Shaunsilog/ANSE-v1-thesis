// Tells Django what the student studied. Failures are ignored on purpose: a lost
// minute of stats should never interrupt someone who is studying.
import { useEffect, useRef } from "react";
import { apiFetch, postBody } from "./api";

const IDLE_AFTER_MS = 2 * 60 * 1000;
const MAX_SESSION_MINUTES = 180; // Django's limit for one session
const ACTIVITY_EVENTS = ["pointerdown", "keydown", "scroll", "touchstart"];

export function reportSession(activityType, minutes, subject) {
  apiFetch("/api/progress/session/", {
    ...postBody({
      activity_type: activityType,
      minutes,
      subject: { id: String(subject.id), name: subject.name },
    }),
    keepalive: true, // Lets the request finish while the page is closing
  }).catch(() => {});
}

// Django keeps its own row for each subject, so badges and charts can use it
export function reportSubject(subject) {
  apiFetch(`/api/study/subjects/${encodeURIComponent(subject.id)}/`, {
    method: "PUT",
    body: JSON.stringify({ name: subject.name, icon: subject.icon, color: subject.color }),
  }).catch(() => {});
}

// Counts time spent on an activity. Pass null when nothing should be counted.
// Time only counts while the page is visible and the student was recently active,
// so a tab left open overnight doesn't become hours of study.
export function useStudyTime(activityType, subject) {
  const latestSubject = useRef(subject);
  useEffect(() => {
    latestSubject.current = subject;
  });

  useEffect(() => {
    if (!activityType) return undefined;

    let seconds = 0;
    let lastActive = Date.now();

    const noteActivity = () => {
      lastActive = Date.now();
    };
    const send = () => {
      const minutes = Math.round(seconds / 60);
      if (minutes < 1) return;
      seconds = 0;
      reportSession(activityType, Math.min(minutes, MAX_SESSION_MINUTES), latestSubject.current);
    };
    const sendIfHidden = () => {
      if (document.visibilityState === "hidden") send();
    };

    const ticker = setInterval(() => {
      const isActive = Date.now() - lastActive < IDLE_AFTER_MS;
      if (document.visibilityState === "visible" && isActive) seconds += 1;
    }, 1000);

    ACTIVITY_EVENTS.forEach((name) => window.addEventListener(name, noteActivity, { passive: true, capture: true }));
    document.addEventListener("visibilitychange", sendIfHidden);
    window.addEventListener("pagehide", send);

    return () => {
      clearInterval(ticker);
      ACTIVITY_EVENTS.forEach((name) => window.removeEventListener(name, noteActivity, { capture: true }));
      document.removeEventListener("visibilitychange", sendIfHidden);
      window.removeEventListener("pagehide", send);
      send();
    };
  }, [activityType]);
}

// 0 → "0m", 45 → "45m", 125 → "2h 5m"
export function formatMinutes(total) {
  const hours = Math.floor(total / 60);
  const minutes = total % 60;
  if (!hours) return `${minutes}m`;
  return minutes ? `${hours}h ${minutes}m` : `${hours}h`;
}
