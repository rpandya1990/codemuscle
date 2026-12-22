import type { Difficulty, Problem } from "./problems";

export type QueueSource = "ENTIRE_LIBRARY" | "INTERVIEW_FOCUS";
export type QueueEmptyReason =
  "EMPTY_FOCUS" | "NO_DUE_FOCUS" | "FILTERED_OUT" | "INSUFFICIENT_TIME";

export interface QueueItem {
  id: string;
  position: number;
  estimated_duration_minutes: number;
  recommendation_score: number;
  recommendation_reasons: string[];
  status: "PENDING" | "POSTPONED" | "COMPLETED";
  problem: Problem;
}

export interface DailyQueue {
  source: QueueSource;
  generation_empty_reason: QueueEmptyReason | null;
  id: string;
  available_minutes: number;
  topic_focus_ids: string[];
  difficulty_focus: Difficulty[];
  requested_problem_count: number | null;
  status: string;
  created_at: string;
  total_estimated_minutes: number;
  items: QueueItem[];
}

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

async function json(response: Response): Promise<DailyQueue> {
  if (!response.ok) {
    let message = `Queue request failed (HTTP ${response.status}).`;
    try {
      const body: unknown = await response.json();
      if (
        body &&
        typeof body === "object" &&
        "error" in body &&
        body.error &&
        typeof body.error === "object" &&
        "message" in body.error &&
        typeof body.error.message === "string" &&
        body.error.message.trim().length > 0
      )
        message = body.error.message;
    } catch {
      /* Keep the HTTP fallback when the body cannot be read. */
    }
    throw new Error(message);
  }
  return response.json() as Promise<DailyQueue>;
}

export async function generateQueue(input: {
  source: QueueSource;
  available_minutes: number;
  topic_focus_ids: string[];
  difficulty_focus: Difficulty[];
  requested_problem_count: number | null;
}): Promise<DailyQueue> {
  return json(
    await fetch(`${API_URL}/queues`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    }),
  );
}

export async function updateQueueItem(
  queueId: string,
  itemId: string,
  status: "POSTPONED" | "COMPLETED",
): Promise<DailyQueue> {
  return json(
    await fetch(`${API_URL}/queues/${queueId}/items/${itemId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),
  );
}

export async function removeQueueItem(
  queueId: string,
  itemId: string,
): Promise<DailyQueue> {
  return json(
    await fetch(`${API_URL}/queues/${queueId}/items/${itemId}`, {
      method: "DELETE",
    }),
  );
}

export async function replaceQueueItem(
  queueId: string,
  itemId: string,
): Promise<DailyQueue> {
  return json(
    await fetch(`${API_URL}/queues/${queueId}/items/${itemId}/replace`, {
      method: "POST",
    }),
  );
}

export async function addQueueItem(
  queueId: string,
  problemId: string,
): Promise<DailyQueue> {
  return json(
    await fetch(`${API_URL}/queues/${queueId}/items`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ problem_id: problemId }),
    }),
  );
}
