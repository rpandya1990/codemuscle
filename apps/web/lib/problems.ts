export type Difficulty = "EASY" | "MEDIUM" | "HARD" | "UNKNOWN";

export interface NamedReference {
  id: string;
  name: string;
}

export interface Problem {
  id: string;
  title: string;
  url: string | null;
  platform: string | null;
  difficulty: Difficulty;
  notes: string | null;
  solution: string | null;
  interview_focus: boolean;
  priority: number;
  total_attempts: number;
  successful_revision_streak: number;
  next_revision_date: string | null;
  calculated_next_revision_date: string | null;
  next_revision_overridden: boolean;
  current_mastery_state: string;
  archived_at: string | null;
  topics: NamedReference[];
}

export interface ProblemList {
  items: Problem[];
  total: number;
  page: number;
  page_size: number;
}

export interface DuplicateCandidate {
  problem: Problem;
  confidence: number;
  reason: string;
}

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export async function fetchProblems(
  search: string,
  archived: boolean,
  difficulty?: Difficulty,
  topicId?: string,
  interviewFocus?: boolean,
  page = 1,
): Promise<ProblemList> {
  const parameters = new URLSearchParams({
    archived: String(archived),
    page_size: "5000",
  });
  parameters.set("page", String(page));
  if (interviewFocus !== undefined)
    parameters.set("interview_focus", String(interviewFocus));
  if (search) parameters.set("search", search);
  if (difficulty) parameters.set("difficulty", difficulty);
  if (topicId) parameters.set("topic_id", topicId);
  const response = await fetch(`${API_URL}/problems?${parameters}`);
  if (!response.ok) throw new Error("Could not load the problem library.");
  return response.json() as Promise<ProblemList>;
}

export async function fetchTopics(): Promise<NamedReference[]> {
  const response = await fetch(`${API_URL}/problems/topics`);
  if (!response.ok) throw new Error("Could not load topics.");
  return response.json() as Promise<NamedReference[]>;
}

export async function updateProblem(
  problemId: string,
  input: {
    interview_focus?: boolean;
    priority?: number;
    title?: string;
    url?: string | null;
    difficulty?: Difficulty;
    notes?: string | null;
    solution?: string | null;
    topics?: string[];
  },
): Promise<Problem> {
  const response = await fetch(`${API_URL}/problems/${problemId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!response.ok) throw new Error("Could not edit the problem.");
  return response.json() as Promise<Problem>;
}

export async function createProblem(input: {
  title: string;
  url?: string;
  difficulty: Difficulty;
  notes?: string;
  solution?: string;
  topics: string[];
}): Promise<Problem> {
  const response = await fetch(`${API_URL}/problems`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!response.ok) throw new Error("Could not add the problem.");
  return response.json() as Promise<Problem>;
}

export async function findDuplicates(
  title: string,
): Promise<DuplicateCandidate[]> {
  const response = await fetch(
    `${API_URL}/problems/duplicates?title=${encodeURIComponent(title)}`,
  );
  if (!response.ok) return [];
  return response.json() as Promise<DuplicateCandidate[]>;
}

export async function setProblemArchived(
  problemId: string,
  archived: boolean,
): Promise<void> {
  const action = archived ? "archive" : "restore";
  const response = await fetch(`${API_URL}/problems/${problemId}/${action}`, {
    method: "POST",
  });
  if (!response.ok) throw new Error(`Could not ${action} the problem.`);
}

export async function setScheduleOverride(
  problemId: string,
  nextRevisionDate: string,
): Promise<Problem> {
  const response = await fetch(
    `${API_URL}/problems/${problemId}/schedule-override`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ next_revision_date: nextRevisionDate }),
    },
  );
  if (!response.ok) throw new Error("Could not override the revision date.");
  return response.json() as Promise<Problem>;
}

export async function clearScheduleOverride(
  problemId: string,
): Promise<Problem> {
  const response = await fetch(
    `${API_URL}/problems/${problemId}/schedule-override`,
    {
      method: "DELETE",
    },
  );
  if (!response.ok)
    throw new Error("Could not clear the revision-date override.");
  return response.json() as Promise<Problem>;
}

export async function fetchAllProblems(
  search: string,
  archived: boolean,
  difficulty?: Difficulty,
  topicId?: string,
  interviewFocus?: boolean,
): Promise<ProblemList> {
  let page = 1;
  let total: number | undefined;
  const items = new Map<string, Problem>();
  while (true) {
    const result = await fetchProblems(
      search,
      archived,
      difficulty,
      topicId,
      interviewFocus,
      page,
    );
    if (total !== undefined && total !== result.total)
      throw new Error("Library changed during loading. Please retry.");
    total = result.total;
    const before = items.size;
    result.items.forEach((problem) => items.set(problem.id, problem));
    if (items.size === total)
      return { ...result, items: [...items.values()], page: 1 };
    if (
      items.size > total ||
      items.size === before ||
      result.items.length < result.page_size
    )
      throw new Error("Library load incomplete. Please retry.");
    page += 1;
  }
}

export async function bulkSetInterviewFocus(
  problemIds: string[],
  interviewFocus: boolean,
): Promise<void> {
  const response = await fetch(`${API_URL}/problems/interview-focus/bulk`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      problem_ids: problemIds,
      interview_focus: interviewFocus,
    }),
  });
  if (!response.ok) throw new Error("Could not update Interview focus.");
}
