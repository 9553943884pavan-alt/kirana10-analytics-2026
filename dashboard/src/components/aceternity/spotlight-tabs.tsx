import React, { useRef, useState } from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface SpotlightCardProps extends React.HTMLAttributes<HTMLDivElement> {
  spotlightColor?: string;
}

/**
 * Aceternity UI-inspired Spotlight Card tuned to warm editorial light mode.
 */
export function SpotlightCard({
  children,
  className,
  spotlightColor = "rgba(15, 118, 110, 0.07)",
  ...props
}: SpotlightCardProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [coords, setCoords] = useState({ x: 0, y: 0, active: false });

  function handleMove(event: React.MouseEvent<HTMLDivElement>) {
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;
    setCoords({
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
      active: true,
    });
  }

  return (
    <div
      ref={containerRef}
      onMouseMove={handleMove}
      onMouseLeave={() => setCoords((prev) => ({ ...prev, active: false }))}
      className={cn(
        "relative overflow-hidden rounded-xl border border-[#E5E7EB] bg-white transition-colors hover:border-[#CBD5E1]",
        className
      )}
      {...props}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -inset-px transition-opacity duration-300"
        style={{
          opacity: coords.active ? 1 : 0,
          background: `radial-gradient(280px circle at ${coords.x}px ${coords.y}px, ${spotlightColor}, transparent 75%)`,
        }}
      />
      <div className="relative z-10">{children}</div>
    </div>
  );
}

export interface TabItem {
  id: string;
  label: string;
  icon: React.ReactNode;
}

/**
 * Aceternity UI-inspired spring-gliding navigation tabs with keyboard focus support.
 */
export function FloatingTabs({
  tabs,
  activeTab,
  onChange,
}: {
  tabs: TabItem[];
  activeTab: string;
  onChange: (id: string) => void;
}) {
  return (
    <nav
      aria-label="Board Intelligence Sections"
      className="flex flex-wrap items-center gap-1 rounded-xl border border-[#E5E7EB] bg-white p-1.5"
    >
      {tabs.map((tab) => {
        const isActive = tab.id === activeTab;
        return (
          <button
            key={tab.id}
            type="button"
            onClick={() => onChange(tab.id)}
            className={cn(
              "relative flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F766E] cursor-pointer",
              isActive ? "text-white" : "text-[#4B5563] hover:text-[#111827]"
            )}
          >
            {isActive && (
              <motion.span
                layoutId="active-board-tab"
                transition={{ type: "spring", bounce: 0.16, duration: 0.42 }}
                className="absolute inset-0 rounded-lg bg-[#0F172A]"
              />
            )}
            <span className="relative z-10 flex items-center gap-1.5">
              {tab.icon}
              <span>{tab.label}</span>
            </span>
          </button>
        );
      })}
    </nav>
  );
}
