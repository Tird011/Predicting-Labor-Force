import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, get } from "./client";

afterEach(() => vi.unstubAllGlobals());

describe("get", () => {
  it("builds the versioned url with query parameters", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ok: 1 }) });
    vi.stubGlobal("fetch", fetchMock);
    await get("/predict", { sex: "Male", year: 2025 });
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/predict?sex=Male&year=2025");
  });

  it("turns a 422 body into a readable error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 422, statusText: "x", json: async () => ({ detail: "month must be between 1 and 12" }) }));
    await expect(get("/predict")).rejects.toMatchObject({ status: 422, message: "month must be between 1 and 12" });
  });

  it("explains how to start the server when it is unreachable", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    const error = (await get("/health").catch((e: unknown) => e)) as ApiError;
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toContain("uvicorn");
  });
});
