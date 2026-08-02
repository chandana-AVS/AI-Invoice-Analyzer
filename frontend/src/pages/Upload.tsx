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
  useTheme,
} from "@mui/material";
import CloudUploadIcon from "@mui/icons-material/CloudUpload";
import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import { api } from "../lib/api";
import type { UploadResponse } from "../lib/types";

const ACCEPT = ".pdf,.jpg,.jpeg,.png,.docx";

export default function Upload() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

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
      <Box sx={{ animation: "slideInDown 0.6s ease-out" }}>
        <Typography
          variant="h4"
          fontWeight={800}
          sx={{
            letterSpacing: "-0.02em",
            background: isDark
              ? "linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)"
              : "linear-gradient(135deg, #2563eb 0%, #7c3aed 100%)",
            backgroundClip: "text",
            WebkitBackgroundClip: "text",
            color: "transparent",
          }}
        >
          📤 Upload Invoice
        </Typography>
      </Box>

      <Card
        sx={{
          animation: "fadeInUp 0.6s ease-out 0.1s backwards",
          borderRadius: 2,
        }}
      >
        <CardContent>
          <Stack spacing={2}>
            <Button
              component="label"
              variant="contained"
              startIcon={<CloudUploadIcon />}
              sx={{
                alignSelf: "flex-start",
                borderRadius: 2,
                py: 1.5,
                px: 3,
                textTransform: "none",
                fontSize: "1rem",
                fontWeight: 600,
                background: isDark
                  ? "linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)"
                  : "linear-gradient(135deg, #2563eb 0%, #7c3aed 100%)",
                transition: "all 0.3s ease",
                "&:hover": {
                  transform: "translateY(-2px)",
                  boxShadow: isDark
                    ? "0 20px 40px rgba(59, 130, 246, 0.4)"
                    : "0 20px 40px rgba(37, 99, 235, 0.3)",
                },
              }}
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
            {file && (
              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 1,
                  p: 2,
                  borderRadius: 2,
                  background: isDark
                    ? "rgba(16, 185, 129, 0.1)"
                    : "rgba(16, 185, 129, 0.08)",
                  border: `1px solid ${isDark ? "rgba(16, 185, 129, 0.3)" : "rgba(16, 185, 129, 0.2)"}`,
                  animation: "slideInLeft 0.3s ease-out",
                }}
              >
                <CheckCircleIcon sx={{ color: "#10b981" }} />
                <Typography variant="body2" fontWeight={500}>
                  Selected: {file.name}
                </Typography>
              </Box>
            )}
            <Button
              variant="contained"
              onClick={handleUpload}
              disabled={!file || busy}
              sx={{
                alignSelf: "flex-start",
                borderRadius: 2,
                py: 1.2,
                px: 3,
                textTransform: "none",
                fontSize: "1rem",
                fontWeight: 600,
                background: isDark
                  ? "linear-gradient(135deg, #10b981 0%, #059669 100%)"
                  : "linear-gradient(135deg, #10b981 0%, #059669 100%)",
                transition: "all 0.3s ease",
                "&:hover:not(:disabled)": {
                  transform: "translateY(-2px)",
                  boxShadow: isDark
                    ? "0 20px 40px rgba(16, 185, 129, 0.4)"
                    : "0 20px 40px rgba(16, 185, 129, 0.3)",
                },
                "&:disabled": {
                  opacity: 0.6,
                },
              }}
            >
              {busy ? (
                <>
                  <CircularProgress size={20} sx={{ mr: 1 }} />
                  Processing...
                </>
              ) : (
                "Process Invoice"
              )}
            </Button>
            {error && (
              <Alert
                severity="error"
                sx={{
                  animation: "slideInDown 0.3s ease-out",
                  borderRadius: 2,
                }}
              >
                {error}
              </Alert>
            )}
          </Stack>
        </CardContent>
      </Card>

      {result && (
        <Card
          sx={{
            animation: "scaleIn 0.4s cubic-bezier(0.16, 1, 0.3, 1)",
            borderRadius: 2,
          }}
        >
          <CardContent>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
              <CheckCircleIcon sx={{ color: "#10b981" }} />
              <Typography
                variant="h6"
                sx={{
                  fontWeight: 700,
                  letterSpacing: "-0.01em",
                }}
              >
                Extracted Data ✨
              </Typography>
            </Box>

            {result.duplicate.is_duplicate && (
              <Alert
                severity="warning"
                icon={<WarningAmberIcon />}
                sx={{
                  mb: 2,
                  borderRadius: 2,
                  animation: "slideInDown 0.3s ease-out",
                }}
              >
                ⚠ Possible Duplicate — Confidence:{" "}
                <strong>{result.duplicate.confidence.toFixed(0)}%</strong>
                <br />
                {result.duplicate.reasons.join("; ")}
              </Alert>
            )}

            <Stack spacing={2}>
              <Field label="📋 Invoice Number" value={ex?.invoice_number} />
              <Field label="🏢 Vendor" value={ex?.vendor_name} />
              <Field label="🔢 GSTIN" value={ex?.gstin} />
              <Field label="📅 Date" value={ex?.invoice_date} />
              <Divider />
              <Field label="💵 Subtotal" value={fmt(ex?.subtotal)} />
              <Field label="🧮 GST Amount" value={fmt(ex?.gst_amount)} />
              <Field
                label="✅ Total Amount"
                value={fmt(ex?.total_amount)}
                highlight
              />
            </Stack>

            <Divider sx={{ my: 2 }} />
            <Typography variant="caption" color="text.secondary">
              📄 Extracted text preview
            </Typography>
            <Box
              sx={{
                mt: 1,
                p: 2,
                bgcolor: isDark
                  ? "rgba(15, 23, 42, 0.6)"
                  : "rgba(245, 246, 250, 0.8)",
                borderRadius: 2,
                fontFamily: "monospace",
                fontSize: 12,
                whiteSpace: "pre-wrap",
                maxHeight: 160,
                overflow: "auto",
                border: isDark
                  ? "1px solid rgba(148, 163, 184, 0.2)"
                  : "1px solid rgba(15, 23, 42, 0.08)",
                wordBreak: "break-word",
              }}
            >
              {result.raw_text_preview || "(no text)"}
            </Box>
          </CardContent>
        </Card>
      )}

      <Box
        component="style"
        dangerouslySetInnerHTML={{
          __html: `
        @keyframes slideInDown {
          from {
            opacity: 0;
            transform: translateY(-20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        @keyframes slideInLeft {
          from {
            opacity: 0;
            transform: translateX(-20px);
          }
          to {
            opacity: 1;
            transform: translateX(0);
          }
        }

        @keyframes fadeInUp {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        @keyframes scaleIn {
          from {
            opacity: 0;
            transform: scale(0.95);
          }
          to {
            opacity: 1;
            transform: scale(1);
          }
        }
      `,
        }}
      />
    </Stack>
  );
}

function Field({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string | null | undefined;
  highlight?: boolean;
}) {
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  return (
    <Box
      sx={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        p: 1.5,
        borderRadius: 1.5,
        ...(highlight && {
          background: isDark
            ? "rgba(59, 130, 246, 0.1)"
            : "rgba(37, 99, 235, 0.08)",
          border: isDark
            ? "1px solid rgba(59, 130, 246, 0.3)"
            : "1px solid rgba(37, 99, 235, 0.15)",
        }),
      }}
    >
      <Typography color="text.secondary" fontWeight={500}>
        {label}
      </Typography>
      {value ? (
        <Typography fontWeight={700} sx={{ fontSize: "1.05rem" }}>
          {value}
        </Typography>
      ) : (
        <Chip label="—" size="small" variant="outlined" />
      )}
    </Box>
  );
}

function fmt(n: number | null | undefined): string | null {
  if (n === null || n === undefined) return null;
  return `₹${n.toLocaleString("en-IN", { minimumFractionDigits: 2 })}`;
}
