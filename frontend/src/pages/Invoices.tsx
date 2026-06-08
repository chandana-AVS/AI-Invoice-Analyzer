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
} from "@mui/material";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline";
import { api } from "../lib/api";
import type { Invoice } from "../lib/types";

export default function Invoices() {
  const [rows, setRows] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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
        <CircularProgress />
      </Box>
    );

  return (
    <Stack spacing={3}>
      <Typography variant="h4" fontWeight={700}>
        Invoices
      </Typography>
      {error && <Alert severity="error">{error}</Alert>}
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Invoice #</TableCell>
              <TableCell>Vendor</TableCell>
              <TableCell>Date</TableCell>
              <TableCell align="right">Total</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} align="center">
                  <Typography color="text.secondary" sx={{ py: 3 }}>
                    No invoices yet. Upload one to get started.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
            {rows.map((r) => (
              <TableRow key={r.id} hover>
                <TableCell>{r.invoice_number ?? "—"}</TableCell>
                <TableCell>{r.vendor_name ?? "—"}</TableCell>
                <TableCell>{r.invoice_date ?? "—"}</TableCell>
                <TableCell align="right">
                  {r.total_amount != null
                    ? `₹${r.total_amount.toLocaleString("en-IN")}`
                    : "—"}
                </TableCell>
                <TableCell>
                  {r.is_duplicate ? (
                    <Chip
                      size="small"
                      color="warning"
                      label={`Duplicate ${r.duplicate_confidence?.toFixed(0) ?? ""}%`}
                    />
                  ) : (
                    <Chip size="small" color="success" label="OK" />
                  )}
                </TableCell>
                <TableCell align="right">
                  <Tooltip title="Delete">
                    <IconButton onClick={() => remove(r.id)} size="small">
                      <DeleteOutlineIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Stack>
  );
}
