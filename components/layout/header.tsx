"use client"

import { Layout, Avatar, Dropdown, Badge, Space } from "antd"
import { Bell, User, Settings, LogOut, Sun, Moon, Languages } from "lucide-react"
import type { MenuProps } from "antd"
import { useTheme } from "@/components/providers/theme-provider"
import { useLanguage } from "@/components/providers/language-provider"
import { useAuth } from "@/components/providers/auth-provider"

const { Header: AntHeader } = Layout

export function Header() {
  const { theme, toggleTheme } = useTheme()
  const { language, setLanguage, t } = useLanguage()
  const { logout, user } = useAuth()
  const isDark = theme === "dark"

  const handleMenuClick: MenuProps["onClick"] = ({ key }) => {
    if (key === "logout") {
      logout()
    }
  }

  const userMenuItems: MenuProps["items"] = [
    {
      key: "profile",
      icon: <User size={16} />,
      label: t("profile"),
    },
    {
      key: "settings",
      icon: <Settings size={16} />,
      label: t("accountSettings"),
    },
    {
      type: "divider",
    },
    {
      key: "logout",
      icon: <LogOut size={16} />,
      label: t("logout"),
      danger: true,
    },
  ]

  const languageMenuItems: MenuProps["items"] = [
    {
      key: "zh-CN",
      label: "简体中文",
      onClick: () => setLanguage("zh-CN"),
    },
    {
      key: "en-US",
      label: "English",
      onClick: () => setLanguage("en-US"),
    },
  ]

  return (
    <AntHeader className="flex items-center justify-between px-6 bg-[var(--color-background)] border-b border-[var(--color-border)] relative">
      <div className="absolute inset-0 bg-gradient-to-r from-transparent via-[var(--gradient-primary-start)] to-transparent opacity-5 pointer-events-none"></div>
      <div className="flex-1 relative z-10" />

      <Space size="large" className="relative z-10">
        <Dropdown menu={{ items: languageMenuItems, selectedKeys: [language] }} placement="bottomRight">
          <button
            className="flex items-center justify-center w-9 h-9 rounded-lg bg-[var(--color-muted)] hover:bg-[var(--color-accent)] transition-all duration-300 cursor-pointer border-none hover:shadow-lg hover:shadow-primary/20"
            aria-label="Change language"
          >
            <Languages size={18} className="text-[var(--color-foreground)]" />
          </button>
        </Dropdown>

        <button
          onClick={toggleTheme}
          className="flex items-center justify-center w-9 h-9 rounded-lg bg-[var(--color-muted)] hover:bg-[var(--color-accent)] transition-all duration-300 cursor-pointer border-none hover:shadow-lg hover:shadow-primary/20"
          aria-label="Toggle theme"
        >
          {isDark ? (
            <Sun size={18} className="text-[var(--color-foreground)]" />
          ) : (
            <Moon size={18} className="text-[var(--color-foreground)]" />
          )}
        </button>

        <Badge count={3} size="small">
          <Bell
            size={20}
            className="text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)] cursor-pointer transition-all duration-300"
          />
        </Badge>

        <Dropdown menu={{ items: userMenuItems, onClick: handleMenuClick }} placement="bottomRight">
          <div className="flex items-center gap-2 cursor-pointer hover:opacity-80 transition-all duration-300">
            <div className="gradient-icon-bg !w-8 !h-8">
              <User size={14} className="text-white" />
            </div>
            <span className="text-sm text-[var(--color-foreground)] font-medium">
              {user?.email || t("admin")}
            </span>
          </div>
        </Dropdown>
      </Space>
    </AntHeader>
  )
}
