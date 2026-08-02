import { Link as RouterLink, Outlet, useLocation } from "react-router-dom";
import {
  AppBar,
  Box,
  Button,
  Container,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
  useTheme,
  type Theme,
} from "@mui/material";
import DashboardIcon from "@mui/icons-material/Dashboard";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import ReceiptLongIcon from "@mui/icons-material/ReceiptLong";
import SearchIcon from "@mui/icons-material/Search";
import LogoutIcon from "@mui/icons-material/Logout";
import Brightness4Icon from "@mui/icons-material/Brightness4";
import Brightness7Icon from "@mui/icons-material/Brightness7";
import { useAuth } from "../context/AuthContext";
import AnimatedBackground from "./AnimatedBackground";

const DRAWER_WIDTH = 220;

const NAV = [
  { to: "/", label: "Dashboard", icon: <DashboardIcon /> },
  { to: "/upload", label: "Upload", icon: <UploadFileIcon /> },
  { to: "/invoices", label: "Invoices", icon: <ReceiptLongIcon /> },
  { to: "/search", label: "AI Search", icon: <SearchIcon /> },
];

export default function Layout() {
  const { signOut, session, darkMode, setDarkMode } = useAuth();
  const location = useLocation();
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  return (
    <Box sx={{ display: "flex", position: "relative" }}>
      <AnimatedBackground />

      <AppBar
        position="fixed"
        sx={{
          zIndex: (t: Theme) => t.zIndex.drawer + 1,
          animation: "slideInDown 0.6s ease-out",
        }}
        elevation={0}
      >
        <Toolbar>
          <Typography
            variant="h6"
            sx={{
              flexGrow: 1,
              fontWeight: 800,
              letterSpacing: "-0.02em",
              fontSize: "1.5rem",
              background: isDark
                ? "linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)"
                : "linear-gradient(135deg, #2563eb 0%, #7c3aed 100%)",
              backgroundClip: "text",
              WebkitBackgroundClip: "text",
              color: "transparent",
            }}
          >
            AI Invoice Analyzer
          </Typography>
          <Typography variant="body2" sx={{ mr: 3, opacity: 0.8 }}>
            {session?.user.email}
          </Typography>
          <IconButton
            onClick={() => setDarkMode(!darkMode)}
            sx={{
              mr: 2,
              animation: "fadeInUp 0.6s ease-out 0.1s backwards",
              transition: "all 0.3s ease",
              "&:hover": {
                transform: "rotate(20deg) scale(1.1)",
              },
            }}
            color="inherit"
          >
            {isDark ? <Brightness7Icon /> : <Brightness4Icon />}
          </IconButton>
          <Button
            color="inherit"
            startIcon={<LogoutIcon />}
            onClick={signOut}
            sx={{
              animation: "fadeInUp 0.6s ease-out 0.15s backwards",
              transition: "all 0.3s ease",
              "&:hover": {
                transform: "translateY(-2px)",
              },
            }}
          >
            Logout
          </Button>
        </Toolbar>
      </AppBar>

      <Drawer
        variant="permanent"
        sx={{
          width: DRAWER_WIDTH,
          flexShrink: 0,
          [`& .MuiDrawer-paper`]: {
            width: DRAWER_WIDTH,
            boxSizing: "border-box",
            animation: "slideInLeft 0.6s ease-out",
          },
          zIndex: 1,
        }}
      >
        <Toolbar />
        <List>
          {NAV.map((item, idx) => (
            <ListItemButton
              key={item.to}
              component={RouterLink}
              to={item.to}
              selected={location.pathname === item.to}
              sx={{
                animation: `slideInLeft 0.6s ease-out ${0.1 + idx * 0.05}s backwards`,
                mx: 1,
                my: 0.5,
                borderRadius: 2,
                transition: "all 0.3s cubic-bezier(0.4, 0, 0.2, 1)",
                "&.Mui-selected": {
                  background: isDark
                    ? "rgba(59, 130, 246, 0.15)"
                    : "rgba(37, 99, 235, 0.1)",
                  borderLeft: `3px solid ${theme.palette.primary.main}`,
                  pl: "calc(16px - 3px)",
                  "&:hover": {
                    background: isDark
                      ? "rgba(59, 130, 246, 0.25)"
                      : "rgba(37, 99, 235, 0.15)",
                  },
                },
                "&:hover": {
                  background: isDark
                    ? "rgba(148, 163, 184, 0.1)"
                    : "rgba(15, 23, 42, 0.05)",
                },
              }}
            >
              <ListItemIcon sx={{ minWidth: 40 }}>{item.icon}</ListItemIcon>
              <ListItemText
                primary={item.label}
                primaryTypographyProps={{
                  fontSize: "0.95rem",
                  fontWeight: 500,
                }}
              />
            </ListItemButton>
          ))}
        </List>
      </Drawer>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: 3,
          position: "relative",
          zIndex: 1,
        }}
      >
        <Toolbar />
        <Container
          maxWidth="lg"
          disableGutters
          sx={{
            animation: "fadeInUp 0.8s ease-out 0.2s backwards",
          }}
        >
          <Outlet />
        </Container>
      </Box>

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
            transform: translateX(-30px);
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
      `,
        }}
      />
    </Box>
  );
}
