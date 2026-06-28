// In-memory mock implementing the same interface as realApi (get/post/put/del).
// Lets the whole frontend be built and demoed with no backend. Swapped out for
// the real client via api/index.js once the backend exists.
import { ApiError } from "../client";
import { restaurants, reviews, users } from "./fixtures";

// Mock session: starts logged OUT so the login flow is exercisable.
let session = null; // holds a user object once "logged in"

const delay = (ms = 150) => new Promise((r) => setTimeout(r, ms));

export const mockApi = {
  async get(path) {
    await delay();

    if (path === "/profile") {
      if (!session) throw new ApiError(401);
      return session;
    }
    if (path === "/restaurants") return restaurants;
    if (path === "/admin/users") return users;
    if (path === "/admin/reviews") return reviews;

    const detail = path.match(/^\/restaurants\/(\d+)$/);
    if (detail) {
      const r = restaurants.find((x) => x.restaurant_id === Number(detail[1]));
      if (!r) throw new ApiError(404);
      return r;
    }

    if (path.startsWith("/reviews")) {
      const params = new URLSearchParams(path.split("?")[1] || "");
      const rid = params.get("restaurant_id");
      const uid = params.get("user_id");
      let result = reviews;
      if (rid) result = result.filter((rv) => rv.restaurant_id === Number(rid));
      if (uid) result = result.filter((rv) => rv.user_id === Number(uid));
      return result;
    }

    throw new ApiError(404);
  },

  async post(path, body) {
    await delay();

    if (path === "/auth/login") {
      const user = users.find((u) => u.email === body?.email);
      if (!user) throw new ApiError(401); // wrong creds in mock
      session = user;
      return user;
    }
    if (path === "/auth/register") {
      const user = { user_id: users.length + 1, role: "reviewer", bio: "", ...body };
      session = user;
      return user;
    }
    if (path === "/auth/logout") {
      session = null;
      return null;
    }
    if (path === "/reviews") {
      return { review_id: reviews.length + 1, status: "published", ...body };
    }

    throw new ApiError(404);
  },

  async put(path, body) {
    await delay();
    if (path === "/profile") {
      session = { ...session, ...body };
      return session;
    }
    if (/^\/reviews\/\d+$/.test(path)) return { ok: true, ...body };
    if (/^\/admin\/users\/\d+$/.test(path)) return { ok: true, ...body };
    throw new ApiError(404);
  },

  async del(path) {
    await delay();
    if (path === "/profile") {
      session = null;
      return null;
    }
    if (/^\/reviews\/\d+$/.test(path)) return null;
    throw new ApiError(404);
  },
};
