// Mirrors the backend pydantic schemas.

export interface Invoice {
  id: string;
  invoice_number: string | null;
  vendor_name: string | null;
  gstin: string | null;
  invoice_date: string | null;
  subtotal: number | null;
  gst_amount: number | null;
  total_amount: number | null;
  file_path: string | null;
  is_duplicate: boolean;
  duplicate_of: string | null;
  duplicate_confidence: number | null;
  created_at: string;
}

export interface DuplicateVerdict {
  is_duplicate: boolean;
  confidence: number;
  duplicate_of: string | null;
  reasons: string[];
}

export interface ExtractedInvoice {
  invoice_number: string | null;
  vendor_name: string | null;
  gstin: string | null;
  invoice_date: string | null;
  subtotal: number | null;
  gst_amount: number | null;
  total_amount: number | null;
}

export interface UploadResponse {
  invoice: Invoice;
  extracted: ExtractedInvoice;
  duplicate: DuplicateVerdict;
  raw_text_preview: string;
}

export interface SearchResponse {
  answer: string;
  matched_invoice_ids: string[];
}

export interface DashboardStats {
  total_invoices: number;
  total_spend: number;
  duplicate_count: number;
  monthly_spend: { month: string; amount: number }[];
  vendor_spend: { vendor: string; amount: number }[];
}
