// Single entry point for data access.
// Set VITE_API_BASE_URL to use the real backend; without it the labelled mock service is used.
import { httpService } from "./httpService";
import { mockService } from "./mock/mockService";
import type { FrostlineService } from "./types";

export const USING_MOCK_API = !import.meta.env["VITE_API_BASE_URL"];

export const frostlineService: FrostlineService = USING_MOCK_API ? mockService : httpService;

export * from "./types";
