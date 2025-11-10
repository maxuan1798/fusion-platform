"use client"

import type React from "react"
import { AntdRegistry } from "@ant-design/nextjs-registry"
import { ConfigProvider, theme, App } from "antd"
import { useTheme } from "./theme-provider"

export function AntdProvider({ children }: { children: React.ReactNode }) {
  const { theme: currentTheme } = useTheme()
  const isDark = currentTheme === "dark"

  return (
    <AntdRegistry>
      <ConfigProvider
        theme={{
          algorithm: isDark ? theme.darkAlgorithm : theme.defaultAlgorithm,
          token: {
            colorPrimary: "#6366f1",
            colorSuccess: "#10b981",
            colorWarning: "#f59e0b",
            colorError: "#ef4444",
            colorInfo: "#8b5cf6",
            borderRadius: 8,
            fontFamily: "var(--font-geist-sans)",
            colorBgBase: isDark ? "#0a0a0a" : "#ffffff",
            colorTextBase: isDark ? "#ffffff" : "#000000",
            // Enhanced box shadows for gradient-rich design
            boxShadow: isDark
              ? "0 2px 8px rgba(99, 102, 241, 0.15), 0 4px 16px rgba(0, 0, 0, 0.4)"
              : "0 2px 8px rgba(99, 102, 241, 0.08), 0 4px 16px rgba(0, 0, 0, 0.06)",
            boxShadowSecondary: isDark
              ? "0 4px 12px rgba(99, 102, 241, 0.2), 0 8px 24px rgba(0, 0, 0, 0.5)"
              : "0 4px 12px rgba(99, 102, 241, 0.12), 0 8px 24px rgba(0, 0, 0, 0.08)",
          },
          components: {
            Layout: {
              headerBg: isDark ? "#0a0a0a" : "#ffffff",
              siderBg: isDark ? "#141414" : "#fafafa",
              bodyBg: isDark ? "#0a0a0a" : "#f5f5f5",
            },
            Menu: {
              darkItemBg: "transparent",
              darkItemSelectedBg: "rgba(99, 102, 241, 0.15)",
              darkItemColor: "#a3a3a3",
              darkItemSelectedColor: "#6366f1",
              darkItemHoverColor: "#ffffff",
              darkItemHoverBg: "rgba(99, 102, 241, 0.08)",
              itemBg: "transparent",
              itemSelectedBg: "rgba(99, 102, 241, 0.12)",
              itemColor: "#666666",
              itemSelectedColor: "#6366f1",
              itemHoverColor: "#000000",
              itemHoverBg: "rgba(99, 102, 241, 0.06)",
              itemBorderRadius: 8,
            },
            Card: {
              colorBgContainer: isDark ? "#141414" : "#ffffff",
              boxShadowCard: isDark
                ? "0 2px 8px rgba(0, 0, 0, 0.4)"
                : "0 2px 8px rgba(0, 0, 0, 0.08)",
            },
            Table: {
              colorBgContainer: isDark ? "#141414" : "#ffffff",
              borderRadius: 12,
            },
            Button: {
              primaryShadow: isDark
                ? "0 2px 4px rgba(99, 102, 241, 0.3)"
                : "0 2px 4px rgba(99, 102, 241, 0.2)",
            },
            Input: {
              activeShadow: "0 0 0 2px rgba(99, 102, 241, 0.15)",
            },
            Select: {
              optionActiveBg: isDark ? "rgba(99, 102, 241, 0.15)" : "rgba(99, 102, 241, 0.1)",
              optionSelectedBg: isDark ? "rgba(99, 102, 241, 0.2)" : "rgba(99, 102, 241, 0.12)",
            },
          },
        }}
      >
        <App>
          {children}
        </App>
      </ConfigProvider>
    </AntdRegistry>
  )
}
