import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { DailyQueue } from "../features/queues/daily-queue";
import { generateQueue } from "../lib/queues";
vi.mock("../lib/problems", () => ({
  fetchTopics: vi.fn().mockResolvedValue([]),
  fetchProblems: vi.fn().mockResolvedValue({ items: [] }),
}));
vi.mock("../lib/queues", () => ({
  generateQueue: vi.fn(),
  addQueueItem: vi.fn(),
  removeQueueItem: vi.fn(),
  replaceQueueItem: vi.fn(),
  updateQueueItem: vi.fn(),
}));
afterEach(cleanup);
it.each([
  ["EMPTY_FOCUS", "Add problems to Interview focus"],
  ["NO_DUE_FOCUS", "You're caught up"],
  ["FILTERED_OUT", "Adjust topic or difficulty"],
  ["INSUFFICIENT_TIME", "Increase available minutes"],
  [null, "This session has no problems"],
])(
  "renders saved focus source and empty reason %s",
  async (reason, message) => {
    vi.mocked(generateQueue).mockResolvedValueOnce({
      id: "q",
      source: "INTERVIEW_FOCUS",
      generation_empty_reason: reason,
      items: [],
      available_minutes: 60,
      total_estimated_minutes: 0,
    } as never);
    render(<DailyQueue />);
    const source = screen.getByRole("combobox", { name: "Session source" });
    expect(source).toHaveValue("ENTIRE_LIBRARY");
    fireEvent.change(source, { target: { value: "INTERVIEW_FOCUS" } });
    fireEvent.click(
      screen.getByRole("button", { name: "Generate daily queue" }),
    );
    await waitFor(() =>
      expect(generateQueue).toHaveBeenLastCalledWith(
        expect.objectContaining({ source: "INTERVIEW_FOCUS" }),
      ),
    );
    expect(
      await screen.findByText(new RegExp(message as string)),
    ).toBeVisible();
    fireEvent.change(source, { target: { value: "ENTIRE_LIBRARY" } });
    expect(screen.getByText("Session source: Interview focus")).toBeVisible();
  },
);
