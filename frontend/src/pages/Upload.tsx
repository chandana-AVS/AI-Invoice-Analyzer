import { useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  Stack,
  Typography,
} from "@mui/material";
import CloudUploadIcon from "@mui/icons-material/CloudUpload";
import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import { api } from "../lib/api";
import type { UploadResponse } from "../lib/types";

const ACCEPT = ".pdf,.jpg,.jpeg,.png,.docx";

export default function Upload() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);

  async function handleUpload() {
    if (!file) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.uploadInvoice(file);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  const ex = result?.extracted;

  return (
    <Stack spacing={3}>
      <Typography variant="h4" fontWeight={700}>
        Upload Invoice
      </Typography>

      <Card>
        <CardContent>
          <Stack spacing={2}>
            <Button
              component="label"
              variant="outlined"
              startIcon={<CloudUploadIcon />}
              sx={{ alignSelf: "flex-start" }}
            >
              Choose file (PDF, JPG, PNG, DOCX)
              <input
                type="file"
                hidden
                accept={ACCEPT}
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null);
                  setResult(null);
                  setError(null);
                }}
              />
            </Button>
            {file && <Typography variant="body2">Selected: {file.name}</Typography>}
            <Button
              variant="contained"
              onClick={handleUpload}
              disabled={!file || busy}
              sx={{ alignSelf: "flex-start" }}
            >
              {busy ? <CircularProgress size={24} /> : "Process Invoice"}
            </Button>
            {error && <Alert severity="error">{error}</Alert>}
          </Stack>
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Extracted Data
            </Typography>

            {result.duplicate.is_duplicate && (
              <Alert
                severity="warning"
                icon={<WarningAmberIcon />}
                sx={{ mb: 2 }}
              >
                ⚠ Possible Duplicate — Confidence:{" "}
                {result.duplicate.confidence.toFixed(0)}%
                <br />
                {result.duplicate.reasons.join("; ")}
              </Alert>
            )}

            <Stack spacing={1}>
              <Field label="Invoice Number" value={ex?.invoice_number} />
              <Field label="Vendor" value={ex?.vendor_name} />
              <Field label="GSTIN" value={ex?.gstin} />
              <Field label="Date" value={ex?.invoice_date} />
              <Field label="Subtotal" value={fmt(ex?.subtotal)} />
              <Field label="GST Amount" value={fmt(ex?.gst_amount)} />
              <Field label="Total Amount" value={fmt(ex?.total_amount)} />
            </Stack>

            <Divider sx={{ my: 2 }} />
            <Typography variant="caption" color="text.secondary">
              Extracted text preview
            </Typography>
            <Box
              sx={{
                mt: 1,
                p: 1.5,
                bgcolor: "#f5f6fa",
                borderRadius: 1,
                fontFamily: "monospace",
                fontSize: 12,
                whiteSpace: "pre-wrap",
                maxHeight: 160,
                overflow: "auto",
              }}
            >
              {result.raw_text_preview || "(no text)"}
            </Box>
          </CardContent>
        </Card>
      )}
    </Stack>
  );
}

function Field({ label, value }: { label: string; value: string | null | undefined }) {
  return (
    <Box sx={{ display: "flex", justifyContent: "space-between" }}>
      <Typography color="text.secondary">{label}</Typography>
      {value ? (
        <Typography fontWeight={600}>{value}</Typography>
      ) : (
        <Chip label="—" size="small" />
      )}
    </Box>
  );
}

function fmt(n: number | null | undefined): string | null {
  if (n === null || n === undefined) return null;
  return `₹${n.toLocaleString("en-IN", { minimumFractionDigits: 2 })}`;
}
