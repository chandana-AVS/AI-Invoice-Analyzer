import { supabase } from "./supabase";
import type {
  DashboardStats,
  Invoice,
  SearchResponse,
  UploadResponse,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE_URL;

/** Attach the current Supabase JWT so the backend can verify the user. */
async function authHeaders(): Promise<Record<string, string>> {
  const {
    data: { session },
  } = await supabase.auth.getSession();
  const token = session?.access_token;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail);
  }
  // 204 No Content
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  async uploadInvoice(file: File): Promise<UploadResponse> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE}/invoices`, {
      method: "POST",
      headers: await authHeaders(), // don't set Content-Type; browser sets multipart boundary
      body: form,
    });
    return handle<UploadResponse>(res);
  },

  async listInvoices(): Promise<Invoice[]> {
    const res = await fetch(`${BASE}/invoices`, { headers: await authHeaders() });
    return handle<Invoice[]>(res);
  },

  async deleteInvoice(id: string): Promise<void> {
    const res = await fetch(`${BASE}/invoices/${id}`, {
      method: "DELETE",
      headers: await authHeaders(),
    });
    return handle<void>(res);
  },

  async search(question: string): Promise<SearchResponse> {
    const res = await fetch(`${BASE}/search`, {
      method: "POST",
      headers: { ...(await authHeaders()), "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    return handle<SearchResponse>(res);
  },

  async dashboardStats(): Promise<DashboardStats> {
    const res = await fetch(`${BASE}/dashboard/stats`, {
      headers: await authHeaders(),
    });
    return handle<DashboardStats>(res);
  },
};
