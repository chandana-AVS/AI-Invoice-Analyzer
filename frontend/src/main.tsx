import React, { useMemo, useState } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider, createTheme } from "@mui/material/styles";
import App from "./App";
import { AuthProvider } from "./context/AuthContext";

function AppWithTheme() {
  const [darkMode, setDarkMode] = useState(false);

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode: darkMode ? "dark" : "light",
          primary: {
            main: darkMode ? "#3b82f6" : "#2563eb",
            light: darkMode ? "#60a5fa" : "#3b82f6",
            dark: darkMode ? "#1e40af" : "#1e40af",
          },
          secondary: {
            main: darkMode ? "#8b5cf6" : "#7c3aed",
          },
          background: {
            default: darkMode ? "#0f172a" : "#f5f6fa",
            paper: darkMode ? "#1e293b" : "#ffffff",
          },
          divider: darkMode
            ? "rgba(148, 163, 184, 0.2)"
            : "rgba(15, 23, 42, 0.08)",
          text: {
            primary: darkMode ? "#f1f5f9" : "#0f172a",
            secondary: darkMode ? "#cbd5e1" : "#475569",
          },
        },
        typography: {
          fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
          h5: {
            fontWeight: 600,
            letterSpacing: "-0.015em",
          },
          h6: {
            fontWeight: 600,
            letterSpacing: "-0.01em",
          },
          body1: {
            letterSpacing: "-0.005em",
          },
        },
        components: {
          MuiButton: {
            styleOverrides: {
              root: {
                textTransform: "none",
                fontWeight: 500,
                borderRadius: "8px",
                transition: "all 0.3s ease",
                "&:hover": {
                  transform: "translateY(-2px)",
                },
              },
            },
          },
          MuiCard: {
            styleOverrides: {
              root: {
                borderRadius: "12px",
                border: darkMode
                  ? "1px solid rgba(148, 163, 184, 0.2)"
                  : "1px solid rgba(15, 23, 42, 0.08)",
                backdropFilter: "blur(10px)",
                transition: "all 0.3s ease",
                "&:hover": {
                  transform: "translateY(-4px)",
                  boxShadow: darkMode
                    ? "0 20px 40px rgba(0, 0, 0, 0.3)"
                    : "0 20px 40px rgba(0, 0, 0, 0.08)",
                },
              },
            },
          },
          MuiAppBar: {
            styleOverrides: {
              root: {
                background: darkMode
                  ? "linear-gradient(90deg, #1e293b 0%, #0f172a 100%)"
                  : "linear-gradient(90deg, #ffffff 0%, #f8fafc 100%)",
                backdropFilter: "blur(20px)",
                borderBottom: darkMode
                  ? "1px solid rgba(148, 163, 184, 0.2)"
                  : "1px solid rgba(15, 23, 42, 0.08)",
              },
            },
          },
          MuiDrawer: {
            styleOverrides: {
              paper: {
                background: darkMode
                  ? "linear-gradient(180deg, #1e293b 0%, #0f172a 100%)"
                  : "linear-gradient(180deg, #ffffff 0%, #f8fafc 100%)",
                borderRight: darkMode
                  ? "1px solid rgba(148, 163, 184, 0.2)"
                  : "1px solid rgba(15, 23, 42, 0.08)",
                backdropFilter: "blur(20px)",
              },
            },
          },
          MuiPaper: {
            styleOverrides: {
              root: {
                backgroundImage: "none",
              },
            },
          },
        },
        shape: {
          borderRadius: 12,
        },
      }),
    [darkMode],
  );

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter>
        <AuthProvider darkMode={darkMode} setDarkMode={setDarkMode}>
          <App />
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AppWithTheme />
  </React.StrictMode>,
);
