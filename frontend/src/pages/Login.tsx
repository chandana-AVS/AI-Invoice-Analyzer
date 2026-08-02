import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
  useTheme,
} from "@mui/material";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { signIn, signUp, session } = useAuth();
  const navigate = useNavigate();
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Redirect declaratively — calling navigate() during render updates the
  // router mid-render (the "Cannot update a component while rendering" warning).
  if (session) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setBusy(true);
    try {
      if (mode === "signin") {
        await signIn(email, password);
        navigate("/", { replace: true });
      } else {
        await signUp(email, password);
        setInfo("Account created. Check your email to confirm, then sign in.");
        setMode("signin");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Box
      sx={{
        display: "grid",
        placeItems: "center",
        height: "100vh",
        position: "relative",
        overflow: "hidden",
        background: isDark
          ? "linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%)"
          : "linear-gradient(135deg, #f5f6fa 0%, #e5e7eb 50%, #f5f6fa 100%)",
      }}
    >
      {/* Animated background numbers */}
      <Box
        sx={{
          position: "absolute",
          width: "100%",
          height: "100%",
          overflow: "hidden",
          pointerEvents: "none",
          zIndex: 0,
        }}
      >
        {[...Array(10)].map((_, i) => (
          <Box
            key={i}
            sx={{
              position: "absolute",
              left: `${Math.random() * 100}%`,
              top: `${Math.random() * 100}%`,
              fontSize: `${40 + Math.random() * 80}px`,
              fontWeight: 700,
              color: isDark
                ? "rgba(100, 150, 200, 0.08)"
                : "rgba(37, 99, 235, 0.06)",
              animation: `float ${8 + Math.random() * 12}s ease-in-out infinite`,
              animationDelay: `${Math.random() * 5}s`,
              opacity: 0.5,
            }}
          >
            {Math.floor(Math.random() * 100)}
          </Box>
        ))}
      </Box>

      {/* Grid background */}
      <Box
        sx={{
          position: "absolute",
          width: "100%",
          height: "100%",
          backgroundImage: isDark
            ? "linear-gradient(90deg, rgba(100, 116, 139, 0.1) 1px, transparent 1px), linear-gradient(0deg, rgba(100, 116, 139, 0.1) 1px, transparent 1px)"
            : "linear-gradient(90deg, rgba(71, 85, 105, 0.05) 1px, transparent 1px), linear-gradient(0deg, rgba(71, 85, 105, 0.05) 1px, transparent 1px)",
          backgroundSize: "50px 50px",
          pointerEvents: "none",
          zIndex: 0,
        }}
      />

      <Card
        sx={{
          width: { xs: "90%", sm: 420 },
          maxWidth: 420,
          position: "relative",
          zIndex: 1,
          backdropFilter: "blur(20px)",
          border: isDark
            ? "1px solid rgba(148, 163, 184, 0.2)"
            : "1px solid rgba(15, 23, 42, 0.08)",
          animation: "scaleIn 0.6s cubic-bezier(0.16, 1, 0.3, 1)",
          boxShadow: isDark
            ? "0 25px 50px -12px rgba(0, 0, 0, 0.25)"
            : "0 25px 50px -12px rgba(0, 0, 0, 0.1)",
        }}
        elevation={0}
      >
        <CardContent sx={{ p: 4 }}>
          <Typography
            variant="h5"
            fontWeight={800}
            gutterBottom
            sx={{
              fontSize: "1.75rem",
              letterSpacing: "-0.02em",
              marginBottom: 3,
              textAlign: "center",
              background: isDark
                ? "linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)"
                : "linear-gradient(135deg, #2563eb 0%, #7c3aed 100%)",
              backgroundClip: "text",
              WebkitBackgroundClip: "text",
              color: "transparent",
              animation: "fadeInUp 0.6s ease-out",
            }}
          >
            AI Invoice Analyzer
          </Typography>

          <Tabs
            value={mode}
            onChange={(_, v) => setMode(v)}
            sx={{
              mb: 3,
              "& .MuiTab-root": {
                textTransform: "none",
                fontWeight: 600,
                fontSize: "1rem",
                transition: "all 0.3s ease",
              },
            }}
            variant="fullWidth"
            TabIndicatorProps={{
              sx: {
                height: 3,
                borderRadius: "3px 3px 0 0",
              },
            }}
          >
            <Tab label="Sign In" value="signin" />
            <Tab label="Sign Up" value="signup" />
          </Tabs>

          <form onSubmit={handleSubmit}>
            <Stack spacing={2.5}>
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
              {info && (
                <Alert
                  severity="success"
                  sx={{
                    animation: "slideInDown 0.3s ease-out",
                    borderRadius: 2,
                  }}
                >
                  {info}
                </Alert>
              )}

              <TextField
                label="Email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                fullWidth
                variant="outlined"
                sx={{
                  animation: "fadeInUp 0.6s ease-out 0.1s backwards",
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
                InputLabelProps={{
                  sx: { transition: "all 0.3s ease" },
                }}
              />

              <TextField
                label="Password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                fullWidth
                variant="outlined"
                sx={{
                  animation: "fadeInUp 0.6s ease-out 0.15s backwards",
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
                InputLabelProps={{
                  sx: { transition: "all 0.3s ease" },
                }}
              />

              <Button
                type="submit"
                variant="contained"
                disabled={busy}
                size="large"
                sx={{
                  animation: "fadeInUp 0.6s ease-out 0.2s backwards",
                  mt: 1,
                  py: 1.5,
                  fontSize: "1rem",
                  fontWeight: 600,
                  borderRadius: 2,
                  textTransform: "none",
                  background: isDark
                    ? "linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)"
                    : "linear-gradient(135deg, #2563eb 0%, #7c3aed 100%)",
                  transition: "all 0.3s cubic-bezier(0.4, 0, 0.2, 1)",
                  "&:hover:not(:disabled)": {
                    transform: "translateY(-4px)",
                    boxShadow: isDark
                      ? "0 20px 40px rgba(59, 130, 246, 0.4)"
                      : "0 20px 40px rgba(37, 99, 235, 0.3)",
                  },
                  "&:disabled": {
                    opacity: 0.6,
                  },
                }}
              >
                {busy
                  ? "Processing..."
                  : mode === "signin"
                    ? "Sign In"
                    : "Create Account"}
              </Button>
            </Stack>
          </form>
        </CardContent>
      </Card>

      <Box
        component="style"
        dangerouslySetInnerHTML={{
          __html: `
        @keyframes float {
          0% {
            transform: translateY(0px);
            opacity: 0;
          }
          10% {
            opacity: 0.3;
          }
          90% {
            opacity: 0.3;
          }
          100% {
            transform: translateY(-100vh);
            opacity: 0;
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

        @keyframes slideInDown {
          from {
            opacity: 0;
            transform: translateY(-10px);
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
    </Box>
  );
}
