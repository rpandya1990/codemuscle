import { afterEach, expect, it, vi } from "vitest";
import { fetchAllProblems } from "../lib/problems";
afterEach(() => vi.unstubAllGlobals());
it("rejects incomplete matching lists", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ items: [], total: 2, page: 1, page_size: 5000 }),
    }),
  );
  await expect(fetchAllProblems("", false)).rejects.toThrow(/incomplete/i);
});
it("loads successive pages and preserves combined filters", async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        items: [{ id: "a" }],
        total: 2,
        page: 1,
        page_size: 1,
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        items: [{ id: "b" }],
        total: 2,
        page: 2,
        page_size: 1,
      }),
    });
  vi.stubGlobal("fetch", fetchMock);
  const result = await fetchAllProblems("map", false, "EASY", "arrays", true);
  expect(result.items.map((p) => p.id)).toEqual(["a", "b"]);
  const secondUrl = new URL(fetchMock.mock.calls[1][0]);
  expect(secondUrl.searchParams.get("page")).toBe("2");
  expect(secondUrl.searchParams.get("interview_focus")).toBe("true");
  expect(secondUrl.searchParams.get("topic_id")).toBe("arrays");
});
it("rejects changing totals rather than showing partial data", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          items: [{ id: "a" }],
          total: 2,
          page: 1,
          page_size: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          items: [{ id: "b" }],
          total: 3,
          page: 2,
          page_size: 1,
        }),
      }),
  );
  await expect(fetchAllProblems("", false)).rejects.toThrow(/changed/);
});
