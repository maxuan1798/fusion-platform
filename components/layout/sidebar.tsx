"use client"

import { Layout, Menu } from "antd"
import {
  LayoutDashboard,
  CloudUpload,
  Merge,
  Zap,
  FlaskConical,
  Trophy,
  Rocket,
  Settings,
  LineChart,
  Server,
} from "lucide-react"
import { usePathname, useRouter } from "next/navigation"
import type { MenuProps } from "antd"
import { useTheme } from "@/components/providers/theme-provider"
import { useLanguage } from "@/components/providers/language-provider"

const { Sider } = Layout

type MenuItem = Required<MenuProps>["items"][number]

export function Sidebar() {
  const pathname = usePathname()
  const router = useRouter()
  const { theme } = useTheme()
  const { t } = useLanguage()

  const items: MenuItem[] = [
    {
      key: "/dashboard",
      icon: <LayoutDashboard size={18} />,
      label: t("dashboard"),
    },
    {
      key: "/dashboard/models",
      icon: <CloudUpload size={18} />,
      label: t("modelManagement"),
    },
    {
      key: "/dashboard/mergekit",
      icon: <Merge size={18} />,
      label: t("mergekitFusion"),
    },
    {
      key: "/dashboard/infifusion",
      icon: <Zap size={18} />,
      label: t("infifusionDeepFusion"),
    },
    {
      key: "/dashboard/infifpo",
      icon: <FlaskConical size={18} />,
      label: t("infifpoPreferenceOptimization"),
    },
    {
      key: "/dashboard/evaluation",
      icon: <LineChart size={18} />,
      label: t("modelEvaluation"),
    },
    {
      key: "/dashboard/leaderboard",
      icon: <Trophy size={18} />,
      label: t("leaderboard"),
    },
    {
      key: "/dashboard/workers",
      icon: <Server size={18} />,
      label: t("gpuWorkers"),
    },
    {
      key: "/dashboard/deployment",
      icon: <Rocket size={18} />,
      label: t("modelDeployment"),
    },
    {
      key: "/dashboard/settings",
      icon: <Settings size={18} />,
      label: t("systemSettings"),
    },
  ]

  const handleMenuClick: MenuProps["onClick"] = (e) => {
    router.push(e.key)
  }

  return (
    <Sider width={240} theme={theme === "dark" ? "dark" : "light"} className="!bg-[var(--color-sidebar)] relative overflow-hidden">
      <div className="flex items-center justify-center h-16 border-b border-[var(--color-border)] px-6 relative">
        <div className="absolute inset-0 bg-gradient-to-r from-transparent via-[var(--gradient-primary-start)] to-transparent opacity-5"></div>
        <h1 className="text-xl font-bold tracking-tight relative z-10">
          <span className="gradient-text">{t("brandName")}</span>
        </h1>
      </div>
      <Menu
        theme={theme === "dark" ? "dark" : "light"}
        mode="inline"
        selectedKeys={[pathname]}
        items={items}
        onClick={handleMenuClick}
        className="border-r-0 pt-2"
      />
      <div className="absolute bottom-0 left-0 right-0 h-32 pointer-events-none">
        <div className="absolute inset-0 bg-gradient-to-t from-[var(--gradient-primary-start)] to-transparent opacity-5"></div>
      </div>
    </Sider>
  )
}
