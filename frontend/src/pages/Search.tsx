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
  useTheme,
} from "@mui/material";
import SendIcon from "@mui/icons-material/Send";
import LightbulbIcon from "@mui/icons-material/Lightbulb";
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
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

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
          🤖 AI Search
        </Typography>
      </Box>

      <Card
        sx={{
          animation: "fadeInUp 0.6s ease-out 0.1s backwards",
          borderRadius: 2,
          border: isDark
            ? "1px solid rgba(148, 163, 184, 0.2)"
            : "1px solid rgba(15, 23, 42, 0.08)",
        }}
        elevation={0}
      >
        <CardContent>
          <Stack direction="row" spacing={1.5} sx={{ mb: 2 }}>
            <TextField
              fullWidth
              placeholder="Ask anything about your invoices…"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && ask(question)}
              variant="outlined"
              sx={{
                "& .MuiOutlinedInput-root": {
                  borderRadius: 2,
                  transition: "all 0.3s ease",
                  "&:hover": {
                    transform: "translateY(-2px)",
                  },
                  "&.Mui-focused": {
                    boxShadow: isDark
                      ? "0 0 0 3px rgba(59, 130, 246, 0.1)"
                      : "0 0 0 3px rgba(37, 99, 235, 0.1)",
                  },
                },
              }}
            />
            <Button
              variant="contained"
              endIcon={busy ? <CircularProgress size={18} /> : <SendIcon />}
              onClick={() => ask(question)}
              disabled={busy || !question.trim()}
              sx={{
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
                "&:hover:not(:disabled)": {
                  transform: "translateY(-2px)",
                  boxShadow: isDark
                    ? "0 20px 40px rgba(59, 130, 246, 0.4)"
                    : "0 20px 40px rgba(37, 99, 235, 0.3)",
                },
                "&:disabled": {
                  opacity: 0.6,
                },
              }}
            >
              Ask
            </Button>
          </Stack>

          <Box sx={{ mt: 3 }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
              <LightbulbIcon sx={{ fontSize: "1.2rem", opacity: 0.7 }} />
              <Typography
                variant="subtitle2"
                sx={{
                  fontWeight: 600,
                  letterSpacing: "-0.005em",
                }}
              >
                Try asking:
              </Typography>
            </Box>
            <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
              {SUGGESTIONS.map((s, idx) => (
                <Chip
                  key={s}
                  label={s}
                  onClick={() => ask(s)}
                  variant="outlined"
                  sx={{
                    animation: `slideInUp 0.4s ease-out ${0.1 + idx * 0.05}s backwards`,
                    borderRadius: 2,
                    transition: "all 0.3s ease",
                    cursor: "pointer",
                    "&:hover": {
                      transform: "translateY(-4px)",
                      background: isDark
                        ? "rgba(59, 130, 246, 0.15)"
                        : "rgba(37, 99, 235, 0.1)",
                      borderColor: isDark ? "#3b82f6" : "#2563eb",
                    },
                  }}
                />
              ))}
            </Box>
          </Box>

          {error && (
            <Alert
              severity="error"
              sx={{
                mt: 2,
                animation: "slideInDown 0.3s ease-out",
                borderRadius: 2,
              }}
            >
              {error}
            </Alert>
          )}
        </CardContent>
      </Card>

      <Stack spacing={2}>
        {history.length > 0 && (
          <Typography
            variant="subtitle2"
            sx={{
              fontWeight: 600,
              letterSpacing: "-0.005em",
              color: "text.secondary",
              animation: "slideInDown 0.3s ease-out",
            }}
          >
            💬 Conversation History
          </Typography>
        )}
        {history.map((t, i) => (
          <Card
            key={i}
            sx={{
              animation: `slideInLeft 0.4s ease-out ${i * 0.05}s backwards`,
              borderRadius: 2,
              border: isDark
                ? "1px solid rgba(148, 163, 184, 0.2)"
                : "1px solid rgba(15, 23, 42, 0.08)",
              background: isDark
                ? "linear-gradient(135deg, rgba(30, 41, 59, 0.8), rgba(15, 23, 42, 0.8))"
                : "linear-gradient(135deg, rgba(255, 255, 255, 0.9), rgba(248, 250, 252, 0.9))",
              backdropFilter: "blur(20px)",
              transition: "all 0.3s ease",
              "&:hover": {
                transform: "translateY(-4px)",
                boxShadow: isDark
                  ? "0 20px 40px rgba(0, 0, 0, 0.3)"
                  : "0 20px 40px rgba(0, 0, 0, 0.08)",
              },
            }}
            elevation={0}
          >
            <CardContent>
              <Box
                sx={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 2,
                  mb: 2,
                }}
              >
                <Typography
                  sx={{
                    fontSize: "1.5rem",
                    mt: -0.5,
                  }}
                >
                  ❓
                </Typography>
                <Box sx={{ flex: 1 }}>
                  <Typography
                    variant="subtitle2"
                    sx={{
                      fontWeight: 700,
                      letterSpacing: "-0.01em",
                      color: "primary.main",
                      mb: 0.5,
                    }}
                  >
                    Q: {t.question}
                  </Typography>
                </Box>
              </Box>

              <Box sx={{ display: "flex", alignItems: "flex-start", gap: 2 }}>
                <Typography sx={{ fontSize: "1.5rem", mt: -0.5 }}>
                  💡
                </Typography>
                <Box sx={{ flex: 1 }}>
                  <Typography
                    sx={{
                      whiteSpace: "pre-wrap",
                      lineHeight: 1.6,
                      color: "text.secondary",
                      fontWeight: 500,
                    }}
                  >
                    {t.answer}
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        ))}
      </Stack>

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

        @keyframes slideInUp {
          from {
            opacity: 0;
            transform: translateY(20px);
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
      `,
        }}
      />
    </Stack>
  );
}
