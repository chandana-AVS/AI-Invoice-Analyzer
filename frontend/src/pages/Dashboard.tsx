import { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Card,
  CardContent,
  CircularProgress,
  Grid2 as Grid,
  Paper,
  Stack,
  Typography,
  useTheme,
} from "@mui/material";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip as RTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import type { DashboardStats } from "../lib/types";

const COLORS = [
  "#3b82f6",
  "#10b981",
  "#f59e0b",
  "#ef4444",
  "#8b5cf6",
  "#06b6d4",
];

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  useEffect(() => {
    api
      .dashboardStats()
      .then(setStats)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, []);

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

  if (error) return <Alert severity="error">{error}</Alert>;
  if (!stats) return null;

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
          Dashboard
        </Typography>
      </Box>

      <Grid container spacing={2}>
        <StatCard
          label="Total Invoices"
          value={stats.total_invoices.toString()}
          index={0}
        />
        <StatCard
          label="Total Spend"
          value={`₹${stats.total_spend.toLocaleString("en-IN")}`}
          index={1}
        />
        <StatCard
          label="Duplicates"
          value={stats.duplicate_count.toString()}
          index={2}
        />
        <StatCard
          label="Vendors"
          value={stats.vendor_spend.length.toString()}
          index={3}
        />
      </Grid>

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, md: 7 }}>
          <Card
            sx={{
              animation: "fadeInUp 0.6s ease-out 0.2s backwards",
              borderRadius: 2,
            }}
          >
            <CardContent>
              <Typography
                variant="h6"
                gutterBottom
                sx={{
                  fontWeight: 700,
                  letterSpacing: "-0.01em",
                }}
              >
                📊 Monthly Spend
              </Typography>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={stats.monthly_spend}>
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke={
                      isDark
                        ? "rgba(148, 163, 184, 0.1)"
                        : "rgba(15, 23, 42, 0.08)"
                    }
                  />
                  <XAxis
                    dataKey="month"
                    stroke={
                      isDark
                        ? "rgba(148, 163, 184, 0.5)"
                        : "rgba(71, 85, 105, 0.5)"
                    }
                  />
                  <YAxis
                    stroke={
                      isDark
                        ? "rgba(148, 163, 184, 0.5)"
                        : "rgba(71, 85, 105, 0.5)"
                    }
                  />
                  <RTooltip
                    contentStyle={{
                      background: isDark ? "#1e293b" : "#ffffff",
                      border: isDark
                        ? "1px solid rgba(148, 163, 184, 0.2)"
                        : "1px solid rgba(15, 23, 42, 0.08)",
                      borderRadius: 8,
                    }}
                  />
                  <Bar
                    dataKey="amount"
                    fill="#3b82f6"
                    radius={[8, 8, 0, 0]}
                    animationDuration={800}
                    animationEasing="ease-out"
                  />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
        <Grid size={{ xs: 12, md: 5 }}>
          <Card
            sx={{
              animation: "fadeInUp 0.6s ease-out 0.3s backwards",
              borderRadius: 2,
            }}
          >
            <CardContent>
              <Typography
                variant="h6"
                gutterBottom
                sx={{
                  fontWeight: 700,
                  letterSpacing: "-0.01em",
                }}
              >
                🏢 Top Vendors
              </Typography>
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie
                    data={stats.vendor_spend.slice(0, 6)}
                    dataKey="amount"
                    nameKey="vendor"
                    cx="50%"
                    cy="50%"
                    outerRadius={90}
                    label
                    animationDuration={800}
                    animationEasing="ease-out"
                  >
                    {stats.vendor_spend.slice(0, 6).map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <RTooltip
                    contentStyle={{
                      background: isDark ? "#1e293b" : "#ffffff",
                      border: isDark
                        ? "1px solid rgba(148, 163, 184, 0.2)"
                        : "1px solid rgba(15, 23, 42, 0.08)",
                      borderRadius: 8,
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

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

function StatCard({
  label,
  value,
  index,
}: {
  label: string;
  value: string;
  index: number;
}) {
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  const icons = ["📋", "💰", "🔍", "🏢"];

  return (
    <Grid size={{ xs: 6, md: 3 }}>
      <Paper
        sx={{
          p: 2.5,
          borderRadius: 2,
          position: "relative",
          overflow: "hidden",
          animation: `fadeInUp 0.6s ease-out ${0.1 + index * 0.05}s backwards`,
          background: isDark
            ? "linear-gradient(135deg, rgba(30, 41, 59, 0.8), rgba(15, 23, 42, 0.8))"
            : "linear-gradient(135deg, rgba(255, 255, 255, 0.9), rgba(248, 250, 252, 0.9))",
          backdropFilter: "blur(20px)",
          border: isDark
            ? "1px solid rgba(148, 163, 184, 0.2)"
            : "1px solid rgba(15, 23, 42, 0.08)",
          transition: "all 0.3s ease",
          cursor: "pointer",
          "&:hover": {
            transform: "translateY(-8px)",
            boxShadow: isDark
              ? "0 20px 40px rgba(0, 0, 0, 0.3)"
              : "0 20px 40px rgba(0, 0, 0, 0.08)",
            border: isDark
              ? "1px solid rgba(148, 163, 184, 0.4)"
              : "1px solid rgba(37, 99, 235, 0.15)",
          },
        }}
        elevation={0}
      >
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <Box>
            <Typography
              color="text.secondary"
              variant="body2"
              sx={{
                fontWeight: 500,
                letterSpacing: "-0.005em",
              }}
            >
              {label}
            </Typography>
            <Typography
              variant="h4"
              fontWeight={800}
              sx={{
                mt: 1,
                fontSize: "1.75rem",
                letterSpacing: "-0.02em",
                background: isDark
                  ? "linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)"
                  : "linear-gradient(135deg, #2563eb 0%, #7c3aed 100%)",
                backgroundClip: "text",
                WebkitBackgroundClip: "text",
                color: "transparent",
              }}
            >
              {value}
            </Typography>
          </Box>
          <Typography
            sx={{
              fontSize: "2.5rem",
              opacity: 0.6,
            }}
          >
            {icons[index % icons.length]}
          </Typography>
        </Box>
      </Paper>
    </Grid>
  );
}
