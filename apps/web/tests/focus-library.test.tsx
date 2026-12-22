import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { ProblemList } from "../lib/problems";
import { ProblemLibrary } from "../features/problems/problem-library";
import {
  bulkSetInterviewFocus,
  fetchAllProblems,
  updateProblem,
} from "../lib/problems";
vi.mock("../lib/problems", () => ({
  fetchAllProblems: vi.fn().mockResolvedValue({
    items: [
      {
        id: "a",
        title: "Focus example",
        url: null,
        difficulty: "EASY",
        priority: 3,
        topics: [],
        interview_focus: false,
        archived_at: null,
        next_revision_date: null,
        total_attempts: 0,
      },
    ],
    total: 1,
  }),
  fetchTopics: vi.fn().mockResolvedValue([]),
  bulkSetInterviewFocus: vi.fn().mockResolvedValue({}),
  updateProblem: vi.fn().mockResolvedValue({}),
  createProblem: vi.fn(),
  clearScheduleOverride: vi.fn(),
  findDuplicates: vi.fn(),
  setProblemArchived: vi.fn(),
  setScheduleOverride: vi.fn(),
}));
afterEach(cleanup);
it("curates a page and saves independent priority and membership", async () => {
  render(<ProblemLibrary />);
  await screen.findByText("Focus example");
  fireEvent.click(
    screen.getByRole("checkbox", { name: "Select all on this page" }),
  );
  fireEvent.click(screen.getByRole("button", { name: "Add to focus" }));
  await waitFor(() =>
    expect(bulkSetInterviewFocus).toHaveBeenCalledWith(["a"], true),
  );
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Edit" })).toBeEnabled(),
  );
  fireEvent.click(screen.getByRole("button", { name: "Edit" }));
  const dialog = screen.getByRole("dialog", { name: "Edit problem" });
  fireEvent.click(
    within(dialog).getByRole("checkbox", { name: "Interview focus" }),
  );
  fireEvent.change(
    within(dialog).getByRole("combobox", { name: "Priority (5 highest)" }),
    { target: { value: "5" } },
  );
  fireEvent.click(within(dialog).getByRole("button", { name: "Save changes" }));
  await waitFor(() =>
    expect(updateProblem).toHaveBeenCalledWith(
      "a",
      expect.objectContaining({ interview_focus: true, priority: 5 }),
    ),
  );
});

it("blocks stale edits until a pending focus mutation refreshes", async () => {
  let finish!: () => void;
  vi.mocked(bulkSetInterviewFocus).mockImplementationOnce(
    () =>
      new Promise<void>((resolve) => {
        finish = resolve;
      }),
  );
  render(<ProblemLibrary />);
  await screen.findByText("Focus example");
  const initial: ProblemList = await vi
    .mocked(fetchAllProblems)
    .mock.results.at(-1)!.value;
  fireEvent.click(
    screen.getByRole("button", { name: "Add to Interview focus" }),
  );
  expect(screen.getByRole("button", { name: "Edit" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Archive" })).toBeDisabled();
  expect(
    screen.getByRole("checkbox", { name: "Select Focus example" }),
  ).toBeDisabled();
  vi.mocked(fetchAllProblems).mockResolvedValueOnce({
    ...initial,
    items: initial.items.map((p) => ({ ...p, interview_focus: true })),
  });
  finish();
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Edit" })).toBeEnabled(),
  );
  fireEvent.click(screen.getByRole("button", { name: "Edit" }));
  expect(
    within(screen.getByRole("dialog")).getByRole("checkbox", {
      name: "Interview focus",
    }),
  ).toBeChecked();
});

it("retains selected items on bulk failure and resets them when filters change", async () => {
  render(<ProblemLibrary />);
  await screen.findByText("Focus example");
  fireEvent.click(
    screen.getByRole("checkbox", { name: "Select all on this page" }),
  );
  vi.mocked(bulkSetInterviewFocus).mockRejectedValueOnce(
    new Error("Save failed"),
  );
  fireEvent.click(screen.getByRole("button", { name: "Add to focus" }));
  await screen.findByText("Save failed");
  expect(
    screen.getByRole("checkbox", { name: "Select Focus example" }),
  ).toBeChecked();
  fireEvent.click(
    screen.getByRole("checkbox", { name: "Interview focus only" }),
  );
  await screen.findByText("Focus example");
  expect(
    screen.getByRole("checkbox", { name: "Select Focus example" }),
  ).not.toBeChecked();
});

it("distinguishes a saved mutation from failed refresh and hides stale count", async () => {
  render(<ProblemLibrary />);
  await screen.findByText("Focus example");
  vi.mocked(fetchAllProblems).mockRejectedValueOnce(
    new Error("Network unavailable"),
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Add to Interview focus" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Saved, but the library could not refresh",
  );
  expect(screen.queryByText(/matching problems/)).not.toBeInTheDocument();
  expect(screen.queryByText("Loading problems…")).not.toBeInTheDocument();
  expect(
    screen.getByText("Library could not be loaded. Please retry."),
  ).toBeVisible();
});
