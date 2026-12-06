import type { Variants } from "motion/react";

// Seconds in JS; matching CSS tokens live in styles/motion.css.
export const motionTiming = { instant: 0.1, micro: 0.18, component: 0.26, page: 0.3, complex: 0.48, chart: 0.75, stagger: 0.055 };
export const motionEase = [0.22, 1, 0.36, 1] as const;
export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 10 },
  visible: (delay = 0) => ({ opacity: 1, y: 0, transition: { delay: typeof delay === "number" ? delay : 0, duration: motionTiming.component, ease: motionEase } }),
  exit: { opacity: 0, y: -4, transition: { duration: motionTiming.micro } },
};
export const staggerChildren: Variants = { hidden: {}, visible: { transition: { staggerChildren: motionTiming.stagger } } };
export const scaleIn: Variants = { hidden: { opacity: 0, scale: 0.98 }, visible: { opacity: 1, scale: 1 }, exit: { opacity: 0, scale: 0.98 } };
