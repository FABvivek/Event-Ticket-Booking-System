import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { apiRequest, setUnauthorizedHandler } from "./api";
import { getStoredToken, storeToken } from "./auth";

function makeJwt(payload) {
  const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const body = btoa(JSON.stringify(payload));
  return `${header}.${body}.fakesig`;
}

describe("apiRequest client", () => {
  beforeEach(() => {
    localStorage.clear();
    setUnauthorizedHandler(null);
    globalThis.fetch = vi.fn();
  });

  afterEach(() => {
    setUnauthorizedHandler(null);
    vi.restoreAllMocks();
  });

  it("attaches stored JWT automatically to authenticated requests", async () => {
    const token = makeJwt({ sub: "1", role: "user", exp: 9999999999 });
    storeToken(token);

    globalThis.fetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve([]),
    });

    await apiRequest("/api/events");

    expect(globalThis.fetch).toHaveBeenCalledWith(
      "/api/events",
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: `Bearer ${token}`,
        }),
      })
    );
  });

  it("clears token and triggers unauthorized handler on 401", async () => {
    const token = makeJwt({ sub: "1", role: "user", exp: 9999999999 });
    storeToken(token);
    const onUnauthorized = vi.fn();
    setUnauthorizedHandler(onUnauthorized);

    globalThis.fetch.mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: () => Promise.resolve({ detail: "Token expired" }),
    });

    await expect(apiRequest("/api/events")).rejects.toMatchObject({
      status: 401,
      message: "Token expired",
    });

    expect(getStoredToken()).toBeNull();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  });
});
