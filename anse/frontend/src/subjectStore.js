// Saves the user's subjects in this browser (localStorage), so the dashboard and
// /subject/:subjectId links can share them and they survive a refresh.
// TEMPORARY: replace these functions with API calls once the study app has endpoints.
//
// Shape: { id, name, icon, color, modules: [{ id, name, date, materials: [], flashcards: [], qas: [] }] }

const STORAGE_KEY = "anse.subjects";

export function loadSubjects() {
  try {
    const parsed = JSON.parse(localStorage.getItem(STORAGE_KEY));
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeSubjects(subjects) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(subjects));
  } catch {
    // Storage blocked or full: the page keeps working, it just won't survive a refresh
  }
}

export function findSubject(id) {
  return loadSubjects().find((subject) => String(subject.id) === String(id));
}

// Adds the subject, or replaces the saved one with the same id
export function saveSubject(subject) {
  const subjects = loadSubjects();
  const index = subjects.findIndex((item) => String(item.id) === String(subject.id));

  if (index === -1) {
    subjects.push(subject);
  } else {
    subjects[index] = subject;
  }

  writeSubjects(subjects);
}

export function removeSubject(id) {
  writeSubjects(loadSubjects().filter((subject) => String(subject.id) !== String(id)));
}

export function newId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

// Today's date in the user's own timezone, as YYYY-MM-DD
export function today() {
  return new Date().toLocaleDateString("en-CA");
}
