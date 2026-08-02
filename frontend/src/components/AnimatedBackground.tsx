import { Box } from "@mui/material";
import { useTheme } from "@mui/material/styles";

export default function AnimatedBackground() {
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  const numbers = Array.from({ length: 20 }, (_, i) => ({
    id: i,
    left: Math.random() * 100,
    top: Math.random() * 100,
    duration: 8 + Math.random() * 12,
    delay: Math.random() * 5,
    size: 14 + Math.random() * 32,
    opacity: 0.03 + Math.random() * 0.07,
  }));

  return (
    <Box
      sx={{
        position: "fixed",
        top: 0,
        left: 0,
        width: "100%",
        height: "100%",
        overflow: "hidden",
        zIndex: 0,
        pointerEvents: "none",
        background: isDark
          ? "linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%)"
          : "linear-gradient(135deg, #f5f6fa 0%, #e5e7eb 50%, #f5f6fa 100%)",
      }}
    >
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
          animation: "gridSlide 20s linear infinite",
        }}
      />

      {/* Animated numbers */}
      {numbers.map((num) => (
        <Box
          key={num.id}
          sx={{
            position: "absolute",
            left: `${num.left}%`,
            top: `${num.top}%`,
            fontSize: `${num.size}px`,
            fontWeight: 700,
            color: isDark
              ? "rgba(148, 163, 184, 0.3)"
              : "rgba(51, 65, 85, 0.2)",
            opacity: num.opacity,
            pointerEvents: "none",
            animation: `float ${num.duration}s ease-in-out infinite`,
            animationDelay: `${num.delay}s`,
            transform: "translateZ(0)",
            userSelect: "none",
          }}
        >
          {Math.floor(Math.random() * 100)}
        </Box>
      ))}

      {/* Animated mathematical symbols */}
      {["+", "−", "×", "÷", "=", "%"].map((symbol, i) => (
        <Box
          key={`sym-${i}`}
          sx={{
            position: "absolute",
            left: `${15 + i * 15}%`,
            top: `${10 + (i % 2) * 70}%`,
            fontSize: "48px",
            color: isDark
              ? "rgba(100, 150, 200, 0.15)"
              : "rgba(37, 99, 235, 0.1)",
            opacity: 0.4,
            animation: `pulse ${3 + i}s ease-in-out infinite`,
            pointerEvents: "none",
          }}
        >
          {symbol}
        </Box>
      ))}

      <Box
        component="style"
        dangerouslySetInnerHTML={{
          __html: `
        @keyframes float {
          0% {
            transform: translateY(0px) translateX(0px) rotate(0deg);
            opacity: 0;
          }
          10% {
            opacity: var(--opacity, 0.05);
          }
          90% {
            opacity: var(--opacity, 0.05);
          }
          100% {
            transform: translateY(-100vh) translateX(50px) rotate(360deg);
            opacity: 0;
          }
        }

        @keyframes gridSlide {
          0% {
            transform: translate(0, 0);
          }
          100% {
            transform: translate(50px, 50px);
          }
        }

        @keyframes pulse {
          0%, 100% {
            opacity: 0.1;
            transform: scale(1);
          }
          50% {
            opacity: 0.3;
            transform: scale(1.1);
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

        @keyframes slideInRight {
          from {
            opacity: 0;
            transform: translateX(30px);
          }
          to {
            opacity: 1;
            transform: translateX(0);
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

        @keyframes shimmer {
          0% {
            background-position: -1000px 0;
          }
          100% {
            background-position: 1000px 0;
          }
        }
      `,
        }}
      />
    </Box>
  );
}
