/** Telegram-style circular reveal when switching light/dark theme. */
export type ThemeClickPoint = { clientX: number; clientY: number };

export function applyCircularThemeTransition(
  nextDark: boolean,
  point?: ThemeClickPoint | null
): void {
  if (typeof document === "undefined") return;

  const root = document.documentElement;
  const apply = () => {
    if (nextDark) root.classList.add("dark");
    else root.classList.remove("dark");
    try {
      localStorage.setItem("telebot_theme", nextDark ? "dark" : "light");
    } catch {
      /* ignore */
    }
  };

  const reduced =
    typeof window !== "undefined" &&
    !!window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const startVT = (document as any).startViewTransition as
    | ((cb: () => void) => { ready: Promise<void> })
    | undefined;

  if (reduced || !startVT || !point) {
    apply();
    return;
  }

  const x = point.clientX;
  const y = point.clientY;
  const endRadius = Math.hypot(
    Math.max(x, window.innerWidth - x),
    Math.max(y, window.innerHeight - y)
  );

  try {
    const transition = startVT(() => {
      apply();
    });
    transition.ready
      .then(() => {
        root.animate(
          {
            clipPath: [
              `circle(0px at ${x}px ${y}px)`,
              `circle(${endRadius}px at ${x}px ${y}px)`,
            ],
          },
          {
            duration: 500,
            easing: "cubic-bezier(0.4, 0, 0.2, 1)",
            // @ts-expect-error View Transition pseudo-element
            pseudoElement: "::view-transition-new(root)",
          }
        );
      })
      .catch(() => {});
  } catch {
    apply();
  }
}
