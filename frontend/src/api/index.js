// The swap point. Components import { api } from "../api" and never care
// whether it's mock or real. Flip VITE_USE_MOCKS to "false" when the backend
// is ready — zero component changes.
import { realApi, ApiError } from "./client";
import { mockApi } from "./mock/mockApi";

const useMocks = import.meta.env.VITE_USE_MOCKS !== "false";

export const api = useMocks ? mockApi : realApi;
export { ApiError };
