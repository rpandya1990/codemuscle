import { afterEach, expect, it, vi } from "vitest";
import { addQueueItem } from "../lib/queues";
afterEach(() => vi.unstubAllGlobals());
it("shows the domain explanation for an ineligible addition", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      json: async () => ({
        error: { message: "This problem is not due for revision." },
      }),
    }),
  );
  await expect(addQueueItem("q", "p")).rejects.toThrow(
    "This problem is not due for revision.",
  );
});
it("falls back safely for a malformed error body", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      json: async () => {
        throw new Error("invalid JSON");
      },
    }),
  );
  await expect(addQueueItem("q", "p")).rejects.toThrow(
    "Queue request failed (HTTP 409).",
  );
});

it.each([
  {},
  { error: { message: "" } },
  { error: { message: "   " } },
  { error: { message: 409 } },
])("keeps HTTP fallback for non-actionable body %j", async (body) => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue({ ok: false, status: 409, json: async () => body }),
  );
  await expect(addQueueItem("q", "p")).rejects.toThrow(
    "Queue request failed (HTTP 409).",
  );
});
