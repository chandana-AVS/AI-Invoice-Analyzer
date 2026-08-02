import { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Chip,
  CircularProgress,
  IconButton,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
  useTheme,
} from "@mui/material";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline";
import VerifiedUserIcon from "@mui/icons-material/VerifiedUser";
import WarningIcon from "@mui/icons-material/Warning";
import { api } from "../lib/api";
import type { Invoice } from "../lib/types";

export default function Invoices() {
  const [rows, setRows] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  async function load() {
    setLoading(true);
    try {
      setRows(await api.listInvoices());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function remove(id: string) {
    await api.deleteInvoice(id);
    setRows((r) => r.filter((x) => x.id !== id));
  }

  if (loading)
    return (
      <Box sx={{ display: "grid", placeItems: "center", py: 8 }}>
        <CircularProgress
          sx={{
            color: "#3b82f6",
            animation: "spin 2s linear infinite",
          }}
        />
      </Box>
    );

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
          📋 Invoices
        </Typography>
      </Box>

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

      <TableContainer
        component={Paper}
        sx={{
          animation: "fadeInUp 0.6s ease-out 0.1s backwards",
          borderRadius: 2,
          border: isDark
            ? "1px solid rgba(148, 163, 184, 0.2)"
            : "1px solid rgba(15, 23, 42, 0.08)",
          backdropFilter: "blur(20px)",
        }}
        elevation={0}
      >
        <Table sx={{ "& tbody tr": { transition: "all 0.2s ease" } }}>
          <TableHead>
            <TableRow
              sx={{
                background: isDark
                  ? "rgba(30, 41, 59, 0.5)"
                  : "rgba(248, 250, 252, 0.8)",
                borderBottom: isDark
                  ? "1px solid rgba(148, 163, 184, 0.2)"
                  : "1px solid rgba(15, 23, 42, 0.08)",
              }}
            >
              <TableCell sx={{ fontWeight: 700, letterSpacing: "-0.01em" }}>
                📄 Invoice #
              </TableCell>
              <TableCell sx={{ fontWeight: 700, letterSpacing: "-0.01em" }}>
                🏢 Vendor
              </TableCell>
              <TableCell sx={{ fontWeight: 700, letterSpacing: "-0.01em" }}>
                📅 Date
              </TableCell>
              <TableCell
                align="right"
                sx={{ fontWeight: 700, letterSpacing: "-0.01em" }}
              >
                💰 Total
              </TableCell>
              <TableCell sx={{ fontWeight: 700, letterSpacing: "-0.01em" }}>
                ✓ Status
              </TableCell>
              <TableCell
                align="right"
                sx={{ fontWeight: 700, letterSpacing: "-0.01em" }}
              >
                ⚙️ Actions
              </TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} align="center">
                  <Typography
                    color="text.secondary"
                    sx={{
                      py: 4,
                      fontSize: "1.1rem",
                      fontWeight: 500,
                    }}
                  >
                    No invoices yet. Upload one to get started! 🚀
                  </Typography>
                </TableCell>
              </TableRow>
            )}
            {rows.map((r, idx) => (
              <TableRow
                key={r.id}
                hover
                sx={{
                  animation: `slideInLeft 0.4s ease-out ${idx * 0.05}s backwards`,
                  "&:hover": {
                    background: isDark
                      ? "rgba(59, 130, 246, 0.1)"
                      : "rgba(37, 99, 235, 0.05)",
                  },
                }}
              >
                <TableCell sx={{ fontWeight: 600 }}>
                  {r.invoice_number ?? "—"}
                </TableCell>
                <TableCell>{r.vendor_name ?? "—"}</TableCell>
                <TableCell>{r.invoice_date ?? "—"}</TableCell>
                <TableCell
                  align="right"
                  sx={{ fontWeight: 600, fontSize: "1.05rem" }}
                >
                  {r.total_amount != null
                    ? `₹${r.total_amount.toLocaleString("en-IN")}`
                    : "—"}
                </TableCell>
                <TableCell>
                  {r.is_duplicate ? (
                    <Chip
                      size="small"
                      icon={<WarningIcon />}
                      color="warning"
                      label={`Duplicate ${r.duplicate_confidence?.toFixed(0) ?? ""}%`}
                      sx={{
                        fontWeight: 600,
                        animation: "pulse 2s ease-in-out infinite",
                      }}
                    />
                  ) : (
                    <Chip
                      size="small"
                      icon={<VerifiedUserIcon />}
                      color="success"
                      label="OK"
                      sx={{
                        fontWeight: 600,
                      }}
                    />
                  )}
                </TableCell>
                <TableCell align="right">
                  <Tooltip title="Delete invoice">
                    <IconButton
                      onClick={() => remove(r.id)}
                      size="small"
                      sx={{
                        transition: "all 0.3s ease",
                        "&:hover": {
                          color: "#ef4444",
                          transform: "scale(1.1)",
                        },
                      }}
                    >
                      <DeleteOutlineIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Box
        component="style"
        dangerouslySetInnerHTML={{
          __html: `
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

        @keyframes pulse {
          0%, 100% {
            opacity: 1;
          }
          50% {
            opacity: 0.7;
          }
        }

        @keyframes spin {
          from {
            transform: rotate(0deg);
          }
          to {
            transform: rotate(360deg);
          }
        }
      `,
        }}
      />
    </Stack>
  );
}
