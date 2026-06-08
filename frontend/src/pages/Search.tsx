import { useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import SendIcon from "@mui/icons-material/Send";
import { api } from "../lib/api";

const SUGGESTIONS = [
  "Show invoices above ₹10,000",
  "How much did we spend on travel?",
  "List duplicate invoices",
  "Show invoices from May 2026",
];

interface Turn {
  question: string;
  answer: string;
}

export default function Search() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function ask(q: string) {
    if (!q.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.search(q);
      setHistory((h) => [{ question: q, answer: res.answer }, ...h]);
      setQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Stack spacing={3}>
      <Typography variant="h4" fontWeight={700}>
        AI Search
      </Typography>

      <Card>
        <CardContent>
          <Stack direction="row" spacing={1}>
            <TextField
              fullWidth
              placeholder="Ask anything about your invoices…"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && ask(question)}
            />
            <Button
              variant="contained"
              endIcon={busy ? <CircularProgress size={18} /> : <SendIcon />}
              onClick={() => ask(question)}
              disabled={busy}
            >
              Ask
            </Button>
          </Stack>
          <Box sx={{ mt: 2, display: "flex", gap: 1, flexWrap: "wrap" }}>
            {SUGGESTIONS.map((s) => (
              <Chip key={s} label={s} onClick={() => ask(s)} variant="outlined" />
            ))}
          </Box>
          {error && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {error}
            </Alert>
          )}
        </CardContent>
      </Card>

      <Stack spacing={2}>
        {history.map((t, i) => (
          <Card key={i}>
            <CardContent>
              <Typography variant="subtitle2" color="primary" gutterBottom>
                Q: {t.question}
              </Typography>
              <Typography sx={{ whiteSpace: "pre-wrap" }}>{t.answer}</Typography>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </Stack>
  );
}
